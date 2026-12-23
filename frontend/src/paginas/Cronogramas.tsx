import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { dia, hoje, hora, useDados, type Cronograma, type Periodo } from "../api";
import { Carregando } from "../ui";
import { EditorCronograma } from "./EditorCronograma";
import { SeletorPeriodo } from "./Encaixe";
import { VerCronograma } from "./Turmas";

export function Cronogramas({ gestor }: { gestor: boolean }) {
  const periodos = useDados<Periodo[]>("/periodos");
  // Período e turma ficam no endereço, para voltar ao mesmo lugar.
  const [busca, setBusca] = useSearchParams();
  const [pendente, setPendente] = useState(false);
  if (!periodos.dados) return <main><Carregando erro={periodos.erro} /></main>;
  const emAndamento = periodos.dados.find((p) => p.inicio <= hoje() && hoje() <= p.fim);
  const periodo = periodos.dados.find((p) => p.id === busca.get("periodo")) ?? emAndamento ?? periodos.dados[0];
  if (!periodo) return <main><h1>Cronograma</h1><p>Nenhum período cadastrado ainda.</p></main>;
  const ir = (destino: Record<string, string>) => {
    if (pendente && !confirm("Há mudanças que não foram salvas. Sair mesmo assim?")) return;
    setPendente(false);
    setBusca(destino, { replace: true });
  };
  return (
    <main>
      <div className="linha entre">
        <h1>Cronograma</h1>
        <SeletorPeriodo periodos={periodos.dados} valor={periodo.id} mudar={(id) => ir({ periodo: id })} />
      </div>
      <DoPeriodo key={periodo.id} periodo={periodo.id} gestor={gestor} turma={busca.get("turma") ?? ""} aoMudar={setPendente}
        escolher={(turma) => ir(turma ? { periodo: periodo.id, turma } : { periodo: periodo.id })} />
    </main>
  );
}

function DoPeriodo({ periodo, gestor, turma, escolher, aoMudar }: {
  periodo: string; gestor: boolean; turma: string; escolher: (turma: string) => void; aoMudar: (pendente: boolean) => void;
}) {
  const { dados, erro, recarregar } = useDados<Cronograma[]>(`/periodos/${periodo}/cronogramas`);
  if (!dados) return <Carregando erro={erro} />;
  if (!dados.length) return <p>{gestor ? "Este período ainda não tem turmas." : "Você não tem turmas publicadas neste período."}</p>;
  const atual = dados.find((c) => c.turma_id === turma);
  return (
    <>
      <div className="abas" role="tablist">
        <button role="tab" aria-selected={!atual} onClick={() => escolher("")}>Todas</button>
        {dados.map((c) => (
          <button key={c.turma_id} role="tab" aria-selected={c === atual} onClick={() => escolher(c.turma_id)}>{c.turma}</button>
        ))}
      </div>
      {!atual ? <Agenda cronogramas={dados} gestor={gestor} escolher={escolher} />
        : gestor ? <EditorCronograma key={atual.turma_id} cronograma={atual} recarregar={recarregar} aoMudar={aoMudar} />
        : <VerCronograma c={atual} />}
    </>
  );
}

const nomeDoMes = (data: string) =>
  new Date(`${data}T12:00:00`).toLocaleDateString("pt-BR", { month: "long", year: "numeric" });
const diaDaSemana = (data: string) => new Date(`${data}T12:00:00`).toLocaleDateString("pt-BR", { weekday: "long" });

function Agenda({ cronogramas, gestor, escolher }: { cronogramas: Cronograma[]; gestor: boolean; escolher: (turma: string) => void }) {
  const encontros = cronogramas
    .flatMap((c) => c.encontros.map((e) => ({ ...e, turma: c.turma, turma_id: c.turma_id })))
    .sort((a, b) => `${a.data}${a.inicio}${a.turma}`.localeCompare(`${b.data}${b.inicio}${b.turma}`));
  const vazias = cronogramas.filter((c) => !c.encontros.length);
  const rascunhos = cronogramas.filter((c) => c.encontros.length && !c.publicado);
  const meses = [...new Set(encontros.map((e) => e.data.slice(0, 7)))];
  const atalhos = (titulo: string, turmas: Cronograma[]) => gestor && turmas.length > 0 && (
    <div className="linha">
      <b>{titulo}</b>
      {turmas.map((c) => <button key={c.turma_id} className="botao claro" onClick={() => escolher(c.turma_id)}>{c.turma}</button>)}
    </div>
  );
  return (
    <>
      {atalhos("Sem cronograma:", vazias)}
      {atalhos("Ainda não publicado:", rascunhos)}
      {!encontros.length && !gestor && <p>O cronograma ainda não foi publicado.</p>}
      {meses.map((mes) => (
        <section key={mes} style={{ display: "grid", gap: 12 }}>
          <h2 className="mes">{nomeDoMes(`${mes}-01`)}</h2>
          {[...new Set(encontros.filter((e) => e.data.startsWith(mes)).map((e) => e.data))].map((data) => (
            <div className="cartao agenda" key={data}>
              <div><b>{dia(data).slice(0, 5)}</b><br />{diaDaSemana(data)}{data === hoje() && <><br /><span className="selo folha">Hoje</span></>}</div>
              <div>
                {encontros.filter((e) => e.data === data).map((e) => (
                  <button key={e.id} className="aula" onClick={() => escolher(e.turma_id)}>
                    <b>{e.turma}</b>
                    <span>{hora(e.inicio)} às {hora(e.fim)}</span>
                    <span>{e.tema}</span>
                    <span className={e.cancelado ? "selo alerta" : e.tipo === "oficina" ? "selo folha" : "selo"}>
                      {e.cancelado ? "Cancelado" : e.tipo === "oficina" ? "Oficina" : "Aula"}
                    </span>
                  </button>
                ))}
              </div>
            </div>
          ))}
        </section>
      ))}
    </>
  );
}
