"""The owner's list of projects: a TOML file outside the repository."""

from pathlib import Path

import pytest

from naia.projects import ProjectsProblem, load_projects

TWO_PROJECTS = """
[[project]]
repo = "ebotiab/naia-sandbox"

[[project]]
repo = "ebotiab/enver"
name = "Enver"
gate = "Diseño"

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
