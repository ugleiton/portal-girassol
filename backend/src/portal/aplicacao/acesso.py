"""Entrada de responsáveis e equipe."""

import hashlib
import secrets
from datetime import timedelta

from portal.aplicacao.base import CasosDeUso, Usuario, achado, novo_uuid
from portal.aplicacao.portas import Cifrador, Dados, LimiteTentativas, Relogio
from portal.dominio.entidades import AcessoResponsavel, Membro, Perfil, Responsavel, Sessao
from portal.dominio.erros import Conflito, CredencialInvalida, MuitasTentativas, RegraViolada
from portal.dominio.valores import ler_celulares, ler_cpf, limpar_nome

FALHAS_POR_CELULAR = 5
# Muitas famílias usam a mesma rede no dia da inscrição.
FALHAS_POR_REDE = 40
SENHA_MINIMA = 8
DURACAO = {"responsavel": timedelta(hours=12), "equipe": timedelta(days=7)}


def ler_celular(texto: str) -> str:
    lido = ler_celulares(texto)
    if len(lido.numeros) != 1:
        raise RegraViolada("Informe o celular com DDD, por exemplo (64) 90000-0000.")
    return lido.numeros[0]


def exigir_cpf(texto: str) -> str:
    cpf = ler_cpf(texto)
    if cpf is None:
        raise RegraViolada("Confira o CPF digitado.")
    return cpf


