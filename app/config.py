from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    openai_api_key: str = ""
    openai_link_model: str = "gpt-4o-mini"
    openai_brochure_model: str = "gpt-4o-mini"
    max_relevant_pages: int = 4
    max_chars_per_page: int = 2_000
    max_prompt_chars: int = 12_000
    request_timeout_seconds: float = 12.0
    max_links_to_llm: int = 80


settings = Settings()
