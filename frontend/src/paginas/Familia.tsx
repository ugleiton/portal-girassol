import { useState } from "react";
import { anos, CAMISETAS, celular, chamar, dia, useDados, type Convite, type Familia, type Filho, type Periodo } from "../api";
import { Aviso, Campo, Carregando, Dialogo, FichaCrianca, useAcao } from "../ui";

export function MinhaFamilia() {
  const { dados, erro, recarregar } = useDados<Familia>("/meus");
  const [editar, setEditar] = useState<Filho | "novo" | null>(null);
  const [renovar, setRenovar] = useState(false);
  const [meusDados, setMeusDados] = useState(false);
  const [conviteVisto, setConviteVisto] = useState(false);
  const [enviada, setEnviada] = useState("");
  if (!dados) return <main className="estreita"><Carregando erro={erro} /></main>;
  const { periodo, filhos } = dados;
  const conviteDaInscricao = dados.convites.find((c) => c.periodo_id === enviada);
  const pendentes = filhos.filter((f) => !f.situacao);

  return (
    <main className="estreita">
      <div>
        <h1>Meus filhos</h1>
        <p>Olá, {dados.nome.split(" ")[0]}! {periodo
          ? `As inscrições de ${periodo.nome} vão até ${dia(periodo.inscricoes_ate)}.`
          : "As inscrições não estão abertas agora."}</p>
      </div>
      {enviada && <Aviso>Inscrição enviada! Quando as turmas forem definidas, a turma aparece aqui.</Aviso>}
      {dados.convites.map((c) => (
        <section className="cartao" key={c.periodo_id}>
          <h2>Convite de {c.periodo}</h2>
          <TextoConvite c={c} />
        </section>
      ))}
      {filhos.map((f) => (
        <section className="cartao" key={f.id}>
          <div className="linha entre">
            <h2>{f.nome}</h2>
            <Situacao filho={f} aberto={!!periodo} />
          </div>
          <div>{anos(f.idade)}{f.nascimento && ` · nasceu em ${dia(f.nascimento)}`}</div>
          <div><b>Restrição alimentar ou alergia:</b> {f.restricoes || "nenhuma"}</div>
          {f.turma && <div><b>Turma:</b> {f.turma}</div>}
          <button className="botao claro" onClick={() => setEditar(f)}>Conferir e editar os dados</button>
        </section>
      ))}
      {dados.aguardando_vinculo.map((nome) => (
        <Aviso key={nome}>{nome} já tem cadastro com outro responsável. A coordenação vai confirmar o vínculo com você.</Aviso>
      ))}
      {!filhos.length && <p>Comece incluindo a criança que vai participar.</p>}
      {periodo && pendentes.length > 0 && (
        <button className="botao largo" onClick={() => setRenovar(true)}>Fazer a inscrição de {periodo.nome}</button>
      )}
      <button className="botao claro largo" onClick={() => setEditar("novo")}>Incluir outra criança</button>
      <section className="cartao">
        <h2>Meu contato</h2>
        <div>{dados.nome}<br />{celular(dados.celular)}</div>
        <button className="botao claro" onClick={() => setMeusDados(true)}>Alterar</button>
      </section>

      {editar && (
        <Dialogo titulo={editar === "novo" ? "Incluir criança" : "Dados da criança"} fechar={() => setEditar(null)}>
          <FichaCrianca
            inicial={editar === "novo" ? undefined : editar}
            fechar={() => setEditar(null)}
            salvar={async (d) => {
              if (editar === "novo") await chamar("POST", "/meus/filhos", d);
              else await chamar("PUT", `/meus/filhos/${editar.id}`, d);
              setEditar(null);
              recarregar();
            }}
          />
        </Dialogo>
      )}
      {renovar && periodo && (
        <Renovar periodo={periodo} filhos={pendentes} fechar={() => setRenovar(false)} pronto={() => {
          setRenovar(false);
          setEnviada(periodo.id);
          recarregar();
        }} />
      )}
      {conviteDaInscricao && !conviteVisto && (
        <Dialogo titulo="Inscrição enviada!" fechar={() => setConviteVisto(true)}>
          <TextoConvite c={conviteDaInscricao} abrir={() => setConviteVisto(true)} />
          <button className="botao claro" onClick={() => setConviteVisto(true)}>Agora não</button>
        </Dialogo>
      )}
      {meusDados && (
        <MeusDados familia={dados} fechar={() => setMeusDados(false)} pronto={() => { setMeusDados(false); recarregar(); }} />
      )}
    </main>
  );
}

