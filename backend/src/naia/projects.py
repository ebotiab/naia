"""The projects NaIA shows: the owner's own list, a TOML file outside the repository.

    [[project]]
    repo = "ebotiab/enver"

    [project.labels]          # only what differs from the defaults
    approved = "listo"

Each project names its labels because they differ between repositories in meaning, not only in
language. The file is read on every request: editing it needs no restart.
"""

import tomllib
from pathlib import Path
from typing import Annotated, Any, Self

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

Repo = Annotated[str, Field(pattern=r"^[A-Za-z0-9-]+/[A-Za-z0-9._-]+$")]


class Labels(BaseModel):
    """The labels of a repository's issues that NaIA reads. Compared ignoring case."""

    model_config = ConfigDict(extra="forbid")

    #: The owner said "go": agents may take the issue.
    approved: str = "approved"
    #: The agent stopped and waits for the owner.
    blocked: list[str] = ["parked"]
    #: Someone is working on it (besides a claim comment, which NaIA reads in every project).
    in_progress: list[str] = []
    #: The pinned issue that orders the queue: not a task.
    queue: str = "queue"
    #: What NaIA puts on an issue it made from the owner's own words (ask.py), next to `approved`.
    #: It tells the session to turn those words into a proper task before writing code.
    request: str = "request"
    #: What NaIA adds to such an issue when the owner asked to see the plan first. Its session
    #: then writes what it intends to build and waits for his approval before any code.
    plan: str = "plan-first"


class ClaudeRoutine(BaseModel):
    """Where the project's Claude routine is kept: a service name in the macOS Keychain.

    Under that service, the account `routine-fire-url` holds the routine's address and
    `routine-fire-token` its token (launch.py). The file names the entry; it never holds a secret.
    """

    model_config = ConfigDict(extra="forbid")

    keychain: Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$")]


class Project(BaseModel):
    model_config = ConfigDict(extra="forbid")

    #: The GitHub repository, as owner/name.
    repo: Repo
    #: What the visor calls it. By default, the repository's name.
    name: str = ""
    #: The commit status that holds a visible change until the owner approves it.
    gate: str = "Design"
    labels: Labels = Labels()
    #: The routine that starts a Claude cloud session on this repository; None: no launching.
    claude: ClaudeRoutine | None = None

    @model_validator(mode="after")
    def name_from_repo(self) -> Self:
        self.name = self.name.strip() or self.repo.split("/", 1)[1]
        return self


class ProjectsProblem(Exception):
    """The list of projects cannot be used. Its message is one plain sentence for the owner."""


def load_projects(path: Path) -> list[Project]:
    """The projects in the file, in its order. A missing or empty file is no projects yet."""
    try:
        raw: dict[str, Any] = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise ProjectsProblem(f"The list of projects in {path} cannot be read: {error}") from error
    unknown = sorted(set(raw) - {"project"})
    if unknown:
        raise ProjectsProblem(
            f"In {path}, [[{unknown[0]}]] is not something NaIA reads: each project starts with [[project]]."
        )
    entries = raw.get("project", [])
    if not isinstance(entries, list):
        raise ProjectsProblem(f"In {path}, each project must start with a [[project]] line.")
    projects: list[Project] = []
    for position, entry in enumerate(entries, start=1):
        try:
            project = Project.model_validate(entry)
        except ValidationError as error:
            first = error.errors()[0]
            where = ".".join(str(part) for part in first["loc"]) or "project"
            # Pydantic's own words for these two would show the owner a regular expression.
            said = {
                "string_pattern_mismatch": "it must be written as owner/name, for example ebotiab/enver",
                "missing": "it is missing",
            }.get(first["type"], first["msg"])
            raise ProjectsProblem(
                f"In {path}, project number {position} is not right at `{where}`: {said}."
            ) from error
        if any(project.repo.lower() == other.repo.lower() for other in projects):
            raise ProjectsProblem(f"In {path}, {project.repo} appears more than once.")
        projects.append(project)
    return projects
