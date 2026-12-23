from datetime import date

from pydantic import BaseModel, Field

from portal.aplicacao.familia import DadosCrianca


class CriancaEntrada(BaseModel):
    nome: str = Field(max_length=120)
    nascimento: date
    restricoes: str = Field("", max_length=1000)
    observacoes: str = Field("", max_length=2000)

    def dados(self) -> DadosCrianca:
        return DadosCrianca(**self.model_dump())
