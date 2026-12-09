"""A change's before-and-after screenshots: found on GitHub, unpacked once, never trusted."""

import asyncio
import datetime as dt
import json
import os
import shutil
import zipfile
from pathlib import Path
from typing import Any

import pytest

from naia import shots
from naia.shots import Screen, ShotSet, ShotsProblem, ShotStore, unpack

REPO = "ebotiab/naia-sandbox"
HEAD = "a" * 40
PNG = b"\x89PNG\r\n\x1a\n" + b"picture"
NOW = dt.datetime(2026, 12, 9, 18, 0, tzinfo=dt.UTC)


def screen(name: str, status: str, view: str = "desktop") -> dict[str, Any]:
    path = f"{view}/{name}.png"
    return {
        "name": name,
        "view": view,
        "status": status,
        "before": f"before/{path}" if status in ("changed", "removed") else None,
        "after": f"after/{path}" if status in ("changed", "added") else None,
    }


def manifest(screens: list[dict[str, Any]], **fields: Any) -> bytes:
    return json.dumps(
        {"version": 1, "base": "b" * 40, "head": HEAD, "screens": screens} | fields
    ).encode()


def make_zip(folder: Path, files: dict[str, bytes], name: str = "shots.zip") -> Path:
    archive = folder / name
    with zipfile.ZipFile(archive, "w") as packed:
        for path, content in files.items():
            packed.writestr(path, content)
    return archive


def a_set(folder: Path) -> Path:
    """One screen changed, one added, one removed and two the same."""
    screens = [
        screen("home", "changed"),
        screen("settings", "added"),
        screen("old", "removed"),
        screen("home", "same", view="mobile"),
        screen("about", "same"),
    ]
    return make_zip(
        folder,
        {
            "manifest.json": manifest(screens),
            "before/desktop/home.png": PNG + b"1",
            "after/desktop/home.png": PNG + b"2",
            "after/desktop/settings.png": PNG + b"3",
            "before/desktop/old.png": PNG + b"4",
        },
    )


def test_unpack_keeps_the_pictures_of_what_changed(tmp_path: Path) -> None:
    to = tmp_path / "set"
    found = unpack(a_set(tmp_path), to)
    assert found == ShotSet(
        state="ready",
        screens=[
            Screen(id=0, name="home", view="desktop", status="changed"),
            Screen(id=1, name="settings", view="desktop", status="added"),
            Screen(id=2, name="old", view="desktop", status="removed"),
        ],
        same=2,
    )
    assert sorted(path.name for path in to.iterdir()) == [
        "0-after.png",
        "0-before.png",
        "1-after.png",
        "2-before.png",
        "set.json",
    ]
    assert (to / "0-before.png").read_bytes() == PNG + b"1"
    assert (to / "0-after.png").read_bytes() == PNG + b"2"
    assert ShotSet.model_validate_json((to / "set.json").read_text(encoding="utf-8")) == found


CHANGED = {"before/desktop/home.png": PNG, "after/desktop/home.png": PNG}


@pytest.mark.parametrize(
    "files",
    [
        pytest.param(CHANGED, id="no manifest"),
        pytest.param({"manifest.json": b"{not json"} | CHANGED, id="manifest is not JSON"),
        pytest.param({"manifest.json": b"[1, 2]"} | CHANGED, id="manifest is not an object"),
        pytest.param(
            {"manifest.json": manifest([screen("home", "changed")], version=2)} | CHANGED,
            id="another version",
        ),
        pytest.param(
            {
                "manifest.json": manifest(
                    [screen("home", "changed") | {"before": "../../evil.png"}]
                ),
                "after/desktop/home.png": PNG,
            },
            id="a path that leaves the archive",
        ),
        pytest.param(
            {"manifest.json": manifest([screen("home", "changed") | {"after": None}])} | CHANGED,
            id="a changed screen without its after",
        ),
        pytest.param(
            {
                "manifest.json": manifest([screen("home", "changed")]),
                "before/desktop/home.png": PNG,
                "after/desktop/home.png": b"<html>not a picture</html>",
            },
            id="a file that is not a PNG",
        ),
        pytest.param(
            {"manifest.json": manifest([screen("a/b", "added")]), "after/desktop/a/b.png": PNG},
            id="a name with a slash",
        ),
        pytest.param(
            {"manifest.json": manifest([screen("home", "sideways")])} | CHANGED,
            id="an unknown status",
        ),
    ],
)
def test_unpack_refuses(tmp_path: Path, files: dict[str, bytes]) -> None:
    to = tmp_path / "set"
    with pytest.raises(ShotsProblem):
        unpack(make_zip(tmp_path, files), to)
    assert not to.exists()


