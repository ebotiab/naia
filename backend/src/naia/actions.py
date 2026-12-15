"""What NaIA did for the owner: one row per approval, launch, request, answer to a session and update of itself, in a local SQLite file.

GitHub remembers the rest; this is the only thing NaIA must remember itself. A row is written
before the act (`started`) and finished after it, so an act that was cut short is visible: it
stays `started`. A launch whose answer never came is `unknown`: NaIA cannot tell whether a
session exists, and must not send it again by itself.
"""

import json
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel

Kind = Literal["approve", "launch", "update", "ask", "reply", "tell", "pass"]
Outcome = Literal["started", "done", "failed", "unknown"]

_TABLE = """
CREATE TABLE IF NOT EXISTS actions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL,
    repo TEXT NOT NULL,
    number INTEGER NOT NULL,
    code TEXT NOT NULL,
    outcome TEXT NOT NULL,
    detail TEXT NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT
)
"""


class Action(BaseModel):
    id: int
    kind: Kind
    repo: str
    #: The pull request of an approval and of a pass; the issue of a launch, of a reply and of telling its
    #: session; 0 for an update of NaIA itself and for a request, whose issue does not exist yet
    #: when it is written down.
    number: int
    #: The commit that was approved or passed, the launch code sent to the session, the commit an update
    #: brings, a digest of a request's words (to tell the same request sent twice), or the
    #: question a reply answers and a session is told about (the question comment's number).
    code: str
    outcome: Outcome
    #: What came back, in words that are safe to keep: never a token.
    detail: dict[str, str]
    started_at: datetime
    finished_at: datetime | None


class Launched(BaseModel):
    """A launch as the visor shows it on its task."""

    at: datetime
    #: The session's page on claude.ai, when the launch answered with one.
    session_url: str | None
    outcome: Outcome
    #: Who was started: a Claude session or a Codex cloud task.
    engine: Literal["claude", "codex"] = "claude"


#: What came of telling a session that the owner answered (tell.py).
ToldOutcome = Literal["delivered", "login", "gone", "refused", "unknown", "no_cli", "no_session"]


class Told(BaseModel):
    """The latest time NaIA told a session that the owner answered its question."""

    at: datetime
    #: `delivered`: Claude took the message. `login`: the owner's permission to write to his
    #: cloud sessions ran out. `gone`: the session ended. `refused`: Claude said no for another
    #: reason. `unknown`: no answer NaIA can read. `no_cli`: Claude Code was not found on this
    #: Mac. `no_session`: NaIA does not know which session asked.
    outcome: ToldOutcome


class ActionLog:
    """The file is opened for each call and created on the first: nothing is held open."""

    def __init__(self, path: Path) -> None:
        self.path = path.expanduser()

    def _open(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path)
        connection.execute(_TABLE)
        return connection

    def start(
        self,
        kind: Kind,
        repo: str,
        number: int,
        code: str,
        at: datetime,
        detail: dict[str, str] | None = None,
    ) -> int:
        """Write down what is about to be done; the id finishes it later. `detail` is what must
        be known even if the act is cut short (which agent a launch went to)."""
        with closing(self._open()) as connection, connection:
            cursor = connection.execute(
                "INSERT INTO actions (kind, repo, number, code, outcome, detail, started_at)"
                " VALUES (?, ?, ?, ?, 'started', ?, ?)",
                (kind, repo, number, code, json.dumps(detail or {}), at.isoformat()),
            )
            if cursor.lastrowid is None:
                raise RuntimeError("SQLite gave no id for the new action.")
            return cursor.lastrowid

    def finish(
        self, action_id: int, outcome: Outcome, detail: dict[str, str], at: datetime
    ) -> None:
        with closing(self._open()) as connection, connection:
            cursor = connection.execute(
                "UPDATE actions SET outcome = ?, detail = ?, finished_at = ? WHERE id = ?",
                (outcome, json.dumps(detail), at.isoformat(), action_id),
            )
            if cursor.rowcount == 0:
                raise LookupError(f"No action {action_id} was started.")

    def latest(self, kind: Kind, repo: str, number: int) -> Action | None:
        """The newest action of that kind on that pull request or issue."""
        with closing(self._open()) as connection:
            row = connection.execute(
                "SELECT id, kind, repo, number, code, outcome, detail, started_at, finished_at"
                " FROM actions WHERE kind = ? AND repo = ? AND number = ? ORDER BY id DESC LIMIT 1",
                (kind, repo, number),
            ).fetchone()
        return None if row is None else _action(row)

    def recent(self, kind: Kind, most: int) -> list[Action]:
        """The newest actions of that kind, in every repository, newest first."""
        with closing(self._open()) as connection:
            rows = connection.execute(
                "SELECT id, kind, repo, number, code, outcome, detail, started_at, finished_at"
                " FROM actions WHERE kind = ? ORDER BY id DESC LIMIT ?",
                (kind, most),
            ).fetchall()
        return [_action(row) for row in rows]

    def unfinished_since(self, at: datetime) -> list[Action]:
        """The actions started at or after `at` that have not finished yet, newest first."""
        with closing(self._open()) as connection:
            rows = connection.execute(
                "SELECT id, kind, repo, number, code, outcome, detail, started_at, finished_at"
                " FROM actions WHERE outcome = 'started' AND started_at >= ? ORDER BY id DESC",
                (at.isoformat(),),
            ).fetchall()
        return [_action(row) for row in rows]


def _action(row: tuple[Any, ...]) -> Action:
    return Action(
        id=row[0],
        kind=row[1],
        repo=row[2],
        number=row[3],
        code=row[4],
        outcome=row[5],
        detail=json.loads(row[6]),
        started_at=row[7],
        finished_at=row[8],
    )
