from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=("../.env", ".env"), extra="ignore")

    mongo_url: str = "mongodb://localhost:27018/?replicaSet=rs0&directConnection=true"
    mongo_banco: str = "portal_girassol"