function TextoConvite({ c, abrir }: { c: Convite; abrir?: () => void }) {
  const whatsapp = /^https:\/\/(chat\.whatsapp\.com|wa\.me)\//.test(c.link);
  return (
    <>
      <p style={{ whiteSpace: "pre-line", margin: 0 }}>{c.mensagem || "Temos um convite para a sua família."}</p>
      <a className="botao" href={c.link} target="_blank" rel="noreferrer" onClick={abrir}>
        {whatsapp ? "Entrar no grupo do WhatsApp" : "Abrir o convite"}
      </a>
    </>
  );
}

function Situacao({ filho, aberto }: { filho: Filho; aberto: boolean }) {
  if (filho.situacao === "encaixada") return <span className="selo folha">Matrícula confirmada</span>;
  if (filho.situacao === "espera") return <span className="selo">Lista de espera</span>;
  if (filho.situacao) return <span className="selo folha">Inscrição enviada</span>;
  return aberto ? <span className="selo alerta">Falta inscrever</span> : null;
}

function Renovar({ periodo, filhos, fechar, pronto }: { periodo: Periodo; filhos: Filho[]; fechar: () => void; pronto: () => void }) {
  const [escolha, setEscolha] = useState<Record<string, { vai: boolean; camiseta: string }>>(
    Object.fromEntries(filhos.map((f) => [f.id, { vai: true, camiseta: "" }])),
  );
  const [aceite, setAceite] = useState(false);
  const { ocupado, erro, executar } = useAcao();
  const vao = filhos.filter((f) => escolha[f.id].vai);
  return (
    <Dialogo titulo={`Inscrição ${periodo.nome}`} fechar={fechar}>
      <form style={{ display: "grid", gap: 14 }} onSubmit={(e) => {
        e.preventDefault();
        void executar(() => chamar("POST", "/meus/inscricoes", {
          periodo_id: periodo.id,
          aceite,
          criancas: vao.map((f) => ({ crianca_id: f.id, camiseta: escolha[f.id].camiseta || null })),
        })).then((ok) => ok && pronto());
      }}>
        {filhos.map((f) => (
          <section className="cartao" key={f.id}>
            <label className="marcar">
              <input type="checkbox" checked={escolha[f.id].vai}
                onChange={(e) => setEscolha({ ...escolha, [f.id]: { ...escolha[f.id], vai: e.target.checked } })} />
              <b>{f.nome}</b>
            </label>
            {escolha[f.id].vai && (
              <>
                <div>Nascimento: {dia(f.nascimento) || "falta informar"}<br />Restrição ou alergia: {f.restricoes || "nenhuma"}</div>
                <Campo rotulo="Tamanho da camiseta" dica={f.camiseta ? `Da última vez foi ${f.camiseta}.` : undefined}>
                  <select value={escolha[f.id].camiseta}
                    onChange={(e) => setEscolha({ ...escolha, [f.id]: { ...escolha[f.id], camiseta: e.target.value } })}>
                    <option value="">Escolher depois</option>
                    {CAMISETAS.map((t) => <option key={t}>{t}</option>)}
                  </select>
                </Campo>
              </>
            )}
          </section>
        ))}
        {periodo.termo_texto && <div className="termo" tabIndex={0}>{periodo.termo_texto}</div>}
        <label className="marcar">
          <input type="checkbox" required checked={aceite} onChange={(e) => setAceite(e.target.checked)} />
          {periodo.termo_texto ? "Li e aceito o comunicado, e os dados estão certos." : "Conferi os dados e eles estão certos."}
        </label>
        <Aviso erro>{erro}</Aviso>
        <div className="linha">
          <button className="botao" disabled={ocupado || !vao.length}>Enviar inscrição</button>
          <button type="button" className="botao claro" onClick={fechar}>Voltar</button>
        </div>
      </form>
    </Dialogo>
  );
}

function MeusDados({ familia, fechar, pronto }: { familia: Familia; fechar: () => void; pronto: () => void }) {
  const [nome, setNome] = useState(familia.nome);
  const [numero, setNumero] = useState(familia.celular ?? "");
  const { ocupado, erro, executar } = useAcao();
  return (
    <Dialogo titulo="Meu contato" fechar={fechar}>
      <form style={{ display: "grid", gap: 14 }} onSubmit={(e) => {
        e.preventDefault();
        void executar(() => chamar("PUT", "/meus/dados", { nome, celular: numero })).then((ok) => ok && pronto());
      }}>
        <Campo rotulo="Nome completo"><input required value={nome} onChange={(e) => setNome(e.target.value)} /></Campo>
        <Campo rotulo="Celular com DDD" dica="Você vai usar o novo número para entrar.">
          <input required inputMode="tel" value={numero} onChange={(e) => setNumero(e.target.value)} />
        </Campo>
        <Aviso erro>{erro}</Aviso>
        <div className="linha">
          <button className="botao" disabled={ocupado}>Salvar</button>
          <button type="button" className="botao claro" onClick={fechar}>Voltar</button>
        </div>
      </form>
    </Dialogo>
  );
}
