import { useEffect, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { anos, celular, chamar, criancas, dia, hoje, hora, useDados, type Aluno, type Cronograma, type Encontro, type TurmaVista } from "../api";
import { Aviso, Carregando, Imprimir, useAcao } from "../ui";
import { EditorCronograma } from "./EditorCronograma";
import { PlanosDaTurma } from "./Planos";

export function MinhasTurmas() {
  const { dados, erro } = useDados<TurmaVista[]>("/minhas-turmas");
  if (!dados) return <main><Carregando erro={erro} /></main>;
  const periodos = [...new Set(dados.map((t) => t.periodo))];
  return (
    <main>
      <h1>Turmas</h1>
      {!dados.length && <p>Quando as turmas forem publicadas, as suas aparecem aqui.</p>}
      {periodos.map((p) => (
        <section key={p} style={{ display: "grid", gap: 12 }}>
          <h2>{p}</h2>
          <div className="grade">
            {dados.filter((t) => t.periodo === p).map((t) => (
              <Link key={t.id} to={`/turmas/${t.id}`} className="cartao" style={{ textDecoration: "none", color: "inherit" }}>
                <h2>{t.nome}</h2>
                <div>{criancas(t.criancas)}<br />{t.instrutores.join(", ") || "Sem instrutor"}</div>
              </Link>
            ))}
          </div>
        </section>
      ))}
    </main>
  );
}

const ABAS = { criancas: "Crianças", chamada: "Chamada", cronograma: "Cronograma", planos: "Planos", frequencia: "Frequência" };
type Aba = keyof typeof ABAS;

export function PaginaTurma({ gestor }: { gestor: boolean }) {
  const { id = "" } = useParams();
  // A aba fica no endereço para o botão voltar do navegador retornar a ela.
  const [busca, setBusca] = useSearchParams();
  const pedida = busca.get("aba") ?? "";
  const aba: Aba = pedida in ABAS ? (pedida as Aba) : "criancas";
  const cronograma = useDados<Cronograma>(`/turmas/${id}/cronograma`);
  const alunos = useDados<Aluno[]>(`/turmas/${id}/criancas`);
  if (!cronograma.dados || !alunos.dados) return <main><Carregando erro={cronograma.erro ?? alunos.erro} /></main>;
  const c = cronograma.dados;
  return (
    <main>
      <div><Link to="/turmas">Turmas</Link><h1>{c.turma}</h1><span>{c.periodo} · {criancas(alunos.dados.length)}</span></div>
      <div className="abas" role="tablist">
        {(Object.keys(ABAS) as Aba[]).map((a) => (
          <button key={a} role="tab" aria-selected={aba === a} onClick={() => setBusca({ aba: a }, { replace: true })}>{ABAS[a]}</button>
        ))}
      </div>
      {aba === "criancas" && <Lista id={id} alunos={alunos.dados} />}
      {aba === "chamada" && <Chamada id={id} alunos={alunos.dados} encontros={c.encontros} mudou={cronograma.recarregar} />}
      {aba === "cronograma" && (gestor
        ? <EditorCronograma cronograma={c} recarregar={cronograma.recarregar} />
        : <VerCronograma c={c} />)}
      {aba === "planos" && <PlanosDaTurma turma={id} />}
      {aba === "frequencia" && <Frequencia id={id} />}
    </main>
  );
}

function Lista({ id, alunos }: { id: string; alunos: Aluno[] }) {
  return (
    <>
      <Imprimir links={[
        { rotulo: "Imprimir chamada", url: `/turmas/${id}/lista/pdf` },
        { rotulo: "Imprimir lista completa", url: `/turmas/${id}/lista/pdf?completa=true` },
      ]} />
      {!alunos.length && <p>Nenhuma criança nesta turma ainda.</p>}
      <div className="grade">
        {alunos.map((a) => (
          <article className="cartao" key={a.id}>
            <div className="linha entre"><h2>{a.nome}</h2><span className="selo folha">{anos(a.idade)}</span></div>
            {a.restricoes && <span className="selo alerta">{a.restricoes}</span>}
            {a.responsaveis.map((r) => (
              <div key={r.nome + r.celular}>{r.nome}<br />{r.celular ? <a href={`tel:+55${r.celular}`}>{celular(r.celular)}</a> : "sem celular"}</div>
            ))}
            {a.observacoes && <div><b>Adaptação:</b> {a.observacoes}</div>}
          </article>
        ))}
      </div>
    </>
  );
}

type Situacao = "presente" | "falta" | "justificada";
const SITUACOES: [Situacao, string][] = [["presente", "Presente"], ["falta", "Falta"], ["justificada", "Justificou"]];

function Chamada({ id, alunos, encontros, mudou }: { id: string; alunos: Aluno[]; encontros: Encontro[]; mudou: () => void }) {
  const possiveis = encontros.filter((e) => !e.cancelado && e.data <= hoje());
  const [escolhido, setEscolhido] = useState(possiveis.at(-1)?.id ?? "");
  const atual = useDados<{ feita: boolean; presencas: Record<string, Situacao> }>(escolhido ? `/turmas/${id}/encontros/${escolhido}/chamada` : null);
  const [marcas, setMarcas] = useState<Record<string, Situacao>>({});
  const [salvo, setSalvo] = useState(false);
  const { ocupado, erro, executar } = useAcao();
  useEffect(() => { if (atual.dados) setMarcas(atual.dados.presencas); }, [atual.dados]);
  if (!possiveis.length) return <p>A chamada fica disponível no dia do primeiro encontro do cronograma.</p>;
  const faltam = alunos.filter((a) => !marcas[a.id]).length;
  return (
    <>
      <div className="linha">
        <select aria-label="Data da aula" style={{ width: "auto", maxWidth: "100%" }} value={escolhido} onChange={(e) => { setEscolhido(e.target.value); setSalvo(false); setMarcas({}); }}>
          {[...possiveis].reverse().map((e) => <option key={e.id} value={e.id!}>{dia(e.data)} · {e.tema}{e.chamada_feita ? " (feita)" : ""}</option>)}
        </select>
        <Imprimir links={[{ rotulo: "Imprimir", url: `/turmas/${id}/lista/pdf?encontro_id=${escolhido}` }]} />
      </div>
      {!atual.dados ? <Carregando erro={atual.erro} /> : (
        <>
          <button className="botao claro" onClick={() => setMarcas({ ...Object.fromEntries(alunos.map((a) => [a.id, "presente"])), ...marcas })}>Marcar os demais como presentes</button>
          {alunos.map((a) => (
            <div className="cartao" key={a.id}>
              <div className="linha entre">
                <span><b>{a.nome}</b> {a.restricoes && <><br /><span className="selo alerta">{a.restricoes}</span></>}</span>
                <div className="presenca" role="group" aria-label={a.nome}>
                  {SITUACOES.map(([s, nome]) => (
                    <button key={s} aria-pressed={marcas[a.id] === s} onClick={() => { setSalvo(false); setMarcas({ ...marcas, [a.id]: s }); }}>{nome}</button>
                  ))}
                </div>
              </div>
            </div>
          ))}
          <Aviso erro>{erro}</Aviso>
          <Aviso>{salvo ? "Chamada salva." : ""}</Aviso>
          <button className="botao" disabled={ocupado || faltam > 0 || !alunos.length} onClick={() => executar(async () => {
            const presencas = Object.fromEntries(alunos.map((a) => [a.id, marcas[a.id]]));
            await chamar("PUT", `/turmas/${id}/encontros/${escolhido}/chamada`, { presencas });
            setSalvo(true);
            mudou();
          })}>{faltam ? `Falta marcar ${criancas(faltam)}` : "Salvar chamada"}</button>
        </>
      )}
    </>
  );
}

export function VerCronograma({ c }: { c: Cronograma }) {
  const navegar = useNavigate();
  const { ocupado, erro, executar } = useAcao();
  if (!c.encontros.length) return <p>O cronograma ainda não foi publicado.</p>;
  return (
    <>
      <Imprimir links={[{ rotulo: "Imprimir cronograma", url: `/turmas/${c.turma_id}/cronograma/pdf` }]} />
      <Aviso erro>{erro}</Aviso>
      {c.encontros.map((e) => (
        <div className="cartao" key={e.id}>
          <div className="linha entre">
            <span><b>{dia(e.data)} · {e.tema}</b><br />{hora(e.inicio)} às {hora(e.fim)}</span>
            <span className={e.cancelado ? "selo alerta" : e.tipo === "oficina" ? "selo folha" : "selo"}>{e.cancelado ? "Cancelado" : e.tipo === "oficina" ? "Oficina" : "Aula"}</span>
          </div>
          {!e.cancelado && e.data >= hoje() && (
            <button className="botao claro" disabled={ocupado} onClick={() => executar(async () => {
              const { id } = await chamar<{ id: string }>("POST", "/planos", { turma_id: c.turma_id, encontro_id: e.id });
              navegar(`/planos/${id}`);
            })}>Montar plano de aula</button>
          )}
        </div>
      ))}
    </>
  );
}

function Frequencia({ id }: { id: string }) {
  const { dados, erro } = useDados<{ crianca_id: string; nome: string; presente: number; falta: number; justificada: number }[]>(`/turmas/${id}/frequencia`);
  if (!dados) return <Carregando erro={erro} />;
  return (
    <div className="rola"><table>
      <thead><tr><th>Criança</th><th>Presenças</th><th>Faltas</th><th>Justificadas</th></tr></thead>
      <tbody>{dados.map((f) => <tr key={f.crianca_id}><td><b>{f.nome}</b></td><td>{f.presente}</td><td>{f.falta}</td><td>{f.justificada}</td></tr>)}</tbody>
    </table></div>
  );
}
