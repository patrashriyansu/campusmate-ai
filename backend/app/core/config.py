"""Application configuration loaded from environment variables / .env."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration. All secrets come from environment variables.

    Copy ``.env.example`` to ``.env`` and fill in the values. Never commit
    a real ``.env`` file.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- App ---
    app_name: str = "CampusMate AI"
    app_env: str = "development"
    demo_mode: bool = True
    debug: bool = True
    cors_origins: str = "http://localhost:5173,http://localhost:3000,http://localhost:5174"
    frontend_url: str = "http://localhost:5173"

    # --- Google OAuth 2.0 / OIDC ---
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:5173/auth/callback/google"

    # --- Security ---
    jwt_secret: str = "bb7224ed0e0cd5114e36a581b7f651458662cbecd14cc4a3d4242fae4b4e5864"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 10080  # 7 days

    # --- Database ---
    database_url: str = "sqlite:///./campusmate.db"

    # --- Caspian SDK ---
    caspian_api_key: str = ""
    caspian_base_url: str = "https://api.trycaspianai.com"
    caspian_webhook_url: str = ""
    caspian_email_username: str = "campusmate-ai"
    telegram_bot_token: str = ""
    discord_bot_display_name: str = "CampusMate AI"
    discord_bot_token: str = ""

    # --- Featherless AI (OpenAI-compatible) ---
    featherless_api_key: str = ""
    featherless_base_url: str = "https://api.featherless.ai/v1"
    featherless_model: str = "qwen/qwen-2.5-72b-instruct"
    featherless_embedding_model: str = ""

    # --- Notifications / scheduler ---
    notification_scheduler_enabled: bool = True
    reminder_poll_interval_seconds: int = 30

    # --- Uploads ---
    max_upload_size_bytes: int = 10 * 1024 * 1024  # 10 MB

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_demo_mode(self) -> bool:
        """True when we should run with mocked AI / offline behaviour.

        Demo mode is explicitly enabled, OR no LLM key is configured, OR no
        Caspian key is configured. Production behaviour is always preferred
        when credentials exist.
        """
        if self.app_env.lower() == "production":
            return self.demo_mode
        return self.demo_mode or not (self.featherless_api_key or self.caspian_api_key)

    @property
    def llm_enabled(self) -> bool:
        return bool(self.featherless_api_key)

    @property
    def caspian_enabled(self) -> bool:
        return bool(self.caspian_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
