import { useState } from "react";
import { anos, celular, chamar, dia, ErroApi, nomeTurma, useDados, type Inscricao, type Periodo, type Proposta, type Turma } from "../api";
import { Aviso, Campo, Carregando, Dialogo, useAcao } from "../ui";

export function SeletorPeriodo({ periodos, valor, mudar }: { periodos: Periodo[]; valor: string; mudar: (id: string) => void }) {
  return (
    <select aria-label="Período" style={{ width: "auto" }} value={valor} onChange={(e) => mudar(e.target.value)}>
      {periodos.map((p) => <option key={p.id} value={p.id}>{p.nome}</option>)}
    </select>
  );
}

export function Encaixe() {
  const periodos = useDados<Periodo[]>("/periodos");
  const [escolhido, setEscolhido] = useState("");
  const periodo = periodos.dados?.find((p) => p.id === escolhido) ?? periodos.dados?.[0];
  if (!periodos.dados) return <main><Carregando erro={periodos.erro} /></main>;
  if (!periodo) return <main><h1>Inscrições</h1><p>Crie o primeiro período para receber inscrições.</p></main>;
  return (
    <main>
      <div className="linha entre">
        <h1>Inscrições</h1>
        <SeletorPeriodo periodos={periodos.dados} valor={periodo.id} mudar={setEscolhido} />
      </div>
      <Quadro key={periodo.id} periodo={periodo} />
    </main>
  );
}

function Quadro({ periodo }: { periodo: Periodo }) {
  const turmas = useDados<Turma[]>(`/periodos/${periodo.id}/turmas`);
  const inscricoes = useDados<Inscricao[]>(`/periodos/${periodo.id}/inscricoes`);
  const [arrastada, setArrastada] = useState<string | null>(null);
  const [alvo, setAlvo] = useState<string | null>(null);
  const [excecao, setExcecao] = useState<{ inscricao: Inscricao; turma: string; mensagem: string } | null>(null);
  const [propostas, setPropostas] = useState<Proposta[] | null>(null);
  const [camisetas, setCamisetas] = useState(false);
  const { ocupado, erro, executar } = useAcao();
  if (!turmas.dados || !inscricoes.dados) return <Carregando erro={turmas.erro ?? inscricoes.erro} />;

  const lista = inscricoes.dados;
  const ativas = lista.filter((i) => i.status !== "cancelada");
  const canceladas = lista.filter((i) => i.status === "cancelada");
  const publicada = turmas.dados.length > 0 && turmas.dados.every((t) => t.publicada);
  const recarregar = () => { inscricoes.recarregar(); turmas.recarregar(); };

  const mover = (inscricao: Inscricao, turma: string, motivo = "") =>
    executar(async () => {
      try {
        await chamar("PATCH", `/inscricoes/${inscricao.id}/turma`, { turma_id: turma || null, motivo });
        setExcecao(null);
      } catch (e) {
        if (e instanceof ErroApi && e.codigo === 422 && !motivo && turma) {
          setExcecao({ inscricao, turma, mensagem: e.message });
          return;
        }
        throw e;
      }
      recarregar();
    });
  const status = (i: Inscricao, novo: string) =>
    executar(async () => { await chamar("PATCH", `/inscricoes/${i.id}/status/${novo}`); recarregar(); });

  const colunas = [{ id: "", nome: "Sem turma", vagas: null as number | null }, ...turmas.dados.map((t) => ({ id: t.id, nome: nomeTurma(t), vagas: t.vagas }))];
  return (
    <>
      <div className="linha">
        <button className="botao" disabled={ocupado} onClick={() => executar(async () =>
          setPropostas(await chamar<Proposta[]>("POST", `/periodos/${periodo.id}/encaixe/simular`)))}>
          Encaixar por idade
        </button>
        <button className="botao claro" disabled={ocupado} onClick={() => executar(async () => {
          await chamar(publicada ? "DELETE" : "POST", `/periodos/${periodo.id}/publicacao`);
          recarregar();
        })}>
          {publicada ? "Desfazer publicação" : "Publicar turmas"}
        </button>
        <button className="botao claro" onClick={() => setCamisetas(true)}>Camisetas</button>
        <span>{ativas.length} inscrições · idade em {dia(periodo.data_corte_idade)}</span>
      </div>
      <Aviso>{publicada ? "Turmas publicadas: famílias e instrutores já veem." : ""}</Aviso>
      <Aviso erro>{erro}</Aviso>
      <div className="quadro">
        {colunas.map((c) => {
          const itens = ativas.filter((i) => (i.turma_id ?? "") === c.id);
          return (
            <section key={c.id} className={alvo === c.id && arrastada ? "coluna alvo" : "coluna"} aria-label={c.nome}
              onDragOver={(e) => { e.preventDefault(); setAlvo(c.id); }}
              onDrop={(e) => {
                e.preventDefault();
                const i = ativas.find((x) => x.id === arrastada);
                setArrastada(null);
                if (i && (i.turma_id ?? "") !== c.id) void mover(i, c.id);
              }}>
              <h3>{c.nome} · {itens.length}{c.vagas !== null && ` de ${c.vagas}`}</h3>
              {itens.map((i) => (
                <article key={i.id} className="cartao" draggable onDragStart={() => setArrastada(i.id)} onDragEnd={() => setArrastada(null)}>
                  <b>{i.crianca}</b>
                  <div className="linha" style={{ gap: 6 }}>
                    <span className={i.fora_da_faixa || i.idade === null ? "selo alerta" : "selo folha"}>{anos(i.idade)}</span>
                    {i.status === "espera" && <span className="selo">Espera</span>}
                    {i.encaixe?.modo === "manual" && <span className="selo" title={i.encaixe.motivo}>Manual</span>}
                    {i.conferir.length > 0 && <span className="selo alerta" title={i.conferir.join("\n")}>Conferir</span>}
                  </div>
                  <small>{i.responsavel} · {celular(i.celular)}</small>
                  {i.encaixe?.motivo && <small>Motivo: {i.encaixe.motivo}</small>}
                  <select aria-label={`Mover ${i.crianca}`} value="" disabled={ocupado} onChange={(e) => {
                    const v = e.target.value;
                    if (v === "espera" || v === "cancelada") void status(i, v);
                    else void mover(i, v === "nenhuma" ? "" : v);
                  }}>
                    <option value="" disabled>Mover para…</option>
                    {turmas.dados!.filter((t) => t.id !== c.id).map((t) => (
                      <option key={t.id} value={t.id}>{nomeTurma(t)}{t.id === i.turma_sugerida_id ? " (sugerida)" : ""}</option>
                    ))}
                    {c.id && <option value="nenhuma">Sem turma</option>}
                    <option value="espera">Lista de espera</option>
                    <option value="cancelada">Cancelar inscrição</option>
                  </select>
                </article>
              ))}
            </section>
          );
        })}
      </div>
      {canceladas.length > 0 && (
        <details>
          <summary>{canceladas.length} inscrições canceladas</summary>
          {canceladas.map((i) => (
            <p key={i.id} className="linha">{i.crianca}
              <button className="botao claro" onClick={() => status(i, "enviada")}>Reativar</button></p>
          ))}
        </details>
      )}

      {propostas && (
        <ConfirmarEncaixe propostas={propostas} inscricoes={lista} turmas={turmas.dados} fechar={() => setPropostas(null)}
          confirmar={() => executar(async () => {
            await chamar("POST", `/periodos/${periodo.id}/encaixe`);
            setPropostas(null);
            recarregar();
          })} />
      )}
      {excecao && <Motivo {...excecao} fechar={() => setExcecao(null)} confirmar={(m) => mover(excecao.inscricao, excecao.turma, m)} />}
      {camisetas && <Camisetas periodo={periodo.id} fechar={() => setCamisetas(false)} />}
    </>
  );
}

