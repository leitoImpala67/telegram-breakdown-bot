from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    bot_token: str
    dispatcher_chat_id: int
    dispatcher_ids: str = ""
    supabase_url: str
    supabase_service_role_key: str
    supabase_bucket: str = "breakdown-photos"
    openai_api_key: str
    openai_model: str = "gpt-4o-mini"
    redis_url: str = "redis://127.0.0.1:6379/0"
    telegram_proxy: str = "socks5://127.0.0.1:10808"
    log_level: str = "INFO"
    max_photos: int = Field(default=5, ge=1, le=5)
    min_photos: int = Field(default=1, ge=1, le=5)

    @property
    def authorized_dispatchers(self) -> set[int]:
        return {int(x.strip()) for x in self.dispatcher_ids.split(',') if x.strip()}

    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')
