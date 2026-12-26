import re
import sys
from typing import Literal

from pydantic import SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, read from env vars and an optional .env file."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    bot_token: SecretStr
    bot_mode: Literal["polling"] = "polling"

    @field_validator("bot_token")
    @classmethod
    def check_token_shape(cls, token: SecretStr) -> SecretStr:
        """Reject empty or placeholder tokens here, so the error names BOT_TOKEN."""
        if not re.fullmatch(r"\d+:[\w-]+", token.get_secret_value()):
            # Never put the value in this message: it gets printed.
            raise ValueError("is empty or not a token from @BotFather")
        return token


def load_settings() -> Settings:
    """Load settings; on error print only field names and messages, then exit.

    pydantic's own error text can include input values (and so the token),
    so we never print the exception itself.
    """
    try:
        return Settings()  # type: ignore[call-arg]
    except ValidationError as e:
        lines = []
        for err in e.errors():
            name = ".".join(str(part) for part in err["loc"]).upper()
            lines.append(f"  {name}: {err['msg']}")
        print("Invalid configuration:\n" + "\n".join(lines), file=sys.stderr)
        raise SystemExit(1) from None