def _resumo(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class Acesso(CasosDeUso):
    def __init__(
        self, dados: Dados, relogio: Relogio, cifrador: Cifrador, limite: LimiteTentativas
    ) -> None:
        super().__init__(dados, relogio)
        self.cifrador = cifrador
        self.limite = limite

    async def entrar_responsavel(self, celular: str, cpf: str, rede: str) -> str:
        """Devolve o token. No primeiro acesso, registra o CPF informado."""
        celular, cpf = ler_celular(celular), exigir_cpf(cpf)
        await self._checar_limite("responsavel", celular, rede)
        achados = await self.dados.responsaveis.listar(celular=celular)
        if not achados:
            achados = await self.dados.responsaveis.listar(outros_celulares=celular)
        # Um número secundário que serve a duas pessoas não identifica ninguém.
        responsavel = achados[0] if len(achados) == 1 else None
        if responsavel and responsavel.acesso == AcessoResponsavel.PENDENTE:
            responsavel.cpf_hash = self.cifrador.gerar(cpf)
            responsavel.cpf_final = cpf[-2:]
            responsavel.acesso = AcessoResponsavel.ATIVO
            responsavel.primeiro_acesso_em = self.relogio.agora()
            if await self.dados.responsaveis.salvar_se(
                responsavel, acesso=AcessoResponsavel.PENDENTE
            ):
                quem = Usuario(responsavel.id, responsavel.nome, "responsavel")
                await self.registrar(quem, "primeiro acesso", responsavel.id)
                return await self._abrir(responsavel.id, "responsavel")
            responsavel = await self.dados.responsaveis.obter(responsavel.id)
        valido = (
            responsavel is not None
            and responsavel.acesso == AcessoResponsavel.ATIVO
            and responsavel.cpf_hash is not None
            and self.cifrador.confere(cpf, responsavel.cpf_hash)
        )
        if not valido:
            await self._falhou("responsavel", celular, rede)
            raise CredencialInvalida(
                "Celular ou CPF não conferem. Se ainda não tem cadastro, toque em "
                "“É minha primeira vez”."
            )
        await self.limite.limpar(f"responsavel:{celular}")
        return await self._abrir(responsavel.id, "responsavel")

    async def cadastrar_responsavel(self, nome: str, celular: str, cpf: str, rede: str) -> str:
        nome, celular, cpf = limpar_nome(nome), ler_celular(celular), exigir_cpf(cpf)
        if len(nome.split()) < 2:
            raise RegraViolada("Informe nome e sobrenome.")
        await self._checar_limite("responsavel", celular, rede)
        if not any(p.aberto_em(self.hoje) for p in await self.dados.periodos.listar()):
            raise RegraViolada("As inscrições não estão abertas no momento.")
        repetido = await self.dados.responsaveis.listar(celular=celular)
        repetido += await self.dados.responsaveis.listar(outros_celulares=celular)
        if repetido:
            await self._falhou("cadastro", celular, rede)
            raise Conflito("Esse celular já tem cadastro. Volte e entre com o celular e o CPF.")
        responsavel = Responsavel(
            id=novo_uuid(),
            nome=nome,
            celular=celular,
            acesso=AcessoResponsavel.ATIVO,
            cpf_hash=self.cifrador.gerar(cpf),
            cpf_final=cpf[-2:],
            primeiro_acesso_em=self.relogio.agora(),
        )
        await self.dados.responsaveis.salvar(responsavel)
        return await self._abrir(responsavel.id, "responsavel")

    async def entrar_equipe(self, celular: str, senha: str, rede: str) -> str:
        celular = ler_celular(celular)
        await self._checar_limite("equipe", celular, rede)
        membro = next(iter(await self.dados.equipe.listar(celular=celular)), None)
        if (
            membro is None
            or not membro.ativo
            or not self.cifrador.confere(senha, membro.senha_hash)
        ):
            await self._falhou("equipe", celular, rede)
            raise CredencialInvalida("Celular ou senha não conferem.")
        await self.limite.limpar(f"equipe:{celular}")
        return await self._abrir(membro.id, "equipe")

    async def identificar(self, token: str) -> Usuario:
        sessao = await self.dados.sessoes.obter(_resumo(token)) if token else None
        if sessao and sessao.expira_em > self.relogio.agora():
            if sessao.tipo == "responsavel":
                r = await self.dados.responsaveis.obter(sessao.usuario_id)
                if r and r.acesso == AcessoResponsavel.ATIVO:
                    return Usuario(r.id, r.nome, "responsavel")
            else:
                m = await self.dados.equipe.obter(sessao.usuario_id)
                if m and m.ativo:
                    return Usuario(m.id, m.nome, "equipe", m.perfis, m.trocar_senha)
        raise CredencialInvalida("Entre novamente para continuar.")

    async def sair(self, token: str) -> None:
        if token:
            await self.dados.sessoes.apagar(id=_resumo(token))

    async def trocar_senha(self, quem: Usuario, atual: str, nova: str) -> None:
        membro = achado(await self.dados.equipe.obter(quem.id), "Equipe")
        if not self.cifrador.confere(atual, membro.senha_hash):
            raise RegraViolada("A senha atual não confere.")
        if nova == atual:
            raise RegraViolada("Escolha uma senha diferente da atual.")
        membro.senha_hash, membro.trocar_senha = self._cifrar_senha(nova), False
        await self.dados.equipe.salvar(membro)
        await self.registrar(quem, "senha trocada", membro.id)

    async def listar_equipe(self, quem: Usuario) -> list[Membro]:
        self.exigir_gestor(quem)
        return sorted(await self.dados.equipe.listar(), key=lambda m: m.nome)

    async def criar_membro(
        self, quem: Usuario | None, nome: str, celular: str, perfis: list[Perfil], senha: str
    ) -> Membro:
        """Sem usuário, só pelo comando que cria o primeiro gestor."""
        if quem is not None:
            self.exigir_gestor(quem)
        membro = Membro(
            novo_uuid(),
            self._nome(nome),
            ler_celular(celular),
            self._cifrar_senha(senha),
            perfis,
        )
        await self.dados.equipe.salvar(membro)
        if quem is not None:
            await self.registrar(quem, "membro incluído", membro.id, membro.nome)
        return membro

    async def alterar_membro(
        self,
        quem: Usuario,
        id: str,
        nome: str,
        celular: str,
        perfis: list[Perfil],
        ativo: bool,
    ) -> Membro:
        self.exigir_gestor(quem)
        antes = achado(await self.dados.equipe.obter(id), "Equipe")
        if id == quem.id and (not ativo or Perfil.GESTOR not in perfis):
            raise RegraViolada("Você não pode retirar o seu próprio acesso de gestão.")
        membro = Membro(
            id=id,
            nome=self._nome(nome),
            celular=ler_celular(celular),
            senha_hash=antes.senha_hash,
            perfis=perfis,
            ativo=ativo,
            trocar_senha=antes.trocar_senha,
        )
        await self.dados.equipe.salvar(membro)
        if not ativo:
            await self.dados.sessoes.apagar(usuario_id=id)
        await self.registrar(quem, "membro alterado", id, membro.nome)
        return membro

    async def redefinir_senha(self, quem: Usuario, id: str, senha: str) -> None:
        """Dá uma nova senha inicial, que a pessoa troca ao entrar."""
        self.exigir_gestor(quem)
        if id == quem.id:
            raise RegraViolada("Para a sua senha, use a opção Trocar minha senha.")
        membro = achado(await self.dados.equipe.obter(id), "Equipe")
        membro.senha_hash, membro.trocar_senha = self._cifrar_senha(senha), True
        await self.dados.equipe.salvar(membro)
        await self.dados.sessoes.apagar(usuario_id=id)
        # Quem esqueceu a senha costuma estar bloqueado por tentativas.
        await self.limite.limpar(f"equipe:{membro.celular}")
        await self.registrar(quem, "senha redefinida", id, membro.nome)

    async def desfazer_acesso(self, quem: Usuario, responsavel_id: str) -> None:
        """Apaga o CPF registrado; o próximo acesso registra outro."""
        self.exigir_gestor(quem)
        r = achado(await self.dados.responsaveis.obter(responsavel_id), "Responsável")
        r.acesso, r.cpf_hash, r.cpf_final = AcessoResponsavel.PENDENTE, None, None
        r.primeiro_acesso_em = None
        await self.dados.responsaveis.salvar(r)
        await self.dados.sessoes.apagar(usuario_id=r.id)
        await self.registrar(quem, "acesso desfeito", r.id, r.nome)

    def _nome(self, nome: str) -> str:
        nome = limpar_nome(nome)
        if not nome:
            raise RegraViolada("Informe o nome.")
        return nome

    def _cifrar_senha(self, senha: str) -> str:
        if len(senha) < SENHA_MINIMA:
            raise RegraViolada(f"A senha precisa de ao menos {SENHA_MINIMA} caracteres.")
        return self.cifrador.gerar(senha)

    async def _abrir(self, usuario_id: str, tipo: str) -> str:
        token = secrets.token_urlsafe(32)
        expira = self.relogio.agora() + DURACAO[tipo]
        await self.dados.sessoes.salvar(Sessao(_resumo(token), usuario_id, tipo, expira))
        return token

    async def _checar_limite(self, tipo: str, celular: str, rede: str) -> None:
        if (
            await self.limite.falhas(f"{tipo}:{celular}") >= FALHAS_POR_CELULAR
            or await self.limite.falhas(f"rede:{rede}") >= FALHAS_POR_REDE
        ):
            raise MuitasTentativas("Muitas tentativas. Aguarde 15 minutos e tente de novo.")

    async def _falhou(self, tipo: str, celular: str, rede: str) -> None:
        await self.limite.registrar(f"{tipo}:{celular}")
        await self.limite.registrar(f"rede:{rede}")
