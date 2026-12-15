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
    #: The Claude Code command NaIA tells a cloud session with (tell.py). Unset: `claude` where the
    #: PATH has it, else where its installer puts it (`~/.local/bin/claude`).
    claude_cli: Path | None = None
    #: The empty folder that command runs in, so that it loads no project's settings or hooks.
    tell_folder: Path = Path("~/.naia/tell")
    #: NaIA's own copy of the Codex command (codex.py), apart from the one the owner uses. He
    #: installs it and signs it in himself (docs/launch/README.md); NaIA only runs it.
    codex_cli: Path = Path("~/.naia/codex/node_modules/.bin/codex")
    #: That copy's own home (`CODEX_HOME`): its sign-in and settings, which NaIA never reads.
    codex_home: Path = Path("~/.naia/codex/home")
    #: Where NaIA keeps one small folder per project, whose `origin` tells Codex the repository.
    codex_folders: Path = Path("~/.naia/codex/repos")
    #: Where the visor is served from. A request that changes something must come from one of
    #: these (api/guard.py). `make dev` serves it on port 5173.
    visor_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    #: The copy of NaIA that `make install` keeps running: a git checkout of `main` with the visor
    #: built in `frontend/dist`. When set, the API serves that visor at its own address
    #: (api/visor.py) and can bring a newer `main` on the owner's click (version.py). Unset in
    #: `make dev` and in tests: a working copy never updates itself.
    install_folder: Path | None = None
    #: The installed copy brings a newer `main` by itself, a few minutes after it lands
    #: (version.py, `catch_up`). Off, it waits for the owner's click. A working copy never does.
    auto_update: bool = True


@lru_cache
def get_settings() -> Settings:
    return Settings()
