import { useEffect, useState } from "react";
import { anos, celular, chamar, dia, useDados, type CriancaVista, type Periodo, type Responsavel } from "../api";
import { Aviso, Campo, Carregando, Dialogo, FichaCrianca, useAcao } from "../ui";

interface Vinculo { id: string; responsavel: string; celular: string | null; nome_informado: string; crianca: string; responsaveis_atuais: string[] }

export function Criancas() {
  const [texto, setTexto] = useState("");
  const [busca, setBusca] = useState("");
  const [conferir, setConferir] = useState(false);
  useEffect(() => {
    const espera = setTimeout(() => setBusca(texto), 300);
    return () => clearTimeout(espera);
  }, [texto]);
  const { dados, erro, recarregar } = useDados<CriancaVista[]>(`/criancas?busca=${encodeURIComponent(busca)}&conferir=${conferir}`);
  const vinculos = useDados<Vinculo[]>("/vinculos");
  const periodos = useDados<Periodo[]>("/periodos");
  const [ficha, setFicha] = useState<CriancaVista | null>(null);
  const [contato, setContato] = useState<Responsavel | null>(null);
  const [aviso, setAviso] = useState("");
  const acao = useAcao();
  const periodo = periodos.dados?.[0];

  return (
    <main>
      <h1>Crianças</h1>
      {vinculos.dados?.map((v) => (
        <section className="cartao" key={v.id}>
          <h2>Confirmar vínculo</h2>
          <div><b>{v.responsavel}</b>, {celular(v.celular)}, cadastrou <b>{v.nome_informado}</b>. {v.crianca} já está com {v.responsaveis_atuais.join(" e ") || "outro cadastro"}.</div>
          <div className="linha">
            {(["POST", "DELETE"] as const).map((metodo) => (
              <button key={metodo} className={metodo === "POST" ? "botao" : "botao claro"} disabled={acao.ocupado}
                onClick={() => acao.executar(async () => { await chamar(metodo, `/vinculos/${v.id}`); vinculos.recarregar(); recarregar(); })}>
                {metodo === "POST" ? "É da família, vincular" : "Recusar"}
              </button>
            ))}
          </div>
        </section>
      ))}
      <div className="linha">
        <input type="search" style={{ flex: "1 1 240px", width: "auto" }} aria-label="Buscar" placeholder="Nome da criança, do responsável ou celular"
          value={texto} onChange={(e) => setTexto(e.target.value)} />
        <label className="marcar"><input type="checkbox" checked={conferir} onChange={(e) => setConferir(e.target.checked)} />Só o que falta conferir</label>
      </div>
      <Aviso>{aviso}</Aviso>
      <Aviso erro>{acao.erro}</Aviso>
      {!dados ? <Carregando erro={erro} /> : (
        <>
          <p>{dados.length} {dados.length === 1 ? "criança" : "crianças"}</p>
          <div className="grade">
            {dados.map((v) => (
              <article className="cartao" key={v.crianca.id}>
                <h2>{v.crianca.nome}</h2>
                <div>{anos(v.idade)}{v.crianca.nascimento && ` · ${dia(v.crianca.nascimento)}`}</div>
                {v.crianca.restricoes && <span className="selo alerta">{v.crianca.restricoes}</span>}
                {v.turmas.map((t) => <div key={t}>{t}</div>)}
                {v.crianca.conferir.length > 0 && <Aviso erro>Conferir: {v.crianca.conferir.join("; ")}</Aviso>}
                {v.responsaveis.map((r) => (
                  <div className="linha entre" key={r.id}>
                    <span>{r.nome}<br />{celular(r.celular)} {r.conferir.length > 0 && <span className="selo alerta">Conferir</span>}</span>
                    <button className="botao claro" onClick={() => setContato(r)}>Contato</button>
                  </div>
                ))}
                <div className="linha">
                  <button className="botao claro" onClick={() => setFicha(v)}>Editar ficha</button>
                  {periodo && !v.turmas.some((t) => t.startsWith(`${periodo.nome}: `)) && (
                    <button className="botao claro" disabled={acao.ocupado} onClick={() => acao.executar(async () => {
                      setAviso("");
                      await chamar("POST", "/inscricoes", { crianca_id: v.crianca.id, periodo_id: periodo.id });
                      setAviso(`${v.crianca.nome} foi inscrita em ${periodo.nome}.`);
                    })}>Inscrever em {periodo.nome}</button>
                  )}
                </div>
              </article>
            ))}
          </div>
        </>
      )}
      {ficha && (
        <Dialogo titulo="Ficha da criança" fechar={() => setFicha(null)}>
          {ficha.crianca.conferir.length > 0 && <Aviso erro>{ficha.crianca.conferir.join("; ")}. Ao salvar, o cadastro fica conferido.</Aviso>}
          <FichaCrianca inicial={ficha.crianca} fechar={() => setFicha(null)} salvar={async (d) => {
            await chamar("PUT", `/criancas/${ficha.crianca.id}`, d);
            setFicha(null);
            recarregar();
          }} />
          <button className="botao perigo" onClick={() => {
            if (confirm(`Arquivar ${ficha.crianca.nome}? Ela sai das listas, e o histórico é mantido.`)) {
              void acao.executar(async () => { await chamar("DELETE", `/criancas/${ficha.crianca.id}`); setFicha(null); recarregar(); });
            }
          }}>Arquivar criança</button>
        </Dialogo>
      )}
      {contato && <Contato r={contato} fechar={() => setContato(null)} pronto={() => { setContato(null); recarregar(); }} />}
    </main>
  );
}

function Contato({ r, fechar, pronto }: { r: Responsavel; fechar: () => void; pronto: () => void }) {
  const [nome, setNome] = useState(r.nome);
  const [numero, setNumero] = useState(r.celular ?? "");
  const { ocupado, erro, executar } = useAcao();
  return (
    <Dialogo titulo="Contato do responsável" fechar={fechar}>
      <form style={{ display: "grid", gap: 14 }} onSubmit={(e) => {
        e.preventDefault();
        void executar(() => chamar("PUT", `/responsaveis/${r.id}`, { nome, celular: numero })).then((ok) => ok && pronto());
      }}>
        {r.conferir.length > 0 && <Aviso erro>{r.conferir.join("; ")}</Aviso>}
        <Campo rotulo="Nome"><input required value={nome} onChange={(e) => setNome(e.target.value)} /></Campo>
        <Campo rotulo="Celular de acesso" dica={r.outros_celulares.length ? `Também informado: ${r.outros_celulares.map(celular).join(", ")}` : undefined}>
          <input required inputMode="tel" value={numero} onChange={(e) => setNumero(e.target.value)} />
        </Campo>
        <p>{r.acesso === "ativo" ? `Já acessou o portal, com CPF de final ${r.cpf_final}.` : "Ainda não acessou o portal."}</p>
        <Aviso erro>{erro}</Aviso>
        <div className="linha">
          <button className="botao" disabled={ocupado}>Salvar</button>
          <button type="button" className="botao claro" onClick={fechar}>Voltar</button>
          {r.acesso === "ativo" && (
            <button type="button" className="botao perigo" disabled={ocupado} onClick={() => {
              if (confirm("Apagar o CPF registrado? O próximo acesso com esse celular registra outro.")) {
                void executar(() => chamar("DELETE", `/responsaveis/${r.id}/acesso`)).then((ok) => ok && pronto());
              }
            }}>Desfazer acesso</button>
          )}
        </div>
      </form>
    </Dialogo>
  );
}
