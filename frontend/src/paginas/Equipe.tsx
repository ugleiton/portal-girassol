import { useState } from "react";
import { celular, chamar, useDados, type Membro, type Perfil } from "../api";
import { Aviso, Campo, Carregando, Dialogo, useAcao } from "../ui";

export function Equipe({ eu }: { eu: string }) {
  const { dados, erro, recarregar } = useDados<Membro[]>("/equipe");
  const [editar, setEditar] = useState<Membro | "novo" | null>(null);
  return (
    <main>
      <div className="linha entre"><h1>Equipe</h1><button className="botao" onClick={() => setEditar("novo")}>Incluir pessoa</button></div>
      {!dados ? <Carregando erro={erro} /> : (
        <div className="grade">
          {dados.map((m) => (
            <article className="cartao" key={m.id}>
              <h2>{m.nome}</h2><div>{celular(m.celular)}</div>
              <div className="linha">
                {m.perfis.map((p) => <span className="selo" key={p}>{p === "gestor" ? "Gestão" : "Instrutor"}</span>)}
                {!m.ativo && <span className="selo alerta">Sem acesso</span>}
                {m.ativo && m.trocar_senha && <span className="selo">Senha inicial</span>}
              </div>
              <button className="botao claro" onClick={() => setEditar(m)}>Editar</button>
            </article>
          ))}
        </div>
      )}
      {editar && <FormMembro eu={eu} inicial={editar === "novo" ? null : editar} fechar={() => setEditar(null)} pronto={() => { setEditar(null); recarregar(); }} />}
    </main>
  );
}

function FormMembro({ eu, inicial, fechar, pronto }: { eu: string; inicial: Membro | null; fechar: () => void; pronto: () => void }) {
  const [d, setD] = useState({
    nome: inicial?.nome ?? "", celular: inicial?.celular ?? "", perfis: inicial?.perfis ?? (["instrutor"] as Perfil[]), ativo: inicial?.ativo ?? true, senha: "",
  });
  const { ocupado, erro, executar } = useAcao();
  const perfis: [Perfil, string][] = [["instrutor", "Instrutor"], ["gestor", "Gestão"]];
  return (
    <Dialogo titulo={inicial ? "Editar pessoa" : "Incluir pessoa"} fechar={fechar}>
      <form style={{ display: "grid", gap: 14 }} onSubmit={(e) => {
        e.preventDefault();
        const { ativo, senha, ...resto } = d;
        void executar(() => inicial
          ? chamar("PUT", `/equipe/${inicial.id}`, { ...resto, ativo, senha: senha || null })
          : chamar("POST", "/equipe", { ...resto, senha })).then((ok) => ok && pronto());
      }}>
        <Campo rotulo="Nome"><input required value={d.nome} onChange={(e) => setD({ ...d, nome: e.target.value })} /></Campo>
        <Campo rotulo="Celular com DDD"><input required inputMode="tel" value={d.celular} onChange={(e) => setD({ ...d, celular: e.target.value })} /></Campo>
        <div className="linha">{perfis.map(([p, nome]) => (
          <label className="marcar" key={p}><input type="checkbox" checked={d.perfis.includes(p)} onChange={(e) =>
            setD({ ...d, perfis: e.target.checked ? [...d.perfis, p] : d.perfis.filter((x) => x !== p) })} />{nome}</label>
        ))}</div>
        {inicial?.id !== eu && (
          <Campo rotulo={inicial ? "Nova senha inicial" : "Senha inicial"} dica={inicial ? "Preencha só para redefinir." : "A pessoa troca no primeiro acesso."}>
            <input type="password" autoComplete="new-password" minLength={8} required={!inicial} value={d.senha} onChange={(e) => setD({ ...d, senha: e.target.value })} />
          </Campo>
        )}
        {inicial && <label className="marcar"><input type="checkbox" checked={d.ativo} onChange={(e) => setD({ ...d, ativo: e.target.checked })} />Pode acessar o portal</label>}
        <Aviso erro>{erro}</Aviso>
        <div className="linha"><button className="botao" disabled={ocupado}>Salvar</button><button type="button" className="botao claro" onClick={fechar}>Voltar</button></div>
      </form>
    </Dialogo>
  );
}
