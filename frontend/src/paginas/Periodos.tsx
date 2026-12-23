import { useState } from "react";
import { chamar, dia, nomeTurma, useDados, type Membro, type Periodo, type Turma } from "../api";
import { Aviso, Campo, Carregando, Dialogo, useAcao } from "../ui";

export function Periodos() {
  const { dados, erro, recarregar } = useDados<Periodo[]>("/periodos");
  const [editar, setEditar] = useState<Periodo | "novo" | null>(null);
  const [aberto, setAberto] = useState<string | null>(null);
  if (!dados) return <main><Carregando erro={erro} /></main>;
  return (
    <main>
      <div className="linha entre"><h1>Períodos</h1><button className="botao" onClick={() => setEditar("novo")}>Novo período</button></div>
      <section className="cartao">
        <h2>Link de inscrição</h2>
        <div className="linha">
          <img className="qr" src="/api/qrcode.svg" alt="QR code do link de inscrição" />
          <p>Mostre ou imprima este QR code. As famílias entram com celular e CPF.<br /><a href="/api/qrcode.svg" target="_blank" rel="noreferrer">Abrir em tela cheia</a></p>
        </div>
      </section>
      {dados.map((p) => (
        <section className="cartao" key={p.id}>
          <div className="linha entre"><h2>{p.nome}</h2><button className="botao claro" onClick={() => setEditar(p)}>Editar</button></div>
          <div>De {dia(p.inicio)} a {dia(p.fim)} · idade em {dia(p.data_corte_idade)}<br />
            {p.inscricoes_de ? `Inscrições de ${dia(p.inscricoes_de)} a ${dia(p.inscricoes_ate)}` : "Inscrições fechadas"}
            {p.convite_link && <><br />Convite: <a href={p.convite_link} target="_blank" rel="noreferrer" style={{ overflowWrap: "anywhere" }}>{p.convite_link}</a></>}</div>
          <button className="botao claro" aria-expanded={aberto === p.id} onClick={() => setAberto(aberto === p.id ? null : p.id)}>
            {aberto === p.id ? "Esconder turmas" : "Ver turmas"}
          </button>
          {aberto === p.id && <TurmasDoPeriodo periodo={p} />}
        </section>
      ))}
      {editar && (
        <FormPeriodo inicial={editar === "novo" ? null : editar} periodos={dados} fechar={() => setEditar(null)}
          pronto={() => { setEditar(null); recarregar(); }} />
      )}
    </main>
  );
}

function FormPeriodo({ inicial, periodos, fechar, pronto }: { inicial: Periodo | null; periodos: Periodo[]; fechar: () => void; pronto: () => void }) {
  const [d, setD] = useState({
    nome: inicial?.nome ?? "", inicio: inicial?.inicio ?? "", fim: inicial?.fim ?? "",
    inscricoes_de: inicial?.inscricoes_de ?? "", inscricoes_ate: inicial?.inscricoes_ate ?? "",
    data_corte_idade: inicial?.data_corte_idade ?? "", termo_texto: inicial?.termo_texto ?? periodos[0]?.termo_texto ?? "",
    convite_link: inicial?.convite_link ?? "", convite_mensagem: inicial?.convite_mensagem ?? "",
  });
  const [copiar, setCopiar] = useState(periodos[0]?.id ?? "");
  const { ocupado, erro, executar } = useAcao();
  const campo = (nome: keyof typeof d, rotulo: string, obrigatorio = true, dica?: string) => (
    <Campo rotulo={rotulo} dica={dica}>
      <input type={nome === "nome" ? "text" : "date"} required={obrigatorio} value={d[nome]} onChange={(e) => setD({ ...d, [nome]: e.target.value })} />
    </Campo>
  );
  return (
    <Dialogo titulo={inicial ? `Período ${inicial.nome}` : "Novo período"} fechar={fechar}>
      <form style={{ display: "grid", gap: 14 }} onSubmit={(e) => {
        e.preventDefault();
        const corpo = { ...d, inscricoes_de: d.inscricoes_de || null, inscricoes_ate: d.inscricoes_ate || null, data_corte_idade: d.data_corte_idade || null };
        void executar(() => inicial
          ? chamar("PUT", `/periodos/${inicial.id}`, corpo)
          : chamar("POST", "/periodos", { ...corpo, copiar_turmas_de: copiar || null })).then((ok) => ok && pronto());
      }}>
        {campo("nome", "Nome", true, "Por exemplo, 2027 ou 2027/1.")}
        <div className="duas">{campo("inicio", "Início")}{campo("fim", "Fim")}</div>
        <div className="duas">{campo("inscricoes_de", "Inscrições de", false)}{campo("inscricoes_ate", "Inscrições até", false)}</div>
        {campo("data_corte_idade", "Data para calcular a idade", false, "Em branco, usa 1º de março.")}
        {!inicial && periodos.length > 0 && (
          <Campo rotulo="Copiar as turmas de">
            <select value={copiar} onChange={(e) => setCopiar(e.target.value)}>
              <option value="">Não copiar</option>{periodos.map((p) => <option key={p.id} value={p.id}>{p.nome}</option>)}
            </select>
          </Campo>
        )}
        <Campo rotulo="Comunicado para os pais" dica="Aparece na inscrição, e o aceite fica registrado.">
          <textarea value={d.termo_texto} onChange={(e) => setD({ ...d, termo_texto: e.target.value })} />
        </Campo>
        <Campo rotulo="Link de convite" dica="Por exemplo, o grupo do WhatsApp. Só aparece para quem concluir a inscrição.">
          <input type="url" pattern="https://.*" title="O link precisa começar com https://" maxLength={500} placeholder="https://chat.whatsapp.com/…"
            value={d.convite_link} onChange={(e) => setD({ ...d, convite_link: e.target.value })} />
        </Campo>
        <Campo rotulo="Mensagem do convite">
          <textarea maxLength={1000} placeholder="Entre no grupo das famílias para receber os avisos."
            value={d.convite_mensagem} onChange={(e) => setD({ ...d, convite_mensagem: e.target.value })} />
        </Campo>
        <Aviso erro>{erro}</Aviso>
        <div className="linha"><button className="botao" disabled={ocupado}>Salvar</button>
          <button type="button" className="botao claro" onClick={fechar}>Voltar</button></div>
      </form>
    </Dialogo>
  );
}

