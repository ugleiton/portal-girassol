from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=("../.env", ".env"), extra="ignore")

    mongo_url: str = "mongodb://localhost:27018/?replicaSet=rs0&directConnection=true"
    mongo_banco: str = "portal_girassol"
    # Sem valor padrão: trocar a chave invalida todos os CPFs e senhas gravados.
    chave_secreta: str = Field(min_length=32)
    url_publica: str = "http://localhost:8080"
    cookie_seguro: bool = True
