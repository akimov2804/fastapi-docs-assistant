from pydantic_settings import BaseSettings, SettingsConfigDict

# All three speak the same protocol, only the address and the key differ
BASE_URLS = {
    "openai": "https://api.openai.com/v1",
    "ollama": "http://localhost:11434/v1",
    "litellm": "http://localhost:4000/v1",
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql://postgres:postgres@localhost:5432/docs"

    llm_provider: str = "ollama"
    llm_base_url: str = ""
    llm_api_key: str = ""
    chat_model: str = "qwen3:8b"
    embed_model: str = "bge-m3"
    embed_dim: int = 1024
    llm_timeout: float = 120

    top_k: int = 5
    max_steps: int = 4

    @property
    def base_url(self) -> str:
        return (self.llm_base_url or BASE_URLS[self.llm_provider]).rstrip("/")


settings = Settings()
