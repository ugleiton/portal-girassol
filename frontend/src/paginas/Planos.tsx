import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { chamar, dia, hoje, hora, useDados, type Cronograma, type PlanoVista, type Tema, type TurmaVista } from "../api";
import { Aviso, Campo, Carregando, Dialogo, Imprimir, useAcao } from "../ui";

export function Planos() {
  const [tema, setTema] = useState("");
  const [meus, setMeus] = useState(false);
  const temas = useDados<Tema[]>("/temas");
  const { dados, erro } = useDados<PlanoVista[]>(`/planos?meus=${meus}${tema ? `&tema_id=${tema}` : ""}`);
  const [novo, setNovo] = useState<{ copiar?: PlanoVista } | null>(null);
  return (
    <main>
      <div className="linha entre"><h1>Planos de aula</h1><button className="botao" onClick={() => setNovo({})}>Novo plano</button></div>
      <div className="linha">
        <select aria-label="Tema" style={{ width: "auto", maxWidth: "100%" }} value={tema} onChange={(e) => setTema(e.target.value)}>
          <option value="">Todos os temas</option>{temas.dados?.map((t) => <option key={t.id} value={t.id}>{t.titulo}</option>)}
        </select>
        <label className="marcar"><input type="checkbox" checked={meus} onChange={(e) => setMeus(e.target.checked)} />Só os meus</label>
      </div>
      {!dados ? <Carregando erro={erro} /> : !dados.length ? <p>Nenhum plano por aqui ainda.</p> : (
        <div className="grade">
          {dados.map((v) => (
            <CartaoPlano key={v.plano.id} v={v} copiar={() => setNovo({ copiar: v })} />
          ))}
        </div>
      )}
      {novo && <NovoPlano copiar={novo.copiar} fechar={() => setNovo(null)} />}
    </main>
  );
}

function CartaoPlano({ v, copiar }: { v: PlanoVista; copiar: () => void }) {
  const pronto = v.plano.status === "pronto";
  return (
    <article className="cartao">
      <div className="linha entre"><h2>{v.tema}</h2><span className={pronto ? "selo folha" : "selo"}>{pronto ? "Pronto" : "Rascunho"}</span></div>
      <div>{v.turma} · {v.data ? dia(v.data) : v.periodo}<br />Por {v.autor}</div>
      <div className="linha">
        <Link className="botao claro" to={`/planos/${v.plano.id}`}>{v.pode_editar ? "Abrir" : "Ver"}</Link>
        <a className="botao claro" href={`/api/planos/${v.plano.id}/pdf`} target="_blank" rel="noreferrer">Imprimir</a>
        <button className="botao claro" onClick={copiar}>Copiar</button>
      </div>
    </article>
  );
}

/** Planos preparados para uma turma, a partir da próxima aula. */
export function PlanosDaTurma({ turma }: { turma: string }) {
  const { dados, erro } = useDados<PlanoVista[]>(`/planos?turma_id=${turma}`);
  const [novo, setNovo] = useState<{ copiar?: PlanoVista } | null>(null);
  if (!dados) return <Carregando erro={erro} />;
  const futuro = (v: PlanoVista) => !v.data || v.data >= hoje();
  const grupos: [string, PlanoVista[]][] = [
    ["Próximas aulas", dados.filter(futuro).reverse()], // a API devolve do mais recente ao mais antigo
    ["Aulas passadas", dados.filter((v) => !futuro(v))],
  ];
  return (
    <>
      <div><button className="botao" onClick={() => setNovo({})}>Novo plano</button></div>
      {!dados.length && <p>Nenhum plano de aula para esta turma ainda.</p>}
      {grupos.map(([titulo, planos]) => planos.length > 0 && (
        <section key={titulo} style={{ display: "grid", gap: 12 }}>
          <h2>{titulo}</h2>
          <div className="grade">{planos.map((v) => <CartaoPlano key={v.plano.id} v={v} copiar={() => setNovo({ copiar: v })} />)}</div>
        </section>
      ))}
      {novo && <NovoPlano copiar={novo.copiar} turmaInicial={novo.copiar ? "" : turma} fechar={() => setNovo(null)} />}
    </>
  );
}

