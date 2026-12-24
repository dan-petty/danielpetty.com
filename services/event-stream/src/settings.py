"""Settings of the service, read from the environment at start."""

from typing import Annotated

from pydantic import AnyUrl, Field, HttpUrl, SecretStr, UrlConstraints, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

# On the cluster, the pod can reach only public TCP 443, so a feed URL must use https.
HttpsUrl = Annotated[AnyUrl, UrlConstraints(allowed_schemes=["https"], host_required=True)]


class Settings(BaseSettings):
    """Settings of the service. Each field name is the name of its environment variable.

    The service does not start when a required setting is missing or when a
    value is not valid. An empty variable counts as unset, because Compose
    passes `${NAME:-}` as an empty value. The validation error does not show
    the input values, so a token cannot get into the log.
    """

    model_config = SettingsConfigDict(env_ignore_empty=True, hide_input_in_errors=True)

    APP_DOMAIN: str
    ACTOR_NAME: str = "dan"
    DISPLAY_NAME: str = "Daniel Petty"
    SUMMARY: str = "Personal public internet activity stream and federated notes"
    GITHUB_USERNAME: str = "dan-petty"
    GITHUB_TOKEN: SecretStr = SecretStr("")
    # While NOTE_API_KEY is empty, the service refuses note writes with 503.
    NOTE_API_KEY: SecretStr = SecretStr("")
    BLOG_RSS_URLS: Annotated[list[HttpsUrl], NoDecode] = []
    HARVEST_INTERVAL_SECONDS: int = Field(default=300, ge=60)
    EVENT_DB_PATH: str = "/data/events.db"
    # The timeline page shows the Pixelfed link only when this has a value.
    PIXELFED_URL: HttpUrl | None = None
    # Addresses that /feed.json shows. Without a value, each comes from APP_DOMAIN.
    SITE_URL: HttpUrl | None = None
    FEED_URL: HttpUrl | None = None
    # Port of the Prometheus listener. No proxy routes this port, so it stays private.
    METRICS_PORT: int = Field(default=9090, ge=1, le=65535)

    @field_validator("BLOG_RSS_URLS", mode="before")
    @classmethod
    def split_comma_separated(cls, value: object) -> object:
        """Split the comma-separated value into URLs and drop the empty items."""
        if isinstance(value, str):
            return [part.strip() for part in value.split(",") if part.strip()]
        return value
