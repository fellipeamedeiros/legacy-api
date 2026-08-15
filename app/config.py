"""Configuração da aplicação, carregada a partir de variáveis de ambiente.

Nenhum valor sensível (credenciais, chaves de API, strings de conexão)
deve ser hardcoded no código-fonte. Todos os valores abaixo possuem
defaults seguros para desenvolvimento local e podem ser sobrescritos via
variáveis de ambiente ou um arquivo ``.env`` (veja ``.env.example``).
"""

from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configurações da aplicação."""

    model_config = SettingsConfigDict(env_file=".env", env_prefix="LEGACY_API_", extra="ignore")

    db_conn_string: str = Field(default="sqlite:///./clientes.db")
    api_key: str = Field(default="", description="Chave de API do serviço externo de relatórios")
    admin_user: str = Field(default="admin")
    admin_password: str = Field(default="")
    url_servico_externo: str = Field(default="http://localhost:8080/legacy-report-endpoint")
    limite_desconto: float = Field(default=0.35, description="Percentual máximo de desconto permitido")
    taxa_juros_atraso: float = Field(default=0.02, description="Taxa de juros ao dia por atraso")


settings = Settings()
