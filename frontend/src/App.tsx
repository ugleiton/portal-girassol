import { useCallback, useEffect, useState } from "react";
import { Navigate, NavLink, Route, Routes } from "react-router-dom";
import { chamar, ErroApi, type Usuario } from "./api";
import { Aviso, LinkGitHub, MinhaSenha } from "./ui";
import { Criancas } from "./paginas/Criancas";
import { Encaixe } from "./paginas/Encaixe";
import { EntrarEquipe, EntrarFamilia, TrocarSenha } from "./paginas/Entrar";
import { Equipe } from "./paginas/Equipe";
import { MinhaFamilia } from "./paginas/Familia";
import { Periodos } from "./paginas/Periodos";
import { Plano, Planos } from "./paginas/Planos";
import { Temas } from "./paginas/Temas";
import { MinhasTurmas, PaginaTurma } from "./paginas/Turmas";

export function App() {
  const [usuario, setUsuario] = useState<Usuario | null | undefined>(undefined);
  const [erro, setErro] = useState("");
  const [senha, setSenha] = useState(false);
  const carregar = useCallback(async () => {
    try {
      setUsuario(await chamar<Usuario>("GET", "/acesso/eu"));
      setErro("");
    } catch (e) {
      if (e instanceof ErroApi && e.codigo === 401) setUsuario(null);
      else setErro((e as Error).message);
    }
  }, []);
  useEffect(() => void carregar(), [carregar]);

  if (erro) return <main className="estreita"><Aviso erro>{erro}</Aviso></main>;
  if (usuario === undefined) return <main><p role="status">Carregando…</p></main>;
  if (usuario === null) {
    return (
      <Routes>
        <Route path="/equipe" element={<EntrarEquipe entrou={carregar} />} />
        <Route path="*" element={<EntrarFamilia entrou={carregar} />} />
      </Routes>
    );
  }
  if (usuario.trocar_senha) return <TrocarSenha entrou={carregar} />;

  const gestor = usuario.perfis.includes("gestor");
  const menu: [string, string][] =
    usuario.tipo === "responsavel"
      ? []
      : [
          ["/turmas", "Turmas"],
          ["/planos", "Planos de aula"],
          ...((gestor
            ? [
                ["/encaixe", "Inscrições"],
                ["/criancas", "Crianças"],
                ["/periodos", "Períodos"],
                ["/temas", "Temas"],
                ["/pessoas", "Equipe"],
              ]
            : []) as [string, string][]),
        ];
  return (
    <>
      <header className="topo">
        <div>
          <NavLink className="marca" to="/"><img src="/girassol.svg" alt="" />Portal Girassol</NavLink>
          {menu.length > 0 && <nav aria-label="Menu">{menu.map(([para, nome]) => <NavLink key={para} to={para}>{nome}</NavLink>)}</nav>}
          <button className="botao claro sair" onClick={() => chamar("POST", "/acesso/sair").finally(carregar)}>Sair</button>
        </div>
      </header>
      {usuario.tipo === "responsavel" ? (
        <Routes>
          <Route path="/" element={<MinhaFamilia />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      ) : (
        <Routes>
          <Route path="/turmas" element={<MinhasTurmas />} />
          <Route path="/turmas/:id" element={<PaginaTurma gestor={gestor} />} />
          <Route path="/planos" element={<Planos />} />
          <Route path="/planos/:id" element={<Plano />} />
          {gestor && (
            <>
              <Route path="/encaixe" element={<Encaixe />} />
              <Route path="/criancas" element={<Criancas />} />
              <Route path="/periodos" element={<Periodos />} />
              <Route path="/temas" element={<Temas />} />
              <Route path="/pessoas" element={<Equipe eu={usuario.id} />} />
            </>
          )}
          <Route path="*" element={<Navigate to="/turmas" replace />} />
        </Routes>
      )}
      <footer className="rodape">
        {usuario.tipo === "equipe" && <button className="botao claro" onClick={() => setSenha(true)}>Trocar minha senha</button>}
        <LinkGitHub />
      </footer>
      {senha && <MinhaSenha fechar={() => setSenha(false)} />}
    </>
  );
}
