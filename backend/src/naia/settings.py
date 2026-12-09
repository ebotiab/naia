"""Settings read from the environment (and from backend/.env). Everything works locally without credentials."""

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

#: Prefix of this project's environment variables.
PREFIX = "NAIA_"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix=PREFIX, env_file=".env", extra="ignore")

    #: `local`, `preview` or `production`. Logfire groups traces by it.
    environment: str = Field(
        default="local",
        validation_alias=AliasChoices(f"{PREFIX}ENVIRONMENT", "LOGFIRE_ENVIRONMENT"),
    )
    #: The owner's list of projects (projects.py). It lives outside the repository: it is his own.
    projects_file: Path = Path("~/.naia/projects.toml")
    #: NaIA's own record of what it did for the owner (actions.py): approvals and launches.
    data_file: Path = Path("~/.naia/naia.db")
    #: Where NaIA keeps the before-and-after screenshots it brought from GitHub (shots.py).
    shots_folder: Path = Path("~/.naia/shots")
    #: Where the visor is served from. A request that changes something must come from one of
    #: these (api/guard.py). `make dev` serves it on port 5173.
    visor_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
