"""The record of what NaIA did for the owner: written before the act, finished after."""

import datetime as dt
from pathlib import Path

import pytest

from naia.actions import ActionLog

T0 = dt.datetime(2026, 12, 9, 15, 0, tzinfo=dt.UTC)
T1 = T0 + dt.timedelta(seconds=4)


def test_an_action_is_written_when_it_starts_and_again_when_it_ends(tmp_path: Path) -> None:
    log = ActionLog(tmp_path / "naia.db")
    started = log.start("approve", "o/r", 14, "abc123", T0)
    first = log.latest("approve", "o/r", 14)
    assert first is not None
    assert (first.id, first.kind, first.repo, first.number, first.code) == (
        started,
        "approve",
        "o/r",
        14,
        "abc123",
    )
    assert (first.outcome, first.detail, first.started_at, first.finished_at) == (
        "started",
        {},
        T0,
        None,
    )

    log.finish(started, "done", {"merged": "now"}, T1)
    done = log.latest("approve", "o/r", 14)
    assert done is not None
    assert (done.outcome, done.detail, done.finished_at) == ("done", {"merged": "now"}, T1)


def test_what_was_written_survives_a_restart(tmp_path: Path) -> None:
    path = tmp_path / "naia.db"
    ActionLog(path).start("launch", "o/r", 7, "9f2c", T0)
    again = ActionLog(path).latest("launch", "o/r", 7)
    assert again is not None
    assert again.code == "9f2c"


def test_latest_is_the_newest_of_that_kind_for_that_number(tmp_path: Path) -> None:
    log = ActionLog(tmp_path / "naia.db")
    log.start("launch", "o/r", 7, "first", T0)
    log.start("launch", "o/r", 7, "second", T1)
    log.start("launch", "o/r", 8, "other-issue", T1)
    log.start("approve", "o/r", 7, "other-kind", T1)
    log.start("launch", "o/other", 7, "other-repo", T1)
    latest = log.latest("launch", "o/r", 7)
    assert latest is not None
    assert latest.code == "second"
    assert log.latest("launch", "o/r", 99) is None


def test_the_files_folder_is_created(tmp_path: Path) -> None:
    path = tmp_path / "not" / "there" / "naia.db"
    ActionLog(path).start("launch", "o/r", 7, "x", T0)
    assert path.exists()


def test_finishing_an_action_that_never_started_is_an_error(tmp_path: Path) -> None:
    log = ActionLog(tmp_path / "naia.db")
    with pytest.raises(LookupError):
        log.finish(999, "done", {}, T1)