function TurmasDoPeriodo({ periodo }: { periodo: Periodo }) {
  const { dados, erro, recarregar } = useDados<Turma[]>(`/periodos/${periodo.id}/turmas`);
  const equipe = useDados<Membro[]>("/equipe");
  const [editar, setEditar] = useState<Turma | "nova" | null>(null);
  if (!dados || !equipe.dados) return <Carregando erro={erro ?? equipe.erro} />;
  const nomes = new Map(equipe.dados.map((m) => [m.id, m.nome]));
  return (
    <>
      <div className="grade">
        {dados.map((t) => (
          <div className="cartao" key={t.id}>
            <h3>{nomeTurma(t)}</h3>
            <div>De {t.idade_minima} a {t.idade_maxima} anos · {t.vagas === null ? "sem limite de vagas" : `${t.vagas} vagas`}<br />
              {t.instrutores_ids.map((i) => nomes.get(i)).filter(Boolean).join(", ") || "Sem instrutor"}</div>
            <button className="botao claro" onClick={() => setEditar(t)}>Editar</button>
          </div>
        ))}
      </div>
      <button className="botao claro" onClick={() => setEditar("nova")}>Incluir turma</button>
      {editar && (
        <FormTurma periodo={periodo.id} inicial={editar === "nova" ? null : editar} fechar={() => setEditar(null)}
          instrutores={equipe.dados.filter((m) => m.ativo && m.perfis.includes("instrutor"))}
          pronto={() => { setEditar(null); recarregar(); }} />
      )}
    </>
  );
}

function FormTurma({ periodo, inicial, instrutores, fechar, pronto }: {
  periodo: string; inicial: Turma | null; instrutores: Membro[]; fechar: () => void; pronto: () => void;
}) {
  const [d, setD] = useState({
    letra: inicial?.letra ?? "", faixa: inicial?.faixa ?? "", minima: String(inicial?.idade_minima ?? ""),
    maxima: String(inicial?.idade_maxima ?? ""), vagas: String(inicial?.vagas ?? ""),
    // Quem saiu da equipe não volta a ser salvo na turma.
    instrutores: (inicial?.instrutores_ids ?? []).filter((id) => instrutores.some((m) => m.id === id)),
  });
  const { ocupado, erro, executar } = useAcao();
  const mudar = (c: "letra" | "faixa" | "minima" | "maxima" | "vagas") => (e: { target: { value: string } }) => setD({ ...d, [c]: e.target.value });
  return (
    <Dialogo titulo={inicial ? `Turma ${nomeTurma(inicial)}` : "Nova turma"} fechar={fechar}>
      <form style={{ display: "grid", gap: 14 }} onSubmit={(e) => {
        e.preventDefault();
        const corpo = {
          letra: d.letra, faixa: d.faixa, idade_minima: Number(d.minima), idade_maxima: Number(d.maxima),
          vagas: d.vagas ? Number(d.vagas) : null, instrutores_ids: d.instrutores,
        };
        void executar(() => inicial ? chamar("PUT", `/turmas/${inicial.id}`, corpo) : chamar("POST", `/periodos/${periodo}/turmas`, corpo))
          .then((ok) => ok && pronto());
      }}>
        <div className="duas">
          <Campo rotulo="Letra"><input required maxLength={4} placeholder="B" value={d.letra} onChange={mudar("letra")} /></Campo>
          <Campo rotulo="Faixa"><input required maxLength={30} placeholder="3-4" value={d.faixa} onChange={mudar("faixa")} /></Campo>
        </div>
        <div className="duas">
          <Campo rotulo="Idade mínima"><input required type="number" min={0} max={17} value={d.minima} onChange={mudar("minima")} /></Campo>
          <Campo rotulo="Idade máxima"><input required type="number" min={0} max={17} value={d.maxima} onChange={mudar("maxima")} /></Campo>
        </div>
        <Campo rotulo="Vagas" dica="Em branco, sem limite."><input type="number" min={1} value={d.vagas} onChange={mudar("vagas")} /></Campo>
        <fieldset style={{ border: 0, padding: 0, margin: 0 }}>
          <legend><b>Instrutores</b></legend>
          {instrutores.map((m) => (
            <label className="marcar" key={m.id}>
              <input type="checkbox" checked={d.instrutores.includes(m.id)} onChange={(e) =>
                setD({ ...d, instrutores: e.target.checked ? [...d.instrutores, m.id] : d.instrutores.filter((i) => i !== m.id) })} />{m.nome}
            </label>
          ))}
          {!instrutores.length && <p>Cadastre os instrutores na tela Equipe.</p>}
        </fieldset>
        <Aviso erro>{erro}</Aviso>
        <div className="linha">
          <button className="botao" disabled={ocupado}>Salvar</button>
          <button type="button" className="botao claro" onClick={fechar}>Voltar</button>
          {inicial && <button type="button" className="botao perigo" disabled={ocupado} onClick={() => {
            if (confirm(`Apagar a turma ${nomeTurma(inicial)}?`)) void executar(() => chamar("DELETE", `/turmas/${inicial.id}`)).then((ok) => ok && pronto());
          }}>Apagar</button>}
        </div>
      </form>
    </Dialogo>
  );
}
