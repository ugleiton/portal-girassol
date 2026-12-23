import { useState, type FormEvent, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { chamar } from "../api";
import { Aviso, Campo, LinkGitHub, useAcao } from "../ui";

type Props = { entrou: () => Promise<void> };

function mascarar(valor: string, partes: [number, string][]) {
  const n = valor.replace(/\D/g, "");
  let texto = "";
  let i = 0;
  for (const [tamanho, antes] of partes) {
    if (i >= n.length) break;
    texto += antes + n.slice(i, i + tamanho);
    i += tamanho;
  }
  return texto;
}
const mascaraCelular = (v: string) => mascarar(v, [[2, "("], [5, ") "], [4, "-"]]);
const mascaraCpf = (v: string) => mascarar(v, [[3, ""], [3, "."], [3, "."], [2, "-"]]);

function Capa({ titulo, enviar, children }: { titulo: string; enviar: (e: FormEvent) => void; children: ReactNode }) {
  return (
    <div className="entrada">
      <img src="/girassol.svg" alt="" />
      <form className="cartao" onSubmit={enviar}>
        <h1>{titulo}</h1>
        {children}
      </form>
      <LinkGitHub />
    </div>
  );
}

export function EntrarFamilia({ entrou }: Props) {
  const [novo, setNovo] = useState(false);
  const [d, setD] = useState({ nome: "", celular: "", cpf: "" });
  const { ocupado, erro, setErro, executar } = useAcao();
  return (
    <Capa
      titulo={novo ? "Vamos nos conhecer" : "Que bom ter vocês aqui!"}
      enviar={(e) => {
        e.preventDefault();
        void executar(async () => {
          if (novo) await chamar("POST", "/acesso/cadastro", d);
          else await chamar("POST", "/acesso/responsavel", { celular: d.celular, cpf: d.cpf });
          await entrou();
        });
      }}
    >
      {novo && (
        <Campo rotulo="Seu nome completo">
          <input required autoComplete="name" value={d.nome} onChange={(e) => setD({ ...d, nome: e.target.value })} />
        </Campo>
      )}
      <Campo rotulo="Celular com DDD">
        <input required inputMode="tel" autoComplete="tel-national" placeholder="(64) 90000-0000" value={d.celular}
          onChange={(e) => setD({ ...d, celular: mascaraCelular(e.target.value) })} />
      </Campo>
      <Campo rotulo="CPF" dica={novo ? undefined : "No primeiro acesso, o CPF informado passa a ser a sua senha."}>
        <input required inputMode="numeric" autoComplete="off" placeholder="000.000.000-00" value={d.cpf}
          onChange={(e) => setD({ ...d, cpf: mascaraCpf(e.target.value) })} />
      </Campo>
      <Aviso erro>{erro}</Aviso>
      <button className="botao largo" disabled={ocupado}>{novo ? "Continuar" : "Entrar"}</button>
      <button type="button" className="botao claro largo" onClick={() => { setNovo(!novo); setErro(""); }}>
        {novo ? "Já tenho cadastro" : "É minha primeira vez"}
      </button>
      <Link to="/equipe">Sou da equipe</Link>
    </Capa>
  );
}

export function EntrarEquipe({ entrou }: Props) {
  const [d, setD] = useState({ celular: "", senha: "" });
  const { ocupado, erro, executar } = useAcao();
  return (
    <Capa titulo="Equipe" enviar={(e) => {
      e.preventDefault();
      void executar(async () => { await chamar("POST", "/acesso/equipe", d); await entrou(); });
    }}>
      <Campo rotulo="Celular com DDD">
        <input required inputMode="tel" autoComplete="username" value={d.celular}
          onChange={(e) => setD({ ...d, celular: mascaraCelular(e.target.value) })} />
      </Campo>
      <Campo rotulo="Senha">
        <input required type="password" autoComplete="current-password" value={d.senha} onChange={(e) => setD({ ...d, senha: e.target.value })} />
      </Campo>
      <Aviso erro>{erro}</Aviso>
      <button className="botao largo" disabled={ocupado}>Entrar</button>
      <Link to="/">Sou pai, mãe ou responsável</Link>
    </Capa>
  );
}

export function TrocarSenha({ entrou }: Props) {
  const [d, setD] = useState({ atual: "", nova: "" });
  const { ocupado, erro, executar } = useAcao();
  return (
    <Capa titulo="Escolha a sua senha" enviar={(e) => {
      e.preventDefault();
      void executar(async () => { await chamar("POST", "/acesso/senha", d); await entrou(); });
    }}>
      <Campo rotulo="Senha inicial">
        <input required type="password" autoComplete="current-password" value={d.atual} onChange={(e) => setD({ ...d, atual: e.target.value })} />
      </Campo>
      <Campo rotulo="Nova senha" dica="Ao menos 8 caracteres.">
        <input required type="password" minLength={8} autoComplete="new-password" value={d.nova} onChange={(e) => setD({ ...d, nova: e.target.value })} />
      </Campo>
      <Aviso erro>{erro}</Aviso>
      <button className="botao largo" disabled={ocupado}>Salvar e entrar</button>
    </Capa>
  );
}