function NovoPlano({ copiar, turmaInicial = "", fechar }: { copiar?: PlanoVista; turmaInicial?: string; fechar: () => void }) {
  const navegar = useNavigate();
  const turmas = useDados<TurmaVista[]>("/minhas-turmas");
  const [turma, setTurma] = useState(turmaInicial);
  const [encontro, setEncontro] = useState("");
  const [modelo, setModelo] = useState(copiar?.plano.id ?? "");
  const cronograma = useDados<Cronograma>(turma ? `/turmas/${turma}/cronograma` : null);
  const encontros = cronograma.dados?.encontros.filter((e) => !e.cancelado && e.data >= hoje() && (!copiar || e.tema_id === copiar.plano.tema_id));
  const tema = encontros?.find((e) => e.id === encontro)?.tema_id;
  const modelos = useDados<PlanoVista[]>(tema && !copiar ? `/planos?tema_id=${tema}` : null);
  const { ocupado, erro, executar } = useAcao();
  return (
    <Dialogo titulo={copiar ? `Copiar “${copiar.tema}”` : "Novo plano de aula"} fechar={fechar}>
      <Campo rotulo="Turma">
        <select value={turma} onChange={(e) => { setTurma(e.target.value); setEncontro(""); }}>
          <option value="">Escolha</option>{turmas.dados?.map((t) => <option key={t.id} value={t.id}>{t.periodo} · {t.nome}</option>)}
        </select>
      </Campo>
      {turma && (!encontros ? <Carregando erro={cronograma.erro} /> : !encontros.length
        ? <p>{copiar ? "Não há próximas datas com esse tema no cronograma da turma." : "Não há próximas datas no cronograma da turma."}</p>
        : <Campo rotulo="Data do cronograma">
            <select value={encontro} onChange={(e) => { setEncontro(e.target.value); if (!copiar) setModelo(""); }}>
              <option value="">Escolha</option>{encontros.map((e) => <option key={e.id} value={e.id!}>{dia(e.data)} · {e.tema}</option>)}
            </select>
          </Campo>)}
      {!copiar && !!modelos.dados?.length && (
        <Campo rotulo="Começar a partir de" dica="Planos que já existem sobre este tema.">
          <select value={modelo} onChange={(e) => setModelo(e.target.value)}>
            <option value="">Plano em branco</option>
            {modelos.dados.map((m) => <option key={m.plano.id} value={m.plano.id}>{m.turma}, {m.periodo}, por {m.autor}</option>)}
          </select>
        </Campo>
      )}
      <Aviso erro>{erro}</Aviso>
      <div className="linha">
        <button className="botao" disabled={!encontro || ocupado} onClick={() => executar(async () => {
          const { id } = await chamar<{ id: string }>("POST", "/planos", { turma_id: turma, encontro_id: encontro, copiar_de: modelo || null });
          navegar(`/planos/${id}`);
        })}>Começar</button>
        <button className="botao claro" onClick={fechar}>Voltar</button>
      </div>
    </Dialogo>
  );
}

export function Plano() {
  const { id = "" } = useParams();
  const { dados, erro } = useDados<PlanoVista>(`/planos/${id}`);
  if (!dados) return <main><Carregando erro={erro} /></main>;
  return <Editor key={id} v={dados} />;
}

