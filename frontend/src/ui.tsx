import { useEffect, useRef, useState, type ReactNode } from "react";
import { chamar, ErroApi } from "./api";

export function LinkGitHub() {
  return (
    <a className="github" href="https://github.com/ugleiton/portal-girassol" target="_blank" rel="noreferrer" aria-label="Projeto no GitHub" title="Projeto no GitHub">
      <svg viewBox="0 0 16 16" width="26" height="26" fill="currentColor" aria-hidden="true">
        <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 2 .27c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z" />
      </svg>
    </a>
  );
}

export function Aviso({ erro, children }: { erro?: boolean; children: ReactNode }) {
  return children ? (
    <p className={erro ? "aviso erro" : "aviso"} role={erro ? "alert" : "status"}>
      {children}
    </p>
  ) : null;
}

export function Carregando({ erro }: { erro?: ErroApi | null }) {
  return erro ? <Aviso erro>{erro.message}</Aviso> : <p role="status">Carregando…</p>;
}

export function Campo({ rotulo, dica, children }: { rotulo: string; dica?: string; children: ReactNode }) {
  return (
    <label className="campo">
      {rotulo}
      {dica && <small>{dica}</small>}
      {children}
    </label>
  );
}

export function Dialogo({ titulo, fechar, children }: { titulo: string; fechar: () => void; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  return (
    <dialog ref={ref} aria-label={titulo} onCancel={(e) => { e.preventDefault(); fechar(); }}>
      <div>
        <h2>{titulo}</h2>
        {children}
      </div>
    </dialog>
  );
}

/** Executa uma ação mostrando o erro e bloqueando o segundo clique. */
export function useAcao() {
  const [ocupado, setOcupado] = useState(false);
  const [erro, setErro] = useState("");
  async function executar(acao: () => Promise<unknown>): Promise<boolean> {
    setOcupado(true);
    setErro("");
    try {
      await acao();
      return true;
    } catch (e) {
      setErro(e instanceof Error ? e.message : "Algo deu errado.");
      return false;
    } finally {
      setOcupado(false);
    }
  }
  return { ocupado, erro, setErro, executar };
}

export function Imprimir({ links }: { links: { rotulo: string; url: string }[] }) {
  const [economico, setEconomico] = useState(false);
  return (
    <div className="linha">
      {links.map((l) => (
        <a
          key={l.rotulo}
          className="botao claro"
          target="_blank"
          rel="noreferrer"
          href={`/api${l.url}${l.url.includes("?") ? "&" : "?"}economico=${economico}`}
        >
          {l.rotulo}
        </a>
      ))}
      <label className="marcar">
        <input type="checkbox" checked={economico} onChange={(e) => setEconomico(e.target.checked)} />
        Econômico
      </label>
    </div>
  );
}

export function FichaCrianca({
  inicial,
  salvar,
  fechar,
  rotulo = "Salvar",
}: {
  inicial?: { nome: string; nascimento: string | null; restricoes: string; observacoes: string };
  salvar: (d: { nome: string; nascimento: string; restricoes: string; observacoes: string }) => Promise<unknown>;
  fechar: () => void;
  rotulo?: string;
}) {
  const [d, setD] = useState({
    nome: inicial?.nome ?? "",
    nascimento: inicial?.nascimento ?? "",
    restricoes: inicial?.restricoes ?? "",
    observacoes: inicial?.observacoes ?? "",
  });
  const { ocupado, erro, executar } = useAcao();
  const mudar = (campo: keyof typeof d) => (e: { target: { value: string } }) => setD({ ...d, [campo]: e.target.value });
  return (
    <form onSubmit={(e) => { e.preventDefault(); void executar(() => salvar(d)); }} style={{ display: "grid", gap: 14 }}>
      <Campo rotulo="Nome completo da criança">
        <input required maxLength={120} value={d.nome} onChange={mudar("nome")} />
      </Campo>
      <Campo rotulo="Data de nascimento">
        <input required type="date" value={d.nascimento} onChange={mudar("nascimento")} />
      </Campo>
      <Campo rotulo="Restrição alimentar ou alergia" dica="Deixe em branco se não houver.">
        <textarea maxLength={1000} value={d.restricoes} onChange={mudar("restricoes")} />
      </Campo>
      <Campo rotulo="O que ajuda na adaptação?" dica="Do que gosta, o que incomoda, algo que devemos saber.">
        <textarea maxLength={2000} value={d.observacoes} onChange={mudar("observacoes")} />
      </Campo>
      <Aviso erro>{erro}</Aviso>
      <div className="linha">
        <button className="botao" disabled={ocupado}>{rotulo}</button>
        <button type="button" className="botao claro" onClick={fechar}>Voltar</button>
      </div>
    </form>
  );
}

/** Pede a senha duas vezes; o formulário só é enviado quando as duas são iguais. */
export function SenhaDupla({ rotulo, dica, mudar }: { rotulo: string; dica?: string; mudar: (senha: string) => void }) {
  const [senha, setSenha] = useState("");
  const [repetida, setRepetida] = useState("");
  const [visivel, setVisivel] = useState(false);
  const repetir = useRef<HTMLInputElement>(null);
  useEffect(() => {
    repetir.current?.setCustomValidity(senha === repetida ? "" : "As duas senhas precisam ser iguais.");
  }, [senha, repetida]);
  const tipo = visivel ? "text" : "password";
  return (
    <>
      <Campo rotulo={rotulo} dica={dica}>
        <input type={tipo} required minLength={8} autoComplete="new-password" value={senha}
          onChange={(e) => { setSenha(e.target.value); mudar(e.target.value); }} />
      </Campo>
      <Campo rotulo="Digite a senha novamente">
        <input ref={repetir} type={tipo} required autoComplete="new-password" value={repetida} onChange={(e) => setRepetida(e.target.value)} />
      </Campo>
      <label className="marcar"><input type="checkbox" checked={visivel} onChange={(e) => setVisivel(e.target.checked)} />Mostrar a senha</label>
    </>
  );
}

export function MinhaSenha({ fechar }: { fechar: () => void }) {
  const [atual, setAtual] = useState("");
  const [nova, setNova] = useState("");
  const [pronto, setPronto] = useState(false);
  const { ocupado, erro, executar } = useAcao();
  return (
    <Dialogo titulo="Trocar minha senha" fechar={fechar}>
      {pronto ? (
        <>
          <Aviso>Senha trocada.</Aviso>
          <button className="botao" onClick={fechar}>Fechar</button>
        </>
      ) : (
        <form style={{ display: "grid", gap: 14 }} onSubmit={(e) => {
          e.preventDefault();
          void executar(() => chamar("POST", "/acesso/senha", { atual, nova })).then((ok) => ok && setPronto(true));
        }}>
          <Campo rotulo="Senha atual">
            <input type="password" required autoComplete="current-password" value={atual} onChange={(e) => setAtual(e.target.value)} />
          </Campo>
          <SenhaDupla rotulo="Nova senha" dica="Ao menos 8 caracteres." mudar={setNova} />
          <Aviso erro>{erro}</Aviso>
          <div className="linha"><button className="botao" disabled={ocupado}>Trocar senha</button>
            <button type="button" className="botao claro" onClick={fechar}>Voltar</button></div>
        </form>
      )}
    </Dialogo>
  );
}
