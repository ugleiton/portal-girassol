import { useCallback, useEffect, useState } from "react";

export class ErroApi extends Error {
  constructor(
    mensagem: string,
    readonly codigo: number,
  ) {
    super(mensagem);
  }
}

export async function chamar<T = void>(metodo: string, caminho: string, corpo?: unknown): Promise<T> {
  let resposta: Response;
  try {
    resposta = await fetch(`/api${caminho}`, {
      method: metodo,
      headers: corpo === undefined ? {} : { "Content-Type": "application/json" },
      body: corpo === undefined ? undefined : JSON.stringify(corpo),
    });
  } catch {
    throw new ErroApi("Sem conexão. Confira a internet e tente de novo.", 0);
  }
  if (resposta.status === 204) return undefined as T;
  const conteudo = await resposta.json().catch(() => null);
  if (!resposta.ok) {
    throw new ErroApi(conteudo?.mensagem ?? "Algo deu errado. Tente de novo em instantes.", resposta.status);
  }
  return conteudo as T;
}

/** Busca os dados da tela. `caminho` nulo adia a busca. */
export function useDados<T>(caminho: string | null) {
  const [dados, setDados] = useState<T | null>(null);
  const [erro, setErro] = useState<ErroApi | null>(null);
  const [versao, setVersao] = useState(0);
  const recarregar = useCallback(() => setVersao((v) => v + 1), []);
  useEffect(() => setDados(null), [caminho]);
  useEffect(() => {
    if (caminho === null) return;
    let atual = true;
    chamar<T>("GET", caminho).then(
      (d) => {
        if (!atual) return;
        setDados(d);
        setErro(null);
      },
      (e) => atual && setErro(e),
    );
    return () => {
      atual = false;
    };
  }, [caminho, versao]);
  return { dados, erro, recarregar };
}

export type Perfil = "gestor" | "instrutor";
export interface Usuario { id: string; nome: string; tipo: "responsavel" | "equipe"; perfis: Perfil[]; trocar_senha: boolean }
export interface Periodo {
  id: string; nome: string; inicio: string; fim: string; data_corte_idade: string;
  inscricoes_de: string | null; inscricoes_ate: string | null; termo_texto: string;
  convite_link: string; convite_mensagem: string;
}
export interface Turma {
  id: string; periodo_id: string; letra: string; faixa: string; idade_minima: number; idade_maxima: number;
  vagas: number | null; instrutores_ids: string[]; publicada: boolean;
}
export type Status = "enviada" | "encaixada" | "espera" | "cancelada";
export interface Inscricao {
  id: string; crianca_id: string; crianca: string; idade: number | null; responsavel: string; celular: string | null;
  status: Status; turma_id: string | null; turma_sugerida_id: string | null; camiseta: string | null;
  fora_da_faixa: boolean; encaixe: { modo: string; motivo: string } | null; conferir: string[];
}
export interface Proposta { inscricao_id: string; turma_id: string | null; motivo: string }
export interface Filho {
  id: string; nome: string; nascimento: string | null; idade: number | null; restricoes: string; observacoes: string;
  situacao: Status | null; turma: string | null; camiseta: string | null;
}
export interface Convite { periodo_id: string; periodo: string; link: string; mensagem: string }
export interface Familia {
  nome: string; celular: string | null; periodo: Periodo | null; filhos: Filho[]; aguardando_vinculo: string[]; convites: Convite[];
}
export interface Responsavel {
  id: string; nome: string; celular: string | null; outros_celulares: string[]; acesso: string; cpf_final: string | null; conferir: string[];
}
export interface CriancaVista {
  crianca: { id: string; nome: string; nascimento: string | null; restricoes: string; observacoes: string; conferir: string[] };
  idade: number | null; responsaveis: Responsavel[]; turmas: string[];
}
export interface Membro { id: string; nome: string; celular: string; perfis: Perfil[]; ativo: boolean; trocar_senha: boolean }
export interface Tema { id: string; titulo: string; descricao: string; idade_sugerida: string; links: string[]; arquivado: boolean }
export interface TurmaVista { id: string; nome: string; periodo: string; criancas: number; instrutores: string[] }
export interface Aluno {
  id: string; nome: string; idade: number | null; responsaveis: { nome: string; celular: string | null }[];
  restricoes: string; observacoes: string;
}
export interface Encontro {
  id: string | null; data: string; inicio: string; fim: string; tipo: "aula" | "oficina"; tema_id: string;
  tema?: string; cancelado: boolean; chamada_feita?: boolean;
}
export interface Cronograma { turma_id: string; turma: string; periodo: string; publicado: boolean; encontros: Encontro[] }
export interface Momento { titulo: string; minutos: number; descricao: string }
export interface PlanoVista {
  plano: {
    id: string; tema_id: string; turma_id: string; encontro_id: string; objetivo: string; momentos: Momento[];
    materiais: string[]; observacoes: string; status: "rascunho" | "pronto";
  };
  tema: string; turma: string; periodo: string; autor: string; data: string | null; inicio: string | null; fim: string | null;
  minutos_do_encontro: number | null; pode_editar: boolean;
}

export const CAMISETAS = ["1 ano", ...Array.from({ length: 17 }, (_, i) => `${i + 2} anos`), "PP", "P", "M", "G", "GG"];

export const dia = (iso: string | null) => (iso ? iso.slice(0, 10).split("-").reverse().join("/") : "");
export const hora = (h: string) => h.slice(0, 5);
export const celular = (n: string | null) =>
  n && n.length === 11 ? `(${n.slice(0, 2)}) ${n.slice(2, 7)}-${n.slice(7)}` : (n ?? "sem celular");
export const anos = (n: number | null) => (n === null ? "idade a conferir" : n === 1 ? "1 ano" : `${n} anos`);
export const criancas = (n: number) => (n === 1 ? "1 criança" : `${n} crianças`);
export const nomeTurma = (t: Turma) => `${t.letra} - ${t.faixa}`;
export function hoje() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}
