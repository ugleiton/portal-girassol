import { useState } from "react";
import { chamar, useDados, type Tema } from "../api";
import { Aviso, Campo, Carregando, Dialogo, useAcao } from "../ui";

export function Temas() {
  const [arquivados, setArquivados] = useState(false);
  const { dados, erro, recarregar } = useDados<Tema[]>(`/temas?arquivados=${arquivados}`);
  const [editar, setEditar] = useState<Tema | "novo" | null>(null);
  return (
    <main>
      <div className="linha entre"><h1>Temas</h1><button className="botao" onClick={() => setEditar("novo")}>Novo tema</button></div>
      <label className="marcar"><input type="checkbox" checked={arquivados} onChange={(e) => setArquivados(e.target.checked)} />Mostrar arquivados</label>
      {!dados ? <Carregando erro={erro} /> : !dados.length ? <p>Cadastre os temas que serão usados nos cronogramas.</p> : (
        <div className="grade">
          {dados.map((t) => (
            <article className="cartao" key={t.id}>
              <h2>{t.titulo}</h2>
              {t.descricao && <div style={{ whiteSpace: "pre-line" }}>{t.descricao}</div>}
              <div className="linha">{t.idade_sugerida && <span className="selo">{t.idade_sugerida}</span>}{t.arquivado && <span className="selo alerta">Arquivado</span>}</div>
              {t.links.map((l) => <a key={l} href={l} target="_blank" rel="noreferrer" style={{ overflowWrap: "anywhere" }}>{l}</a>)}
              <button className="botao claro" onClick={() => setEditar(t)}>Editar</button>
            </article>
          ))}
        </div>
      )}
      {editar && <FormTema inicial={editar === "novo" ? null : editar} fechar={() => setEditar(null)} pronto={() => { setEditar(null); recarregar(); }} />}
    </main>
  );
}

function FormTema({ inicial, fechar, pronto }: { inicial: Tema | null; fechar: () => void; pronto: () => void }) {
  const [d, setD] = useState({
    titulo: inicial?.titulo ?? "", descricao: inicial?.descricao ?? "", idade_sugerida: inicial?.idade_sugerida ?? "",
    links: inicial?.links.join("\n") ?? "", arquivado: inicial?.arquivado ?? false,
  });
  const { ocupado, erro, executar } = useAcao();
  return (
    <Dialogo titulo={inicial ? "Editar tema" : "Novo tema"} fechar={fechar}>
      <form style={{ display: "grid", gap: 14 }} onSubmit={(e) => {
        e.preventDefault();
        const corpo = { ...d, links: d.links.split("\n") };
        void executar(() => inicial ? chamar("PUT", `/temas/${inicial.id}`, corpo) : chamar("POST", "/temas", corpo)).then((ok) => ok && pronto());
      }}>
        <Campo rotulo="Título"><input required maxLength={120} value={d.titulo} onChange={(e) => setD({ ...d, titulo: e.target.value })} /></Campo>
        <Campo rotulo="Descrição"><textarea value={d.descricao} onChange={(e) => setD({ ...d, descricao: e.target.value })} /></Campo>
        <Campo rotulo="Idade sugerida"><input maxLength={60} value={d.idade_sugerida} onChange={(e) => setD({ ...d, idade_sugerida: e.target.value })} /></Campo>
        <Campo rotulo="Links de apoio" dica="Um por linha."><textarea value={d.links} onChange={(e) => setD({ ...d, links: e.target.value })} /></Campo>
        {inicial && <label className="marcar"><input type="checkbox" checked={d.arquivado} onChange={(e) => setD({ ...d, arquivado: e.target.checked })} />Arquivar</label>}
        <Aviso erro>{erro}</Aviso>
        <div className="linha"><button className="botao" disabled={ocupado}>Salvar</button><button type="button" className="botao claro" onClick={fechar}>Voltar</button></div>
      </form>
    </Dialogo>
  );
}
