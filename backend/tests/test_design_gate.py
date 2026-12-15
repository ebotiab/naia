"""The two reference workflows a project copies (docs/design-gate/): their shell, run for real.

The gate decides whether a change merges without the owner, so what it decides is tested here:
the `run:` script of each step is taken out of the workflow file and run with `bash`, against a
`gh` that answers from files. GitHub itself is not involved.
"""

import json
import os
import shutil
import subprocess
import zipfile
from pathlib import Path
from typing import Any

import pytest

KIT = Path(__file__).parents[2] / "docs" / "design-gate"
SHA = "a" * 40
#: The scripts are this repository's own (docs/design-gate/), run in a temporary folder.
BASH = shutil.which("bash") or "bash"
PNG = b"\x89PNG\r\n\x1a\n"

pytestmark = pytest.mark.skipif(
    not all(shutil.which(tool) for tool in ("bash", "jq", "unzip")),
    reason="needs bash, jq and unzip, as GitHub's runners have",
)

#: A `gh` that answers `gh api <path>` with the file of that name, through `--jq` if one is given
#: (as the real one does), and writes down every status it is asked to set.
GH = r"""#!/bin/bash
set -euo pipefail
[ "$1" = api ] || { echo "unexpected: gh $*" >&2; exit 2; }
path="$2"; shift 2
filter=""; fields=()
while [ $# -gt 0 ]; do
  case "$1" in
    --jq) filter="$2"; shift 2 ;;
    -f) fields+=("$2"); shift 2 ;;
    *) shift ;;
  esac
done
if [[ "$path" == */statuses/* ]]; then
  printf '%s\n' "$path" "${fields[@]}" >> "$GH_HOME/statuses.txt"
  echo '{}'
  exit 0
fi
file="$GH_HOME/$(tr '/' '_' <<<"$path")"
[ -f "$file" ] || { echo "HTTP 404: Not Found ($path)" >&2; exit 1; }
if [ -n "$filter" ]; then jq -r "$filter" "$file"; else cat "$file"; fi
"""


def script_of(workflow: str, step: str) -> str:
    """The `run:` block of the step with this name, as bash would get it."""
    lines = (KIT / workflow).read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip() == f"- name: {step}")
    run = next(i for i in range(start, len(lines)) if lines[i].strip() == "run: |")
    indent = len(lines[run]) - len(lines[run].lstrip()) + 2
    body: list[str] = []
    for line in lines[run + 1 :]:
        if line.strip() and len(line) - len(line.lstrip()) < indent:
            break
        body.append(line[indent:])
    return "\n".join(body) + "\n"


def screens(*statuses: str) -> list[dict[str, Any]]:
    return [
        {"name": f"s{i}", "view": "desktop", "status": status, "before": None, "after": None}
        for i, status in enumerate(statuses)
    ]


