from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        str_strip_whitespace=True,
        extra="forbid",
        frozen=True,
    )

    supabase_url: str
    supabase_key: str
    database_url: str | None = None
    database_schema: str = "hpop"
    media_bucket_name: str = "hpop-candidate-media-private"
    media_signed_url_ttl_seconds: int = 120
    media_max_photo_bytes: int = 8 * 1024 * 1024
    media_max_video_bytes: int = 80 * 1024 * 1024


settings = Settings()