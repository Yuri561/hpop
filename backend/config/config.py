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

    # Registration fees (HTG) — derived strictly on the server from verified age.
    fee_minor_htg: int = 250
    fee_adult_htg: int = 500

    # MonCash REST API (collection & verification only; sandbox by default).
    moncash_client_id: str | None = None
    moncash_client_secret: str | None = None
    moncash_mode: str = "sandbox"
    moncash_api_base_url: str | None = None
    moncash_gateway_base_url: str | None = None
    moncash_webhook_secret: str | None = None
    moncash_timeout_seconds: float = 15.0
    webhook_replay_window_seconds: int = 300

    # HaitiPay / LajanCash (unverified external portal; disabled until configured).
    haitipay_api_base_url: str | None = None
    haitipay_api_key: str | None = None
    haitipay_mode: str = "sandbox"
    haitipay_webhook_secret: str | None = None
    haitipay_timeout_seconds: float = 15.0

    # Manual / NatCash receipt proof storage (private bucket, staff-only viewing).
    payment_receipt_bucket_name: str = "hpop-payment-proofs-private"
    payment_receipt_max_bytes: int = 8 * 1024 * 1024
    payment_receipt_signed_url_ttl_seconds: int = 120


settings = Settings()