class Gate:
    """One run of the gate's script, with GitHub answering as the test set it up."""

    def __init__(self, home: Path) -> None:
        self.home = home
        home.mkdir()
        gh = home / "gh"
        gh.write_text(GH, encoding="utf-8")
        gh.chmod(0o755)
        self.env = {"PR": "7", "CONCLUSION": "success"}
        self.pull(base="main", head=SHA)
        self.files("backend/src/app.py")
        self.manifest(screens("same", "same"))

    def answer(self, path: str, content: Any) -> None:
        file = self.home / path.replace("/", "_")
        if isinstance(content, bytes):
            file.write_bytes(content)
        else:
            file.write_text(json.dumps(content), encoding="utf-8")

    def pull(self, *, base: str, head: str, state: str = "open") -> None:
        self.answer(
            "repos/o/r/pulls/7", {"state": state, "base": {"ref": base}, "head": {"sha": head}}
        )

    def files(self, *names: str, renamed_from: str | None = None) -> None:
        listed: list[dict[str, str]] = [{"filename": name} for name in names]
        if renamed_from:
            listed[0]["previous_filename"] = renamed_from
        self.answer("repos/o/r/pulls/7/files", listed)

    def manifest(self, listed: Any, *, raw: bytes | None = None) -> None:
        archive = self.home / "made.zip"
        with zipfile.ZipFile(archive, "w") as packed:
            packed.writestr(
                "manifest.json",
                raw if raw is not None else json.dumps({"version": 1, "screens": listed}),
            )
        self.artifacts(
            [{"id": 5, "name": f"naia-shots-{SHA}", "expired": False, "size_in_bytes": 900}]
        )
        self.answer("repos/o/r/actions/artifacts/5/zip", archive.read_bytes())

    def artifacts(self, listed: list[dict[str, Any]]) -> None:
        self.answer("repos/o/r/actions/runs/99/artifacts", {"artifacts": listed})

    def decide(self) -> tuple[str, str] | None:
        """The state and description the gate set on the commit, or None if it set nothing."""
        env = {
            "PATH": f"{self.home}:{os.environ['PATH']}",
            "GH_HOME": str(self.home),
            "GH_TOKEN": "none",
            "REPO": "o/r",
            "SHA": SHA,
            "RUN": "99",
            "DEFAULT": "main",
        } | self.env
        done = subprocess.run(  # noqa: S603
            [
                BASH,
                "-c",
                script_of("design-gate.yml", "Set the Design status on the head commit"),
            ],
            cwd=self.home,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert done.returncode == 0, done.stderr
        log = self.home / "statuses.txt"
        if not log.exists():
            return None
        path, *fields = log.read_text(encoding="utf-8").splitlines()
        assert path == f"repos/o/r/statuses/{SHA}"
        said = dict(field.split("=", 1) for field in fields)
        assert said["context"] == "Design"
        assert len(said["description"]) <= 140  # GitHub refuses a longer one
        return said["state"], said["description"]


@pytest.fixture
def gate(tmp_path: Path) -> Gate:
    return Gate(tmp_path / "gate")


def test_a_change_that_leaves_every_screen_alone_passes_by_itself(gate: Gate) -> None:
    decided = gate.decide()
    assert decided is not None
    assert decided[0] == "success"


def test_a_change_to_a_screen_waits_for_the_owner(gate: Gate) -> None:
    gate.manifest(screens("same", "changed", "added"))
    assert gate.decide() == ("pending", "Waiting for the owner: 2 of its screens look different")


def test_no_screen_compared_is_not_the_same_as_no_screen_changed(gate: Gate) -> None:
    gate.manifest([])
    decided = gate.decide()
    assert decided is not None
    assert decided[0] == "pending"
    assert "no screen was compared" in decided[1]


@pytest.mark.parametrize(
    "path",
    [
        ".github/workflows/ci.yml",
        ".claude/settings.json",
        "AGENTS.md",
        "frontend/e2e/shots.ts",
        "frontend/playwright.config.ts",
    ],
)
def test_a_change_to_how_agents_or_checks_work_waits_whatever_it_looks_like(
    gate: Gate, path: str
) -> None:
    gate.files("backend/src/app.py", path)
    decided = gate.decide()
    assert decided is not None
    assert decided[0] == "pending"


def test_moving_a_control_file_away_waits_too(gate: Gate) -> None:
    gate.files("frontend/playwright.config.mts", renamed_from="frontend/playwright.config.ts")
    decided = gate.decide()
    assert decided is not None
    assert decided[0] == "pending"


def test_a_pull_request_that_does_not_go_into_main_never_passes_by_itself(gate: Gate) -> None:
    # Stacked on another branch: against that branch nothing looks different, against main it may.
    gate.pull(base="feature", head=SHA)
    decided = gate.decide()
    assert decided is not None
    assert decided[0] == "pending"
    assert "main" in decided[1]


def test_pictures_of_a_commit_the_pull_request_left_behind_decide_nothing(gate: Gate) -> None:
    gate.pull(base="main", head="b" * 40)
    assert gate.decide() is None


def test_a_closed_pull_request_gets_no_status(gate: Gate) -> None:
    gate.pull(base="main", head=SHA, state="closed")
    assert gate.decide() is None


def test_a_pull_request_from_a_fork_gets_no_status(gate: Gate) -> None:
    gate.env["PR"] = ""
    assert gate.decide() is None


def test_screenshots_that_could_not_be_taken_wait_for_the_owner(gate: Gate) -> None:
    gate.env["CONCLUSION"] = "failure"
    decided = gate.decide()
    assert decided is not None
    assert decided[0] == "pending"


@pytest.mark.parametrize(
    "listed",
    [
        pytest.param([], id="none"),
        pytest.param(
            [{"id": 5, "name": f"naia-shots-{SHA}", "expired": True, "size_in_bytes": 900}],
            id="expired",
        ),
        pytest.param(
            [{"id": 5, "name": "naia-shots-" + "c" * 40, "expired": False, "size_in_bytes": 900}],
            id="of another commit",
        ),
        pytest.param(
            [{"id": 5, "name": f"naia-shots-{SHA}", "expired": False, "size_in_bytes": 10**10}],
            id="too large",
        ),
    ],
)
def test_without_a_usable_artifact_it_waits_for_the_owner(
    gate: Gate, listed: list[dict[str, Any]]
) -> None:
    gate.artifacts(listed)
    decided = gate.decide()
    assert decided is not None
    assert decided[0] == "pending"


@pytest.mark.parametrize(
    "raw",
    [
        b"{not json",
        b'{"version": 1}',
        b'{"screens": "none"}',
        b'{"screens": [{"status": "same"}], "x": "$(touch pwned)"}',
    ],
)
def test_a_list_of_screens_that_cannot_be_read_never_passes(gate: Gate, raw: bytes) -> None:
    gate.manifest(None, raw=raw)
    decided = gate.decide()
    assert decided is not None
    # The last one is well formed: one screen, the same. What else it carries is only data.
    assert decided[0] == ("success" if raw.startswith(b'{"screens": [{') else "pending")
    assert not (gate.home / "pwned").exists()


# The Screenshots workflow's own decision: which screens differ.

COMPARE = "Compare them and pack what changed"


def compare(
    folder: Path, before: dict[str, bytes], after: dict[str, bytes]
) -> subprocess.CompletedProcess[str]:
    for side, files in (("before", before), ("after", after)):
        for path, content in files.items():
            file = folder / "raw" / side / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(content)
    return subprocess.run(  # noqa: S603
        [BASH, "-c", script_of("shots.yml", COMPARE)],
        cwd=folder,
        env={
            "PATH": os.environ["PATH"],
            "BASE": "b" * 40,
            "HEAD": SHA,
            "GITHUB_STEP_SUMMARY": str(folder / "summary.md"),
        },
        capture_output=True,
        text=True,
        check=False,
    )


def test_the_job_lists_each_screen_and_packs_only_what_differs(tmp_path: Path) -> None:
    done = compare(
        tmp_path,
        before={
            "desktop/home.png": PNG + b"1",
            "desktop/about us.png": PNG + b"same",
            "mobile/old.png": PNG + b"old",
        },
        after={
            "desktop/home.png": PNG + b"2",
            "desktop/about us.png": PNG + b"same",
            "mobile/new.png": PNG + b"new",
        },
    )
    assert done.returncode == 0, done.stderr
    out = tmp_path / "out"
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["version"] == 1
    assert manifest["base"] == "b" * 40
    assert manifest["head"] == SHA
    assert manifest["screens"] == [
        {"name": "about us", "view": "desktop", "status": "same", "before": None, "after": None},
        {
            "name": "home",
            "view": "desktop",
            "status": "changed",
            "before": "before/desktop/home.png",
            "after": "after/desktop/home.png",
        },
        {
            "name": "new",
            "view": "mobile",
            "status": "added",
            "before": None,
            "after": "after/mobile/new.png",
        },
        {
            "name": "old",
            "view": "mobile",
            "status": "removed",
            "before": "before/mobile/old.png",
            "after": None,
        },
    ]
    packed = sorted(path.relative_to(out).as_posix() for path in out.rglob("*.png"))
    assert packed == [
        "after/desktop/home.png",
        "after/mobile/new.png",
        "before/desktop/home.png",
        "before/mobile/old.png",
    ]
    assert (out / "after/desktop/home.png").read_bytes() == PNG + b"2"
    assert "2 of 4" not in (tmp_path / "summary.md").read_text(encoding="utf-8")
    assert "3 of 4 screens differ" in (tmp_path / "summary.md").read_text(encoding="utf-8")


def test_the_job_works_when_main_had_no_pictures_yet(tmp_path: Path) -> None:
    done = compare(tmp_path, before={}, after={"desktop/home.png": PNG})
    assert done.returncode == 0, done.stderr
    manifest = json.loads((tmp_path / "out" / "manifest.json").read_text(encoding="utf-8"))
    assert [screen["status"] for screen in manifest["screens"]] == ["added"]


@pytest.mark.parametrize(
    "path",
    [
        pytest.param("home.png", id="no view: a Playwright project without a name"),
        pytest.param("desktop/settings/profile.png", id="a name with a slash"),
    ],
)
def test_the_job_fails_on_a_picture_it_would_not_compare(tmp_path: Path, path: str) -> None:
    done = compare(tmp_path, before={}, after={"desktop/home.png": PNG, path: PNG})
    assert done.returncode != 0
    assert path in done.stdout + done.stderr


# The guide: a change whose only difference on screen is the guide passes by itself.

GUIDE_FILES = (
    "frontend/src/text/guide.es.ts",
    "frontend/src/guide/Blocks.tsx",
    "frontend/src/text/es.ts",
    "frontend/e2e/guide.spec.ts",
    "docs/plan.md",
    "README.md",
)


def guide_screens(*statuses: str, name: str = "guide-launch") -> list[dict[str, Any]]:
    return [
        {"name": f"{name}{i}", "view": "desktop", "status": status, "before": None, "after": None}
        for i, status in enumerate(statuses)
    ]


def test_a_change_that_only_changes_the_guide_passes_by_itself(gate: Gate) -> None:
    gate.files(*GUIDE_FILES)
    gate.manifest(screens("same") + guide_screens("changed", "added", "same"))
    assert gate.decide() == ("success", "Only the guide looks different")


def test_a_guide_change_that_also_changes_another_screen_waits(gate: Gate) -> None:
    gate.files(*GUIDE_FILES)
    gate.manifest(screens("changed") + guide_screens("changed"))
    assert gate.decide() == ("pending", "Waiting for the owner: 2 of its screens look different")


def test_a_screen_that_disappears_is_never_the_guide_alone(gate: Gate) -> None:
    # Renaming another screen's picture to guide-… removes the old one: that waits.
    gate.files(*GUIDE_FILES)
    gate.manifest(screens("removed") + guide_screens("added"))
    decided = gate.decide()
    assert decided is not None
    assert decided[0] == "pending"


@pytest.mark.parametrize(
    "path",
    [
        "backend/src/naia/api/routes.py",
        "frontend/src/overview/Board.tsx",
        "frontend/e2e/screens.spec.ts",
        "frontend/package.json",
    ],
)
def test_the_guide_passes_alone_only_when_no_other_code_changed(gate: Gate, path: str) -> None:
    gate.files(*GUIDE_FILES, path)
    gate.manifest(screens("same") + guide_screens("changed"))
    assert gate.decide() == ("pending", "Waiting for the owner: 1 of its screens look different")


def test_a_guide_change_to_how_agents_work_still_waits(gate: Gate) -> None:
    gate.files(*GUIDE_FILES, "AGENTS.md")
    gate.manifest(guide_screens("changed"))
    decided = gate.decide()
    assert decided is not None
    assert decided[0] == "pending"
    assert "how agents or checks work" in decided[1]


def test_a_name_that_only_contains_guide_is_not_the_guide(gate: Gate) -> None:
    gate.files(*GUIDE_FILES)
    gate.manifest(guide_screens("changed", name="board-guide-"))
    decided = gate.decide()
    assert decided is not None
    assert decided[0] == "pending"
