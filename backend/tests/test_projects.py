"""The owner's list of projects: a TOML file outside the repository."""

from pathlib import Path

import pytest

from naia.projects import ClaudeRoutine, ProjectsProblem, load_projects

TWO_PROJECTS = """
[[project]]
repo = "ebotiab/naia-sandbox"

[[project]]
repo = "ebotiab/enver"
name = "Enver"
gate = "Diseño"
review = "Revisión"

[project.labels]
approved = "listo"
blocked = ["bloqueada", "aparcada"]
in_progress = ["en curso"]
queue = "cola"
"""


def write(tmp_path: Path, content: str) -> Path:
    path = tmp_path / "projects.toml"
    path.write_text(content, encoding="utf-8")
    return path


def test_loads_the_projects_with_their_labels(tmp_path: Path) -> None:
    sandbox, enver = load_projects(write(tmp_path, TWO_PROJECTS))
    assert (sandbox.repo, sandbox.name, sandbox.gate) == (
        "ebotiab/naia-sandbox",
        "naia-sandbox",
        "Design",
    )
    assert sandbox.labels.approved == "approved"
    assert sandbox.labels.blocked == ["parked"]
    assert sandbox.labels.in_progress == []
    assert sandbox.labels.queue == "queue"
    assert (enver.name, enver.gate) == ("Enver", "Diseño")
    assert (sandbox.review, enver.review) == ("Review", "Revisión")
    assert enver.labels.approved == "listo"
    assert enver.labels.blocked == ["bloqueada", "aparcada"]
    assert enver.labels.in_progress == ["en curso"]
    assert enver.labels.queue == "cola"


def test_a_missing_file_means_no_projects_yet(tmp_path: Path) -> None:
    assert load_projects(tmp_path / "nothing.toml") == []


def test_an_empty_file_means_no_projects_yet(tmp_path: Path) -> None:
    assert load_projects(write(tmp_path, "")) == []


@pytest.mark.parametrize(
    "content",
    [
        "[[project]\nrepo = ",  # not TOML
        '[[project]]\nrepo = "enver"\n',  # not owner/name
        '[[project]]\nname = "No repository"\n',  # repo missing
        '[[project]]\nrepo = "ebotiab/enver"\n\n[[project]]\nrepo = "ebotiab/enver"\n',  # twice
        'project = "ebotiab/enver"\n',  # not a list of tables
        '[[project]]\nrepo = "ebotiab/enver"\nlabels = "listo"\n',  # labels is not a table
    ],
)
def test_a_file_that_cannot_be_used_says_so_and_names_the_file(
    tmp_path: Path, content: str
) -> None:
    path = write(tmp_path, content)
    with pytest.raises(ProjectsProblem) as problem:
        load_projects(path)
    assert str(path) in str(problem.value)


def test_a_repository_without_its_owner_is_explained_in_plain_words(tmp_path: Path) -> None:
    with pytest.raises(ProjectsProblem) as problem:
        load_projects(write(tmp_path, '[[project]]\nrepo = "enver"\n'))
    assert "owner/name" in str(problem.value)
    assert "pattern" not in str(problem.value)


def test_a_misspelt_section_is_named_instead_of_read_as_no_projects(tmp_path: Path) -> None:
    with pytest.raises(ProjectsProblem, match=r"\[\[projects\]\]"):
        load_projects(write(tmp_path, '[[projects]]\nrepo = "ebotiab/enver"\n'))


# A project can have more than one routine: which starts a task depends on the task's level.

LEVELS = """
[[project]]
repo = "o/r"

[project.claude]
keychain = "naia"

[project.claude.levels]
light = "naia-daily"
standard = "naia-daily"
"""


def test_a_project_names_the_routine_of_each_level(tmp_path: Path) -> None:
    path = tmp_path / "projects.toml"
    path.write_text(LEVELS, encoding="utf-8")
    (project,) = load_projects(path)
    assert project.claude is not None
    assert project.claude.keychain_for("light") == "naia-daily"
    assert project.claude.keychain_for("standard") == "naia-daily"
    # A level with no routine of its own, and a task with no level, go to the project's main one:
    # the one that also plans his requests.
    assert project.claude.keychain_for("demanding") == "naia"
    assert project.claude.keychain_for(None) == "naia"


def test_a_project_with_one_routine_uses_it_for_everything() -> None:
    routine = ClaudeRoutine(keychain="naia")
    assert [routine.keychain_for(level) for level in ("light", "standard", "demanding", None)] == [
        "naia"
    ] * 4


@pytest.mark.parametrize(
    ("levels", "says"),
    [
        ('easy = "naia-daily"', "claude.levels"),
        ('light = "not a name!"', "the name of a Keychain entry"),
        ('light = "-w"', "the name of a Keychain entry"),
        ('light = ""', "the name of a Keychain entry"),
        ("light = 3", "claude.levels.light"),
    ],
)
def test_a_level_that_is_not_one_or_a_routine_that_is_no_name_is_refused(
    tmp_path: Path, levels: str, says: str
) -> None:
    path = tmp_path / "projects.toml"
    path.write_text(LEVELS.replace('light = "naia-daily"', levels), encoding="utf-8")
    with pytest.raises(ProjectsProblem, match="project number 1") as problem:
        load_projects(path)
    assert says in str(problem.value)
    # The sentence about a repository's name is for a repository's name.
    assert "owner/name" not in str(problem.value)


def test_a_main_routine_that_is_no_name_says_what_a_name_is(tmp_path: Path) -> None:
    path = tmp_path / "projects.toml"
    path.write_text(
        LEVELS.replace('keychain = "naia"', 'keychain = "my routine"'), encoding="utf-8"
    )
    with pytest.raises(ProjectsProblem, match="the name of a Keychain entry") as problem:
        load_projects(path)
    assert "owner/name" not in str(problem.value)


def test_a_repository_that_is_no_name_still_says_how_to_write_one(tmp_path: Path) -> None:
    path = tmp_path / "projects.toml"
    path.write_text('[[project]]\nrepo = "enver"\n', encoding="utf-8")
    with pytest.raises(ProjectsProblem, match="owner/name"):
        load_projects(path)
