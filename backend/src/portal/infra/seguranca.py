"""Senhas, limite de tentativas e relógio."""

import hashlib
import hmac
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from pymongo.asynchronous.database import AsyncDatabase

ESPERA = timedelta(minutes=15)


class CifradorArgon2:
    """Mistura uma chave que não fica no banco: há poucos CPFs possíveis para testar."""

    def __init__(self, chave: str) -> None:
        self._chave = chave.encode()
        self._argon2 = PasswordHasher()

    def _misturar(self, segredo: str) -> str:
        return hmac.new(self._chave, segredo.encode(), hashlib.sha256).hexdigest()

    def gerar(self, segredo: str) -> str:
        return self._argon2.hash(self._misturar(segredo))

    def confere(self, segredo: str, cifrado: str) -> bool:
        try:
            return self._argon2.verify(cifrado, self._misturar(segredo))
        except (VerificationError, InvalidHashError):
            return False


class LimiteTentativasMongo:
    def __init__(self, banco: AsyncDatabase) -> None:
        self._colecao = banco.tentativas

    async def falhas(self, chave: str) -> int:
        # O MongoDB apaga os vencidos só de tempos em tempos.
        documento = await self._colecao.find_one(
            {"_id": chave, "expira_em": {"$gt": datetime.now(UTC)}}
        )
        return documento["total"] if documento else 0

    async def registrar(self, chave: str) -> None:
        agora = datetime.now(UTC)
        await self._colecao.delete_one({"_id": chave, "expira_em": {"$lte": agora}})
        await self._colecao.update_one(
            {"_id": chave},
            {"$inc": {"total": 1}, "$setOnInsert": {"expira_em": agora + ESPERA}},
            upsert=True,
        )

    async def limpar(self, chave: str) -> None:
        await self._colecao.delete_one({"_id": chave})


class RelogioLocal:
    def agora(self) -> datetime:
        return datetime.now(ZoneInfo("America/Sao_Paulo"))
