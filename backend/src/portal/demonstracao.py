"""Preenche um banco vazio com pessoas fictícias, para conhecer o portal."""

import asyncio
from datetime import date, time, timedelta

from pymongo import AsyncMongoClient

from portal.aplicacao.familia import DadosCrianca
from portal.aplicacao.gestao import DadosPeriodo, DadosTurma
from portal.aplicacao.planejamento import DadosEncontro, DadosPlano, DadosTema
from portal.aplicacao.servicos import Servicos
from portal.dominio.entidades import Momento, Perfil, Situacao, StatusPlano, TipoEncontro
from portal.infra.config import Config
from portal.infra.mongo.repositorio import criar_indices
from portal.infra.seguranca import RelogioLocal
from portal.montagem import montar

SENHA_INICIAL = "senha-inicial"
SENHA = "girassol123"
GESTOR, INSTRUTORA, INSTRUTOR = "64900000100", "64900000200", "64900000300"

# Responsável e filhos: nome, idade e restrição.
FAMILIAS = [
    ("Clara Moreira", [("Bia Moreira", 7, "Intolerância a lactose"), ("Caio Moreira", 4, "")]),
    ("Davi Telles", [("Dora Telles", 8, "")]),
    ("Elisa Matos", [("Ciro Matos", 7, "Alergia a amendoim"), ("Nino Matos", 1, "")]),
    ("Fábio Reis", [("Olga Reis", 8, "")]),
    ("Gina Lopes", [("Teo Lopes", 5, ""), ("Lia Lopes", 9, "")]),
    ("Hugo Prado", [("Iris Prado", 6, "")]),
    ("Ivone Sales", [("Gael Sales", 10, ""), ("Mel Sales", 3, "Alergia a ovo")]),
    ("Jonas Pires", [("Raul Pires", 7, "")]),
    ("Kátia Nunes", [("Luna Nunes", 5, ""), ("Beto Nunes", 13, "")]),
    ("Luís Ramos", [("Cora Ramos", 8, "")]),
]
TURMAS = [
    ("A", "Bebês", 0, 2),
    ("B", "3-4", 3, 4),
    ("C", "5-6", 5, 6),
    ("D", "7-8", 7, 8),
    ("E", "9-11", 9, 11),
    ("F", "12-15", 12, 15),
]
TEMAS = [
    ("Cuidar da natureza", "Plantas, animais e o nosso quintal."),
    ("Amizade", "Como fazer e cuidar de um amigo."),
    ("Horta em copinhos", "Oficina para plantar e levar para casa."),
    ("Gratidão", "Perceber as coisas boas de cada dia."),
    ("Família", "As pessoas que cuidam da gente."),
    ("Respeito", "Cada um é de um jeito."),
]


def cpf_ficticio(numero: int) -> str:
    digitos = [int(d) for d in f"{100000000 + numero}"]
    for _ in range(2):
        peso = len(digitos) + 1
        resto = sum(d * (peso - i) for i, d in enumerate(digitos)) * 10 % 11
        digitos.append(resto % 10)
    return "".join(map(str, digitos))


async def _equipe(s: Servicos) -> list:
    pessoas = [
        ("Gil Andrade", GESTOR, [Perfil.GESTOR]),
        ("Nina Castro", INSTRUTORA, [Perfil.INSTRUTOR]),
        ("Otto Lins", INSTRUTOR, [Perfil.INSTRUTOR]),
    ]
    usuarios = []
    for nome, celular, perfis in pessoas:
        await s.acesso.criar_membro(None, nome, celular, perfis, SENHA_INICIAL)
        token = await s.acesso.entrar_equipe(celular, SENHA_INICIAL, "demonstracao")
        await s.acesso.trocar_senha(await s.acesso.identificar(token), SENHA_INICIAL, SENHA)
        usuarios.append(await s.acesso.identificar(token))
    return usuarios


