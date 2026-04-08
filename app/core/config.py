
from typing import Any

from pydantic_settings import (
    BaseSettings,
    DotEnvSettingsSource,
    SettingsConfigDict,
)


class AppDotEnvSettingsSource(DotEnvSettingsSource):
    def prepare_field_value(
        self,
        field_name: str,
        field: Any,
        value: Any,
        value_is_complex: bool,
    ) -> Any:
        if field_name == "ALLOWED_ORIGINS" and isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return super().prepare_field_value(field_name, field, value, value_is_complex)


class Settings(BaseSettings):
    # App
    APP_NAME: str = "WebCrawler Pro"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # CORS
    ALLOWED_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
    ]

    # Crawler limits
    MAX_CRAWL_DEPTH: int = 3
    REQUEST_TIMEOUT: int = 30
    MAX_LINKS_LIMIT: int = 5000

    # HTTP client
    USER_AGENT: str = "WebCrawlerPro/1.0 (compatible; bot)"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings,
        env_settings,
        dotenv_settings,
        file_secret_settings,
    ):
        return (
            init_settings,
            AppDotEnvSettingsSource(settings_cls),
            env_settings,
            file_secret_settings,
        )


settings = Settings()
