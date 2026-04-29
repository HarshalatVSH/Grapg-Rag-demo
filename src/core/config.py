"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # Neo4j
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_username: str = "neo4j"
    neo4j_password: str = ""
    neo4j_database: str = "billing"

    # OpenAI / LLM
    openai_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    llm_max_tokens: int = 4096

    # PMS — Open Dental
    pms_api_base_url: str = ""
    pms_api_key: str = ""
    open_dental_base_url: str = "http://localhost:8088/api/v1"
    open_dental_developer_key: str = ""
    open_dental_customer_key: str = ""

    # Clerk
    clerk_publishable_key: str = ""
    clerk_secret_key: str = ""
    clerk_jwks_url: str = ""

    # API Server
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_env: str = "development"
    secret_key: str = ""

    # Redis
    redis_url: str = "redis://localhost:6379"

    # Logging
    log_level: str = "INFO"
    log_format: str = "json"


settings = Settings()
