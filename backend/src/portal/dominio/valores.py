"""Normalização de textos, celulares e tamanhos de camiseta."""

import re
import unicodedata
from dataclasses import dataclass

DDD_PADRAO = "64"

_NEGATIVA = re.compile(
    r"(nao|n|nada|nenhuma?|nenhuns|sem)"
    r"( (nao|nada|nenhuma?|sem|ha|tem|temos|possui|possuem|existe|a|de|declarar|restricao"
    r"|restricoes|alimentar|alimentares|alergia|alergias))*"
)


def chave_texto(texto: str | None) -> str:
    """Texto sem acento, pontuação, caixa ou espaço repetido, para comparar."""
    sem_acento = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode()
    return " ".join(re.findall(r"[a-z0-9]+", sem_acento.lower()))


def limpar_nome(texto: str | None) -> str:
    nome = " ".join((texto or "").split())
    if nome.isupper() or nome.islower():
        ligacoes = {"da", "de", "do", "das", "dos", "e"}
        nome = " ".join(p if p in ligacoes else p.capitalize() for p in nome.lower().split())
    return nome


def resposta_negativa(texto: str | None) -> bool:
    """Verdadeiro para respostas como "Não tem" ou "Sem restrição"."""
    chave = chave_texto(texto)
    return not chave or _NEGATIVA.fullmatch(chave) is not None


@dataclass(frozen=True)
class Celulares:
    numeros: tuple[str, ...]
    aviso: str | None = None


def ler_celulares(texto: str | None) -> Celulares:
    digitos = re.sub(r"\D", "", texto or "").lstrip("0")
    if len(digitos) in (12, 13) and digitos.startswith("55"):
        digitos = digitos[2:]
    if len(digitos) == 22:
        return Celulares((digitos[:11], digitos[11:]), "dois números na mesma resposta")
    if len(digitos) == 9:
        return Celulares((DDD_PADRAO + digitos,), f"celular sem DDD, assumido {DDD_PADRAO}")
    if len(digitos) == 11 and digitos[2] == "9":
        return Celulares((digitos,))
    return Celulares((), "celular inválido")


def ler_camiseta(texto: str | None) -> str | None:
    """Devolve "8 anos" ou "M"; None quando o tamanho é ambíguo."""
    chave = chave_texto(re.sub(r"\.0$", "", (texto or "").strip()))
    if m := re.fullmatch(r"(?:tamanho |tam )?0?(\d{1,2}) ?(?:anos?)?", chave):
        numero = int(m[1])
        if 1 <= numero <= 18:
            return "1 ano" if numero == 1 else f"{numero} anos"
    if m := re.fullmatch(r"(?:tamanho |tam )?(pp|p|m|g|gg)(?: adulto)?", chave):
        return m[1].upper()
    return None


def ler_cpf(texto: str) -> str | None:
    """Devolve só os dígitos, ou None se o CPF não for válido."""
    cpf = re.sub(r"\D", "", texto or "")
    if len(cpf) != 11 or cpf == cpf[0] * 11:
        return None
    for tamanho in (9, 10):
        soma = sum(int(cpf[i]) * (tamanho + 1 - i) for i in range(tamanho))
        if soma * 10 % 11 % 10 != int(cpf[tamanho]):
            return None
    return cpf


CAMISETAS = ("1 ano", *(f"{n} anos" for n in range(2, 19)), "PP", "P", "M", "G", "GG")