function ConfirmarEncaixe({ propostas, inscricoes, turmas, fechar, confirmar }: {
  propostas: Proposta[]; inscricoes: Inscricao[]; turmas: Turma[]; fechar: () => void; confirmar: () => void;
}) {
  const nomes = new Map(inscricoes.map((i) => [i.id, i.crianca]));
  const encaixadas = propostas.filter((p) => p.turma_id);
  const sobra = propostas.filter((p) => !p.turma_id);
  return (
    <Dialogo titulo="Conferir o encaixe" fechar={fechar}>
      <p>{encaixadas.length} crianças serão colocadas nas turmas. Quem já tem turma não muda.</p>
      {turmas.map((t) => {
        const daqui = encaixadas.filter((p) => p.turma_id === t.id);
        return daqui.length > 0 && (
          <details key={t.id}><summary><b>{nomeTurma(t)}</b>: {daqui.length}</summary>{daqui.map((p) => <div key={p.inscricao_id}>{nomes.get(p.inscricao_id)}</div>)}</details>
        );
      })}
      {sobra.length > 0 && (
        <div><b>Ficam para você decidir</b>
          <ul>{sobra.map((p) => <li key={p.inscricao_id}>{nomes.get(p.inscricao_id)}: {p.motivo.toLowerCase()}</li>)}</ul></div>
      )}
      <div className="linha">
        <button className="botao" disabled={!encaixadas.length} onClick={confirmar}>Encaixar {encaixadas.length}</button>
        <button className="botao claro" onClick={fechar}>Voltar</button>
      </div>
    </Dialogo>
  );
}

function Motivo({ inscricao, mensagem, fechar, confirmar }: { inscricao: Inscricao; mensagem: string; fechar: () => void; confirmar: (m: string) => void }) {
  const [motivo, setMotivo] = useState("");
  return (
    <Dialogo titulo={`Mover ${inscricao.crianca}`} fechar={fechar}>
      <form style={{ display: "grid", gap: 14 }} onSubmit={(e) => { e.preventDefault(); confirmar(motivo); }}>
        <p>{mensagem}</p>
        <Campo rotulo="Motivo"><input required autoFocus maxLength={300} value={motivo} onChange={(e) => setMotivo(e.target.value)} /></Campo>
        <div className="linha"><button className="botao">Mover mesmo assim</button>
          <button type="button" className="botao claro" onClick={fechar}>Voltar</button></div>
      </form>
    </Dialogo>
  );
}

function Camisetas({ periodo, fechar }: { periodo: string; fechar: () => void }) {
  const { dados, erro } = useDados<{ turma: string; tamanho: string; quantidade: number }[]>(`/periodos/${periodo}/camisetas`);
  const total = new Map<string, number>();
  for (const l of dados ?? []) total.set(l.tamanho, (total.get(l.tamanho) ?? 0) + l.quantidade);
  return (
    <Dialogo titulo="Camisetas" fechar={fechar}>
      {!dados ? <Carregando erro={erro} /> : (
        <>
          <p className="linha">{[...total].map(([t, n]) => <span key={t} className="selo">{t}: {n}</span>)}</p>
          <table><thead><tr><th>Turma</th><th>Tamanho</th><th>Quantidade</th></tr></thead>
            <tbody>{dados.map((l) => <tr key={l.turma + l.tamanho}><td>{l.turma}</td><td>{l.tamanho}</td><td>{l.quantidade}</td></tr>)}</tbody></table>
        </>
      )}
      <button className="botao claro" onClick={fechar}>Fechar</button>
    </Dialogo>
  );
}
