"""Fixtures shared by the tests."""

from collections.abc import Iterator
from pathlib import Path

import pytest

from naia.settings import PREFIX, get_settings


@pytest.fixture(autouse=True)
def nothing_of_the_owners(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """No test reads the owner's list of projects or writes to his record or his screenshots."""
    monkeypatch.setenv(f"{PREFIX}PROJECTS_FILE", str(tmp_path / "projects.toml"))
    monkeypatch.setenv(f"{PREFIX}DATA_FILE", str(tmp_path / "naia.db"))
    monkeypatch.setenv(f"{PREFIX}SHOTS_FOLDER", str(tmp_path / "shots"))
    monkeypatch.setenv(f"{PREFIX}TELL_FOLDER", str(tmp_path / "tell"))
    monkeypatch.delenv(f"{PREFIX}CLAUDE_CLI", raising=False)
    # A test is a working copy, even when run from a shell of the installed one.
    monkeypatch.delenv(f"{PREFIX}INSTALL_FOLDER", raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