def test_unpack_refuses_a_file_that_is_not_a_zip(tmp_path: Path) -> None:
    archive = tmp_path / "shots.zip"
    archive.write_bytes(b"not a zip at all")
    with pytest.raises(ShotsProblem):
        unpack(archive, tmp_path / "set")


def test_unpack_refuses_a_picture_over_the_cap(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(shots, "MAX_PICTURE", 10)
    with pytest.raises(ShotsProblem, match="too large"):
        unpack(a_set(tmp_path), tmp_path / "set")
    assert not (tmp_path / "set").exists()


def test_unpack_refuses_pictures_that_add_up_over_the_cap(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(shots, "MAX_PICTURES", len(PNG) * 2)
    with pytest.raises(ShotsProblem, match="too large"):
        unpack(a_set(tmp_path), tmp_path / "set")
    assert not (tmp_path / "set").exists()


def test_unpack_refuses_too_many_screens(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(shots, "MAX_SCREENS", 2)
    with pytest.raises(ShotsProblem, match="screens"):
        unpack(a_set(tmp_path), tmp_path / "set")


class GitHub:
    """What `gh` answers in these tests, and what it was asked."""

    def __init__(self, tmp_path: Path, artifacts: list[dict[str, Any]] | None = None) -> None:
        self.archive = a_set(tmp_path)
        self.artifacts = [artifact(7)] if artifacts is None else artifacts
        self.asked: list[list[str]] = []
        self.downloaded: list[list[str]] = []

    async def run(self, args: list[str]) -> str:
        self.asked.append(args)
        return json.dumps({"total_count": len(self.artifacts), "artifacts": self.artifacts})

    async def download(self, args: list[str], to: Path) -> None:
        self.downloaded.append(args)
        await asyncio.sleep(0)  # as the real one, it gives way while it waits
        shutil.copy(self.archive, to)


def artifact(
    number: int, head: str = HEAD, *, expired: bool = False, created: str = "2026-12-09T17:00:00Z"
) -> dict[str, Any]:
    return {
        "id": number,
        "name": f"naia-shots-{head}",
        "size_in_bytes": 1234,
        "expired": expired,
        "created_at": created,
        "workflow_run": {"id": 1, "head_sha": head},
    }


def store(tmp_path: Path, github: GitHub, clock: Any = None) -> ShotStore:
    return ShotStore(
        tmp_path / "shots", run=github.run, download=github.download, clock=clock or (lambda: NOW)
    )


async def test_find_downloads_once_and_then_reads_the_disk(tmp_path: Path) -> None:
    github = GitHub(tmp_path)
    first = store(tmp_path, github)
    found = await first.find(REPO, HEAD)
    assert found.state == "ready"
    assert [s.name for s in found.screens] == ["home", "settings", "old"]
    assert github.asked == [
        ["api", f"repos/{REPO}/actions/artifacts?name=naia-shots-{HEAD}&per_page=30"]
    ]
    assert github.downloaded == [["api", f"repos/{REPO}/actions/artifacts/7/zip"]]
    assert await first.find(REPO, HEAD) == found
    assert len(github.downloaded) == 1

    after_a_restart = store(tmp_path, github)
    assert await after_a_restart.find(REPO, HEAD) == found
    assert len(github.asked) == 1
    assert len(github.downloaded) == 1
    # Nothing but the set stays on disk: the archive and the half-made folder are gone.
    assert [path.name for path in (tmp_path / "shots" / "ebotiab" / "naia-sandbox").iterdir()] == [
        HEAD
    ]


async def test_find_says_none_without_an_artifact_and_asks_again_after_a_minute(
    tmp_path: Path,
) -> None:
    github = GitHub(tmp_path, artifacts=[])
    now = NOW
    shots_store = store(tmp_path, github, clock=lambda: now)
    assert await shots_store.find(REPO, HEAD) == ShotSet(state="none")
    assert await shots_store.find(REPO, HEAD) == ShotSet(state="none")
    assert len(github.asked) == 1
    now = NOW + dt.timedelta(seconds=61)
    github.artifacts = [artifact(7)]
    assert (await shots_store.find(REPO, HEAD)).state == "ready"
    assert len(github.asked) == 2


async def test_find_ignores_an_artifact_of_another_commit_and_an_expired_one(
    tmp_path: Path,
) -> None:
    # The first carries this commit's name but was uploaded by a run on another commit.
    forged = artifact(5, head="c" * 40) | {"name": f"naia-shots-{HEAD}"}
    github = GitHub(tmp_path, artifacts=[forged, artifact(6, expired=True)])
    assert await store(tmp_path, github).find(REPO, HEAD) == ShotSet(state="none")
    assert github.downloaded == []


async def test_find_takes_the_newest_artifact(tmp_path: Path) -> None:
    github = GitHub(
        tmp_path,
        artifacts=[
            artifact(7, created="2026-12-09T16:00:00Z"),
            artifact(9, created="2026-12-09T17:30:00Z"),
            artifact(8, created="2026-12-09T17:00:00Z"),
        ],
    )
    await store(tmp_path, github).find(REPO, HEAD)
    assert github.downloaded == [["api", f"repos/{REPO}/actions/artifacts/9/zip"]]


async def test_find_refuses_an_artifact_that_is_too_big(tmp_path: Path) -> None:
    github = GitHub(tmp_path, artifacts=[artifact(7) | {"size_in_bytes": shots.MAX_ARCHIVE + 1}])
    with pytest.raises(ShotsProblem, match="too large"):
        await store(tmp_path, github).find(REPO, HEAD)
    assert github.downloaded == []


async def test_a_set_that_cannot_be_read_is_not_downloaded_again_at_once(tmp_path: Path) -> None:
    github = GitHub(tmp_path)
    github.archive = make_zip(tmp_path, {"manifest.json": b"{not json"}, name="broken.zip")
    shots_store = store(tmp_path, github)
    for _ in range(2):
        with pytest.raises(ShotsProblem):
            await shots_store.find(REPO, HEAD)
    assert len(github.downloaded) == 1


async def test_what_github_answers_must_be_a_list_of_artifacts(tmp_path: Path) -> None:
    github = GitHub(tmp_path)

    async def nonsense(args: list[str]) -> str:
        return "<html>Bad gateway</html>"

    shots_store = ShotStore(
        tmp_path / "shots", run=nonsense, download=github.download, clock=lambda: NOW
    )
    with pytest.raises(ShotsProblem):
        await shots_store.find(REPO, HEAD)


async def test_two_finds_at_once_download_once(tmp_path: Path) -> None:
    github = GitHub(tmp_path)
    shots_store = store(tmp_path, github)
    first, second = await asyncio.gather(shots_store.find(REPO, HEAD), shots_store.find(REPO, HEAD))
    assert first == second
    assert first.state == "ready"
    assert len(github.downloaded) == 1


async def test_old_sets_are_removed_after_a_download(tmp_path: Path) -> None:
    project = tmp_path / "shots" / "ebotiab" / "enver"
    old, recent = project / ("d" * 40), project / ("e" * 40)
    for folder, days in ((old, 15), (recent, 13)):
        folder.mkdir(parents=True)
        (folder / "set.json").write_text(ShotSet(state="ready").model_dump_json(), encoding="utf-8")
        then = (NOW - dt.timedelta(days=days)).timestamp()
        os.utime(folder, (then, then))
    await store(tmp_path, GitHub(tmp_path)).find(REPO, HEAD)
    assert not old.exists()
    assert recent.exists()


async def test_picture_is_the_file_of_a_screen_or_none(tmp_path: Path) -> None:
    shots_store = store(tmp_path, GitHub(tmp_path))
    assert shots_store.picture(REPO, HEAD, 0, "before") is None  # not asked for yet
    await shots_store.find(REPO, HEAD)
    before = shots_store.picture(REPO, HEAD, 0, "before")
    assert before is not None
    assert before.read_bytes() == PNG + b"1"
    assert shots_store.picture(REPO, HEAD, 1, "before") is None  # an added screen has no before
    assert shots_store.picture(REPO, HEAD, 99, "after") is None
    assert shots_store.picture(REPO, "f" * 40, 0, "after") is None


def damaged(folder: Path, how: str) -> Path:
    """A set whose first picture is stored in a way zipfile opens and then cannot read."""
    archive = folder / f"{how}.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as packed:
        packed.writestr("manifest.json", manifest([screen("home", "added")]), zipfile.ZIP_STORED)
        packed.writestr("after/desktop/home.png", PNG + bytes(range(256)) * 40)
        info = packed.getinfo("after/desktop/home.png")
    raw = bytearray(archive.read_bytes())
    local = info.header_offset
    central = raw.rindex(b"PK\x01\x02")
    if how == "corrupt":
        # Rubbish where the compressed picture is.
        start = local + 30 + len(info.filename)
        raw[start : start + 40] = b"\xff" * 40
    else:
        # Marked as encrypted, in the file's own header and in the archive's list.
        raw[local + 6] |= 1
        raw[central + 8] |= 1
    archive.write_bytes(bytes(raw))
    return archive


@pytest.mark.parametrize("how", ["corrupt", "encrypted"])
def test_unpack_refuses_a_picture_it_cannot_read_and_leaves_nothing(
    tmp_path: Path, how: str
) -> None:
    to = tmp_path / "set"
    with pytest.raises(ShotsProblem, match="cannot be opened"):
        unpack(damaged(tmp_path, how), to)
    assert not to.exists()
    assert not to.with_name("set.part").exists()


def test_unpack_writes_nothing_outside_its_folder_whatever_the_entries_are_called(
    tmp_path: Path,
) -> None:
    entry = screen("home", "changed") | {"before": "../../evil.png", "after": "/abs/evil.png"}
    archive = make_zip(
        tmp_path,
        {"manifest.json": manifest([entry]), "../../evil.png": PNG, "/abs/evil.png": PNG},
    )
    inside = tmp_path / "deep" / "er" / "set"
    unpack(archive, inside)
    assert sorted(path.name for path in inside.iterdir()) == [
        "0-after.png",
        "0-before.png",
        "set.json",
    ]
    everything = sorted(path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*.png"))
    assert everything == ["deep/er/set/0-after.png", "deep/er/set/0-before.png"]


async def test_a_refused_archive_is_not_downloaded_again_while_it_is_the_newest(
    tmp_path: Path,
) -> None:
    github = GitHub(tmp_path)
    github.archive = make_zip(tmp_path, {"manifest.json": b"{not json"}, name="broken.zip")
    now = NOW
    shots_store = store(tmp_path, github, clock=lambda: now)
    with pytest.raises(ShotsProblem):
        await shots_store.find(REPO, HEAD)
    now = NOW + dt.timedelta(minutes=5)
    with pytest.raises(ShotsProblem, match="list of screens"):
        await shots_store.find(REPO, HEAD)
    # It asked GitHub again whether there is a newer one, and did not bring the same one twice.
    assert len(github.asked) == 2
    assert len(github.downloaded) == 1

    # The project's job ran again and sent a good one.
    github.artifacts = [artifact(7), artifact(8, created="2026-12-09T17:30:00Z")]
    github.archive = a_set(tmp_path)
    now = NOW + dt.timedelta(minutes=10)
    assert (await shots_store.find(REPO, HEAD)).state == "ready"
    assert github.downloaded[-1] == ["api", f"repos/{REPO}/actions/artifacts/8/zip"]


async def test_a_download_github_did_not_finish_is_not_tried_again_at_once(tmp_path: Path) -> None:
    from naia.github import GitHubProblem

    github = GitHub(tmp_path)
    tried = 0

    async def slow(args: list[str], to: Path) -> None:
        nonlocal tried
        tried += 1
        raise GitHubProblem("GitHub did not answer in 120 seconds.")

    now = NOW
    shots_store = ShotStore(tmp_path / "shots", run=github.run, download=slow, clock=lambda: now)
    for _ in range(2):
        with pytest.raises(GitHubProblem, match="120 seconds"):
            await shots_store.find(REPO, HEAD)
    assert tried == 1
    now = NOW + dt.timedelta(seconds=61)
    with pytest.raises(GitHubProblem):
        await shots_store.find(REPO, HEAD)
    assert tried == 2
    assert list((tmp_path / "shots").rglob("*.zip")) == []


async def test_a_set_that_is_still_looked_at_is_not_removed_for_being_old(tmp_path: Path) -> None:
    github = GitHub(tmp_path)
    now = NOW
    shots_store = store(tmp_path, github, clock=lambda: now)
    await shots_store.find(REPO, HEAD)
    # Thirteen days later the owner looks at it again; two days after that, another set arrives.
    now = NOW + dt.timedelta(days=13)
    await shots_store.find(REPO, HEAD)
    now = NOW + dt.timedelta(days=15)
    other = "b" * 40
    github.artifacts = [artifact(9, head=other)]
    await shots_store.find(REPO, other)
    assert shots_store.picture(REPO, HEAD, 0, "after") is not None
