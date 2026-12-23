import { useEffect, useState } from "react";
import { chamar, hora, useDados, type Cronograma, type Encontro, type Tema, type TurmaVista } from "../api";
import { Aviso, Campo, Carregando, Imprimir, useAcao } from "../ui";

function maisUmaSemana(data: string) {
  const [a, m, d] = data.split("-").map(Number);
  const nova = new Date(Date.UTC(a, m - 1, d + 7));
  return nova.toISOString().slice(0, 10);
}

export function EditorCronograma({ cronograma, recarregar, aoMudar }: {
  cronograma: Cronograma; recarregar: () => void; aoMudar?: (pendente: boolean) => void;
}) {
  const temas = useDados<Tema[]>("/temas?arquivados=true");
  const turmas = useDados<TurmaVista[]>("/minhas-turmas");
  const [encontros, setEncontros] = useState<Encontro[]>([]);
  const [publicado, setPublicado] = useState(false);
  const [mudou, setMudou] = useState(false);
  const [origem, setOrigem] = useState("");
  const [aviso, setAviso] = useState("");
  const { ocupado, erro, executar } = useAcao();
  useEffect(() => {
    setEncontros(cronograma.encontros.map((e) => ({ ...e, inicio: hora(e.inicio), fim: hora(e.fim) })));
    setPublicado(cronograma.publicado);
    setMudou(false);
  }, [cronograma]);
  useEffect(() => aoMudar?.(mudou), [mudou, aoMudar]);
  if (!temas.dados || !turmas.dados) return <Carregando erro={temas.erro ?? turmas.erro} />;

  const alterar = (i: number, parte: Partial<Encontro>) => {
    setEncontros(encontros.map((e, j) => (i === j ? { ...e, ...parte } : e)));
    setMudou(true);
    setAviso("");
  };
  const incluir = () => {
    const ultimo = encontros.at(-1);
    setEncontros([...encontros, {
      id: null, data: ultimo?.data ? maisUmaSemana(ultimo.data) : "", inicio: ultimo?.inicio ?? "19:00", fim: ultimo?.fim ?? "20:00",
      tipo: "aula", tema_id: "", cancelado: false,
    }]);
    setMudou(true);
    setAviso("");
  };
  const url = `/turmas/${cronograma.turma_id}/cronograma`;
  return (
    <>
      {!temas.dados.length && <Aviso erro>Cadastre os temas antes de montar o cronograma.</Aviso>}
      {encontros.length > 0 && !mudou && <Imprimir links={[{ rotulo: "Imprimir cronograma", url: `${url}/pdf` }]} />}
      {!cronograma.encontros.length && !encontros.length && (
        <section className="cartao">
          <h2>Copiar de outra turma ou ano</h2>
          <Campo rotulo="Turma de origem" dica="As datas são ajustadas ao período, mantendo o dia da semana.">
            <select value={origem} onChange={(e) => setOrigem(e.target.value)}>
              <option value="">Escolha</option>
              {turmas.dados.filter((t) => t.id !== cronograma.turma_id).map((t) => <option key={t.id} value={t.id}>{t.periodo} · {t.nome}</option>)}
            </select>
          </Campo>
          <button className="botao claro" disabled={!origem || ocupado} onClick={() => executar(async () => {
            const r = await chamar<{ fora_do_periodo: number }>("POST", `${url}/copia`, { origem_turma_id: origem });
            setAviso(r.fora_do_periodo ? `Copiado. ${r.fora_do_periodo} encontros ficaram fora do período e não vieram.` : "Copiado. Confira as datas e publique.");
            recarregar();
          })}>Copiar cronograma</button>
        </section>
      )}
      {encontros.map((e, i) => (
        <div className="cartao encontro" key={e.id ?? `novo-${i}`}>
          <Campo rotulo="Data"><input type="date" value={e.data} onChange={(x) => alterar(i, { data: x.target.value })} /></Campo>
          <Campo rotulo="Início"><input type="time" value={e.inicio} onChange={(x) => alterar(i, { inicio: x.target.value })} /></Campo>
          <Campo rotulo="Fim"><input type="time" value={e.fim} onChange={(x) => alterar(i, { fim: x.target.value })} /></Campo>
          <Campo rotulo="Tipo">
            <select value={e.tipo} onChange={(x) => alterar(i, { tipo: x.target.value as Encontro["tipo"] })}><option value="aula">Aula</option><option value="oficina">Oficina</option></select>
          </Campo>
          <Campo rotulo="Tema">
            <select value={e.tema_id} onChange={(x) => alterar(i, { tema_id: x.target.value })}>
              <option value="">Escolha</option>
              {temas.dados!.filter((t) => !t.arquivado || t.id === e.tema_id).map((t) => <option key={t.id} value={t.id}>{t.titulo}</option>)}
            </select>
          </Campo>
          <div className="linha">
            {e.id && !e.chamada_feita && <label className="marcar"><input type="checkbox" checked={e.cancelado} onChange={(x) => alterar(i, { cancelado: x.target.checked })} />Cancelado</label>}
            {e.chamada_feita ? <span className="selo folha">Chamada feita</span> : (
              <button className="botao perigo" onClick={() => { setEncontros(encontros.filter((_, j) => j !== i)); setMudou(true); }}>Tirar</button>
            )}
          </div>
        </div>
      ))}
      <button className="botao claro" onClick={incluir}>Incluir encontro</button>
      <label className="marcar"><input type="checkbox" checked={publicado} onChange={(e) => { setPublicado(e.target.checked); setMudou(true); }} />Publicado para os instrutores</label>
      <Aviso erro>{erro}</Aviso>
      <Aviso>{aviso}</Aviso>
      <button className="botao" disabled={ocupado || !mudou || encontros.some((e) => !e.data || !e.tema_id)} onClick={() => executar(async () => {
        await chamar("PUT", url, { publicado, encontros: encontros.map(({ tema: _t, chamada_feita: _c, ...e }) => e) });
        setAviso("Cronograma salvo.");
        recarregar();
      })}>Salvar cronograma</button>
    </>
  );
}
