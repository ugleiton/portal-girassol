import { useCallback, useEffect, useRef, useState } from "react";
import { Navigate, NavLink, Route, Routes } from "react-router-dom";
import { chamar, ErroApi, type Usuario } from "./api";
import { Aviso, LinkGitHub, MinhaSenha } from "./ui";
import { Criancas } from "./paginas/Criancas";
import { Cronogramas } from "./paginas/Cronogramas";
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
          ["/cronograma", "Cronograma"],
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
          <MenuPerfil
            usuario={usuario}
            sair={() => void chamar("POST", "/acesso/sair").finally(carregar)}
            trocarSenha={() => setSenha(true)}
          />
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
          <Route path="/cronograma" element={<Cronogramas gestor={gestor} />} />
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
        <LinkGitHub />
      </footer>
      {senha && <MinhaSenha fechar={() => setSenha(false)} />}
    </>
  );
}

function MenuPerfil({ usuario, sair, trocarSenha }: { usuario: Usuario; sair: () => void; trocarSenha: () => void }) {
  const [aberto, setAberto] = useState(false);
  const caixa = useRef<HTMLDivElement>(null);
  const botao = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!aberto) return;
    const clique = (e: PointerEvent) => {
      if (!caixa.current?.contains(e.target as Node)) setAberto(false);
    };
    const tecla = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      setAberto(false);
      botao.current?.focus();
    };
    document.addEventListener("pointerdown", clique);
    document.addEventListener("keydown", tecla);
    return () => {
      document.removeEventListener("pointerdown", clique);
      document.removeEventListener("keydown", tecla);
    };
  }, [aberto]);
  return (
    <div className="perfil" ref={caixa}>
      <button ref={botao} className="botao claro" aria-expanded={aberto} aria-label={`Perfil de ${usuario.nome}`} onClick={() => setAberto(!aberto)}>
        <span className="nome">{usuario.nome.split(" ")[0]}</span>
        <svg viewBox="0 0 12 8" width="12" height="8" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true"><path d="m1 1.5 5 5 5-5" /></svg>
      </button>
      {aberto && (
        <div className="opcoes">
          <b>{usuario.nome}</b>
          {usuario.tipo === "equipe" && <button onClick={() => { setAberto(false); trocarSenha(); }}>Trocar senha</button>}
          <button onClick={sair}>Sair</button>
        </div>
      )}
    </div>
  );
}