function Editor({ v }: { v: PlanoVista }) {
  const navegar = useNavigate();
  const [p, setP] = useState({ ...v.plano, materiais: v.plano.materiais.join("\n") });
  const [mudou, setMudou] = useState(false);
  const [aviso, setAviso] = useState("");
  const { ocupado, erro, executar } = useAcao();
  const fixo = !v.pode_editar;
  const total = p.momentos.reduce((s, m) => s + (m.minutos || 0), 0);
  const mudar = (parte: Partial<typeof p>) => { setP({ ...p, ...parte }); setMudou(true); setAviso(""); };
  const momento = (i: number, parte: Partial<(typeof p.momentos)[0]>) => mudar({ momentos: p.momentos.map((m, j) => (i === j ? { ...m, ...parte } : m)) });
  const trocar = (i: number, j: number) => {
    const m = [...p.momentos];
    [m[i], m[j]] = [m[j], m[i]];
    mudar({ momentos: m });
  };
  useEffect(() => {
    if (!mudou) return;
    const avisar = (e: BeforeUnloadEvent) => e.preventDefault();
    window.addEventListener("beforeunload", avisar);
    return () => window.removeEventListener("beforeunload", avisar);
  }, [mudou]);
  const salvar = (status: "rascunho" | "pronto") => executar(async () => {
    await chamar("PUT", `/planos/${p.id}`, {
      objetivo: p.objetivo, momentos: p.momentos, materiais: p.materiais.split("\n"), observacoes: p.observacoes, status,
    });
    setP({ ...p, status });
    setMudou(false);
    setAviso(status === "pronto" ? "Plano pronto. Agora outros instrutores podem copiar." : "Rascunho salvo.");
  });
  return (
    <main>
      <div><Link to="/planos">Planos de aula</Link><h1>{v.tema}</h1>
        <span>{v.turma} · {v.data && `${dia(v.data)}, ${hora(v.inicio!)} às ${hora(v.fim!)}`} · por {v.autor}</span></div>
      {fixo && <Aviso>Este plano é de {v.autor}. Para usar, volte à lista e faça uma cópia.</Aviso>}
      <fieldset disabled={fixo} style={{ border: 0, padding: 0, margin: 0, display: "grid", gap: 16 }}>
        <Campo rotulo="O que queremos aprender"><textarea value={p.objetivo} onChange={(e) => mudar({ objetivo: e.target.value })} /></Campo>
        <div className="linha entre"><h2>Momentos da aula</h2>
          <span className={v.minutos_do_encontro && total > v.minutos_do_encontro ? "selo alerta" : "selo folha"}>{total}{v.minutos_do_encontro ? ` de ${v.minutos_do_encontro}` : ""} min</span></div>
        {p.momentos.map((m, i) => (
          <div className="cartao" key={i}>
            <div className="momento">
              <Campo rotulo="Momento"><input value={m.titulo} placeholder="Acolhida" onChange={(e) => momento(i, { titulo: e.target.value })} /></Campo>
              <Campo rotulo="Minutos"><input type="number" min={1} value={m.minutos || ""} onChange={(e) => momento(i, { minutos: Number(e.target.value) })} /></Campo>
              <textarea aria-label="Como será" placeholder="Como será" value={m.descricao} onChange={(e) => momento(i, { descricao: e.target.value })} />
            </div>
            {!fixo && <div className="linha">
              <button className="botao claro" disabled={i === 0} onClick={() => trocar(i, i - 1)}>Subir</button>
              <button className="botao claro" disabled={i === p.momentos.length - 1} onClick={() => trocar(i, i + 1)}>Descer</button>
              <button className="botao perigo" onClick={() => mudar({ momentos: p.momentos.filter((_, j) => j !== i) })}>Tirar</button>
            </div>}
          </div>
        ))}
        {!fixo && <button className="botao claro" onClick={() => mudar({ momentos: [...p.momentos, { titulo: "", minutos: 10, descricao: "" }] })}>Incluir momento</button>}
        <Campo rotulo="Materiais" dica="Um por linha."><textarea value={p.materiais} onChange={(e) => mudar({ materiais: e.target.value })} /></Campo>
        <Campo rotulo="Para lembrar"><textarea value={p.observacoes} onChange={(e) => mudar({ observacoes: e.target.value })} /></Campo>
      </fieldset>
      <Aviso erro>{erro}</Aviso>
      <Aviso>{aviso}</Aviso>
      {!fixo && <div className="linha">
        <button className="botao" disabled={ocupado} onClick={() => salvar("pronto")}>{p.status === "pronto" ? "Salvar" : "Salvar como pronto"}</button>
        <button className="botao claro" disabled={ocupado} onClick={() => salvar("rascunho")}>{p.status === "pronto" ? "Voltar para rascunho" : "Salvar rascunho"}</button>
        <button className="botao perigo" disabled={ocupado} onClick={() => {
          if (confirm("Apagar este plano de aula?")) void executar(async () => { await chamar("DELETE", `/planos/${p.id}`); navegar("/planos"); });
        }}>Apagar</button>
      </div>}
      {mudou ? <p>Salve para imprimir a versão atual.</p> : <Imprimir links={[{ rotulo: "Imprimir plano", url: `/planos/${p.id}/pdf` }]} />}
    </main>
  );
}