async def preencher(s: Servicos, hoje: date) -> None:
    gil, nina, otto = await _equipe(s)
    dias = lambda n: hoje + timedelta(days=n)  # noqa: E731
    atual = await s.gestao.criar_periodo(
        gil, DadosPeriodo(str(hoje.year), dias(-120), dias(60)), None
    )
    for letra, faixa, minima, maxima in TURMAS:
        instrutores = [nina.id] if letra in "CD" else [otto.id]
        dados = DadosTurma(letra, faixa, minima, maxima, 12, instrutores)
        await s.gestao.salvar_turma(gil, dados, periodo_id=atual.id)
    proximo = await s.gestao.criar_periodo(
        gil,
        DadosPeriodo(
            str(hoje.year + 1),
            dias(70),
            dias(330),
            inscricoes_de=dias(-10),
            inscricoes_ate=dias(30),
            termo_texto="As aulas são às sextas, das 19h às 20h.\n"
            "Chegue dez minutos antes e avise a equipe sobre qualquer restrição alimentar.",
            convite_link="https://chat.whatsapp.com/convite-de-exemplo",
            convite_mensagem="Entre no grupo das famílias para receber os avisos das aulas.",
        ),
        atual.id,
    )

    corte = atual.data_corte_idade
    familias = []
    for i, (responsavel, filhos) in enumerate(FAMILIAS, 1):
        token = await s.acesso.cadastrar_responsavel(
            responsavel, f"649000000{i:02d}", cpf_ficticio(i), "demonstracao"
        )
        usuario = await s.acesso.identificar(token)
        ids = []
        for nome, idade, restricao in filhos:
            nascimento = date(corte.year - idade, corte.month, 1) - timedelta(days=20 * i)
            id = await s.familia.incluir_filho(usuario, DadosCrianca(nome, nascimento, restricao))
            await s.gestao.inscrever(gil, id, atual.id, None)
            ids.append(id)
        familias.append((usuario, ids))
    await s.gestao.encaixar(gil, atual.id, gravar=True)
    await s.gestao.publicar_turmas(gil, atual.id)
    # A primeira família ainda não renovou, para mostrar a renovação.
    for i, (usuario, ids) in enumerate(familias[1:]):
        tamanhos = {id: f"{6 + 2 * (i % 4)} anos" for id in ids}
        await s.familia.renovar(usuario, proximo.id, tamanhos, True)

    temas = [await s.planejamento.salvar_tema(gil, DadosTema(t, d)) for t, d in TEMAS]
    sexta = hoje - timedelta(days=(hoje.weekday() - 4) % 7)
    encontros = [
        DadosEncontro(
            sexta + timedelta(days=7 * (i - 4)),
            time(19),
            time(20),
            TipoEncontro.OFICINA if i % len(temas) == 2 else TipoEncontro.AULA,
            temas[i % len(temas)].id,
        )
        for i in range(11)
    ]
    turmas = {t.letra: t for t in await s.gestao.listar_turmas(gil, atual.id)}
    for letra in "CD":
        await s.planejamento.salvar_cronograma(gil, turmas[letra].id, encontros, True)

    turma = turmas["D"].id
    cronograma = await s.planejamento.ver_cronograma(nina, turma)
    alunos = await s.sala.alunos(nina, turma)
    for i, encontro in enumerate(cronograma.encontros[:4]):
        presencas = {
            a.id: Situacao.FALTA if (i + j) % 5 == 0 else Situacao.PRESENTE
            for j, a in enumerate(alunos)
        }
        await s.sala.salvar_chamada(nina, turma, encontro.id, presencas)

    encontro = next(
        e for e in cronograma.encontros if e.tema == "Cuidar da natureza" and e.data > hoje
    )
    plano = await s.planejamento.criar_plano(nina, turma, encontro.id, None)
    await s.planejamento.salvar_plano(
        nina,
        plano.id,
        DadosPlano(
            "Perceber que plantas e animais precisam de cuidado e escolher uma atitude "
            "para praticar em casa.",
            [
                Momento("Acolhida", 10, "Música de boas-vindas e roda de novidades."),
                Momento("História", 15, "A sementinha que queria ver o sol."),
                Momento("Mão na terra", 20, "Cada criança planta uma semente no copinho."),
                Momento("Conversa", 10, "Do que uma planta precisa? E um amigo?"),
                Momento("Despedida", 5, "Combinar quem rega a plantinha em casa."),
            ],
            ["Sementes de girassol", "Copinhos e terra", "Lápis de cor"],
            "",
            StatusPlano.PRONTO,
        ),
    )


async def executar() -> None:
    config = Config()
    if "demonstracao" not in config.mongo_banco:
        # As senhas daqui são públicas: nunca podem parar no banco de verdade.
        raise SystemExit("Defina MONGO_BANCO=portal_demonstracao para usar este comando.")
    async with AsyncMongoClient(config.mongo_url, serverSelectionTimeoutMS=5000) as cliente:
        banco = cliente[config.mongo_banco]
        if await banco.equipe.find_one():
            raise SystemExit("O banco de demonstração já está preenchido.")
        await criar_indices(banco)
        await preencher(montar(cliente, config), RelogioLocal().agora().date())
    print(f"Pronto. Gestão: {GESTOR} | Instrutora: {INSTRUTORA} | Senha: {SENHA}")
    print(f"Família: 64900000001, CPF {cpf_ficticio(1)}")


def main() -> None:
    asyncio.run(executar())


if __name__ == "__main__":
    main()
