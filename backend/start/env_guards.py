from config.config import Settings


class StartupConfigError(RuntimeError):
    """Raised when required backend configuration is invalid at startup."""


def validate_startup_settings(cfg: Settings) -> None:
    """Fail fast on invalid or unsafe runtime configuration."""
    if not cfg.supabase_url or not cfg.supabase_url.startswith(("https://", "http://")):
        raise StartupConfigError("SUPABASE_URL must be an http(s) URL.")
    if not cfg.supabase_key or len(cfg.supabase_key.strip()) < 10:
        raise StartupConfigError("SUPABASE_KEY is missing or looks truncated.")
    if not cfg.database_schema:
        raise StartupConfigError("DATABASE_SCHEMA must not be empty.")
    if not cfg.media_bucket_name:
        raise StartupConfigError("MEDIA_BUCKET_NAME must not be empty.")
    if cfg.media_max_photo_bytes <= 0 or cfg.media_max_video_bytes <= 0:
        raise StartupConfigError("Media byte limits must be positive integers.")
    if not (30 <= cfg.media_signed_url_ttl_seconds <= 3600):
        raise StartupConfigError(
            "MEDIA_SIGNED_URL_TTL_SECONDS must be between 30 and 3600."
        )
    if cfg.fee_minor_htg <= 0 or cfg.fee_adult_htg <= 0:
        raise StartupConfigError("Registration fees must be positive integers.")
    if cfg.moncash_mode not in {"sandbox", "live"}:
        raise StartupConfigError("MONCASH_MODE must be 'sandbox' or 'live'.")
    if cfg.moncash_timeout_seconds <= 0:
        raise StartupConfigError("MONCASH_TIMEOUT_SECONDS must be positive.")
    if not (30 <= cfg.webhook_replay_window_seconds <= 3600):
        raise StartupConfigError(
            "WEBHOOK_REPLAY_WINDOW_SECONDS must be between 30 and 3600."
        )
    if cfg.moncash_mode == "live":
        if not cfg.moncash_client_id or not cfg.moncash_client_secret:
            raise StartupConfigError(
                "MONCASH_CLIENT_ID and MONCASH_CLIENT_SECRET are required in live mode."
            )
        if not cfg.moncash_webhook_secret:
            raise StartupConfigError(
                "MONCASH_WEBHOOK_SECRET is required in live mode to prevent forged webhooks."
            )
    if cfg.haitipay_mode not in {"sandbox", "live"}:
        raise StartupConfigError("HAITIPAY_MODE must be 'sandbox' or 'live'.")
    if cfg.haitipay_timeout_seconds <= 0:
        raise StartupConfigError("HAITIPAY_TIMEOUT_SECONDS must be positive.")
    if cfg.haitipay_mode == "live" and cfg.haitipay_api_base_url:
        if not cfg.haitipay_api_key or not cfg.haitipay_webhook_secret:
            raise StartupConfigError(
                "HAITIPAY_API_KEY and HAITIPAY_WEBHOOK_SECRET are required in live mode."
            )
