import { useEffect, useRef, useState, type ReactNode } from "react";
import { ErroApi } from "./api";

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
