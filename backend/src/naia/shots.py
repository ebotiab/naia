"""A change's screenshots, before and after: taken by its project, shown by NaIA.

The project takes them, not NaIA: a workflow renders the base and the pull request in one job and
uploads an artifact named `naia-shots-<head commit>` (docs/design-gate/README.md has the whole
agreement). NaIA finds that artifact through `gh`, unpacks it once under the owner's folder and
serves the pictures to the visor.

The artifact is written by a pull request's own code, so nothing in it is trusted:

- NaIA reads `manifest.json` and only the files it names, and never uses a path from the archive
  on disk: every file is written under a name NaIA chooses (`<screen>-<side>.png`);
- each file must start as a PNG does and stay under a size, and so must all of them together;
- a set is kept only if all of it passed: it is built in a folder beside its place and moved there
  at the end.

This module only reads GitHub.
"""

import asyncio
import os
import re
import shutil
import zipfile
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Annotated, Literal, get_args

from pydantic import BaseModel, StringConstraints, ValidationError

from .github import Downloader, GitHubProblem, Runner, download_gh, run_gh

#: What happened to a screen the owner has to look at. A screen that looks the same is only counted.
Status = Literal["changed", "added", "removed"]
Side = Literal["before", "after"]

MEGABYTE = 1024 * 1024
#: The archive GitHub hands over, and the list inside it.
MAX_ARCHIVE = 200 * MEGABYTE
MAX_MANIFEST = MEGABYTE
MAX_SCREENS = 500
#: One picture unpacked, and all of a set's pictures together.
MAX_PICTURE = 30 * MEGABYTE
MAX_PICTURES = 400 * MEGABYTE

#: A set nobody asked for in this long is removed; GitHub keeps its artifact about as long.
KEEP_FOR = timedelta(days=14)
#: How long "no screenshots" or "cannot be used" stands before NaIA asks GitHub again.
ASK_AGAIN_AFTER = timedelta(seconds=60)

_PNG = b"\x89PNG\r\n\x1a\n"
_HEAD = re.compile(r"[0-9a-f]{40}")
#: The sides a screen has pictures of, by what happened to it.
_SIDES: dict[str, tuple[Side, ...]] = {
    "changed": ("before", "after"),
    "added": ("after",),
    "removed": ("before",),
}


class Screen(BaseModel):
    #: Its place in the set: with the side, it names a picture (`ShotStore.picture`).
    id: int
    name: str
    #: The window it was drawn in, as the project calls it: `desktop`, `mobile`…
    view: str
    status: Status


class ShotSet(BaseModel):
    """What changed on screen in one commit of a pull request.

    `none`: the project sent no screenshots of this commit. `ready` with no screens: it sent them
    and they show no difference.
    """

    state: Literal["ready", "none"]
    screens: list[Screen] = []
    #: How many other screens were compared and look the same.
    same: int = 0


class ShotsProblem(Exception):
    """A project's screenshots cannot be used. `message` is one plain sentence for the owner."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        self.message = f"The screenshots of this change cannot be used: {reason}."
        super().__init__(self.message)


_Label = Annotated[
    str, StringConstraints(min_length=1, max_length=120, pattern=r"^[^\x00-\x1f/\\]+$")
]


class _Entry(BaseModel):
    name: _Label
    view: _Label
    status: Literal["changed", "added", "removed", "same"]
    before: str | None = None
    after: str | None = None


class _Manifest(BaseModel):
    version: Literal[1]
    screens: list[_Entry]


class _Run(BaseModel):
    head_sha: str | None = None


class _Artifact(BaseModel):
    id: int
    name: str
    size_in_bytes: int
    expired: bool
    created_at: datetime
    workflow_run: _Run | None = None


class _Listing(BaseModel):
    artifacts: list[_Artifact]


def unpack(archive: Path, to: Path) -> ShotSet:
    """Check an artifact's archive and keep its pictures in `to`, or raise a ShotsProblem.

    `to` holds `set.json` and one `<screen>-<side>.png` per picture. It exists only if everything
    passed.
    """
    part = to.with_name(f"{to.name}.part")
    shutil.rmtree(part, ignore_errors=True)
    try:
        with zipfile.ZipFile(archive) as packed:
            entries = _read_manifest(packed).screens
            if len(entries) > MAX_SCREENS:
                raise ShotsProblem(f"it lists more than {MAX_SCREENS} screens")
            part.mkdir(parents=True)
            screens: list[Screen] = []
            room = MAX_PICTURES
            for entry in entries:
                if entry.status == "same":
                    continue
                screen = Screen(
                    id=len(screens), name=entry.name, view=entry.view, status=entry.status
                )
                for side in _SIDES[entry.status]:
                    path: str | None = getattr(entry, side)
                    if path is None:
                        raise ShotsProblem(f"a screen that {entry.status} has no {side} picture")
                    room -= _keep(packed, path, part / f"{screen.id}-{side}.png", room)
                screens.append(screen)
            found = ShotSet(
                state="ready",
                screens=screens,
                same=sum(entry.status == "same" for entry in entries),
            )
            (part / "set.json").write_text(found.model_dump_json(), encoding="utf-8")
    except ShotsProblem:
        shutil.rmtree(part, ignore_errors=True)
        raise
    except Exception as error:
        # A damaged or odd archive, or a disk that refused. zipfile and the decompressors behind it
        # raise a dozen kinds of error for those (BadZipFile, zlib.error, RuntimeError for an
        # encrypted entry…), and none is worth telling apart: the set is not usable.
        shutil.rmtree(part, ignore_errors=True)
        raise ShotsProblem("the archive GitHub sent cannot be opened") from error
    shutil.rmtree(to, ignore_errors=True)
    part.rename(to)
    return found


def _read_manifest(packed: zipfile.ZipFile) -> _Manifest:
    try:
        info = packed.getinfo("manifest.json")
    except KeyError as error:
        raise ShotsProblem("the archive has no list of screens (manifest.json)") from error
    if info.file_size > MAX_MANIFEST:
        raise ShotsProblem("its list of screens is too large")
    with packed.open(info) as file:
        written = file.read(MAX_MANIFEST + 1)
    try:
        return _Manifest.model_validate_json(written)
    except ValidationError as error:
        raise ShotsProblem("its list of screens is not in the form NaIA reads") from error


def _keep(packed: zipfile.ZipFile, path: str, to: Path, room: int) -> int:
    """Copy one picture out of the archive under NaIA's own name for it; return its size."""
    try:
        # Looked up by its exact name: the path is never joined to a folder on this Mac.
        info = packed.getinfo(path)
    except KeyError as error:
        raise ShotsProblem("its list names a picture that is not in the archive") from error
    if info.is_dir() or info.file_size > MAX_PICTURE:
        raise ShotsProblem("a picture is too large")
    if info.file_size > room:
        raise ShotsProblem("its pictures are too large together")
    with packed.open(info) as file:
        picture = file.read(MAX_PICTURE + 1)
    if len(picture) > MAX_PICTURE:
        raise ShotsProblem("a picture is too large")
    if not picture.startswith(_PNG):
        raise ShotsProblem("one of its files is not a PNG picture")
    to.write_bytes(picture)
    return len(picture)


def _now() -> datetime:
    return datetime.now(UTC)


class ShotStore:
    """The screenshots NaIA holds on this Mac, by repository and commit.

    `find` brings a set from GitHub the first time it is asked for; afterwards it is read from
    disk, also after a restart. A set is the same for ever: a new commit is another set.
    """

    def __init__(
        self,
        folder: Path,
        *,
        run: Runner = run_gh,
        download: Downloader = download_gh,
        clock: Callable[[], datetime] = _now,
    ) -> None:
        self._folder = folder.expanduser()
        self._run = run
        self._download = download
        self._clock = clock
        # One download per set at a time: the card and the viewer ask for the same one together.
        self._locks: dict[tuple[str, str], asyncio.Lock] = {}
        # What GitHub said a moment ago when there was nothing to keep on disk.
        self._recent: dict[
            tuple[str, str], tuple[datetime, ShotSet | ShotsProblem | GitHubProblem]
        ] = {}
        # The artifact that could not be used, and why: it is not brought again. A newer one is.
        self._refused: dict[tuple[str, str], tuple[int, str]] = {}

    @property
    def folder(self) -> Path:
        return self._folder

    async def find(self, repo: str, head: str) -> ShotSet:
        """The screenshots of a commit. Raises GitHubProblem or ShotsProblem."""
        key = (repo, head)
        async with self._locks.setdefault(key, asyncio.Lock()):
            place = self._place(repo, head)
            now = self._clock()
            kept = _kept(place, now)
            if kept is not None:
                return kept
            recent = self._recent.get(key)
            if recent is not None and now - recent[0] < ASK_AGAIN_AFTER:
                answer = recent[1]
                if isinstance(answer, ShotsProblem):
                    raise ShotsProblem(answer.reason)
                if isinstance(answer, GitHubProblem):
                    raise GitHubProblem(str(answer))
                return answer
            try:
                found = await self._fetch(repo, head, place)
            except (ShotsProblem, GitHubProblem) as problem:
                # Asking again at once would only repeat it, and a download is not small.
                self._recent[key] = (now, problem)
                raise
            if found.state == "none":
                self._recent[key] = (now, found)
            else:
                self._recent.pop(key, None)
            return found

    def picture(self, repo: str, head: str, screen: int, side: Side) -> Path | None:
        """The file of one picture of a set NaIA holds, or None."""
        if screen < 0 or side not in get_args(Side):
            return None
        try:
            file = self._place(repo, head) / f"{screen}-{side}.png"
        except ValueError:
            return None
        return file if file.is_file() else None

    def _place(self, repo: str, head: str) -> Path:
        owner, _, name = repo.partition("/")
        if not _HEAD.fullmatch(head) or {owner, name} & {"", ".", ".."} or "/" in name:
            raise ValueError("Not a repository and a commit.")
        return self._folder / owner / name / head

    async def _fetch(self, repo: str, head: str, place: Path) -> ShotSet:
        name = f"naia-shots-{head}"
        listing = await self._run(
            ["api", f"repos/{repo}/actions/artifacts?name={name}&per_page=30"]
        )
        try:
            artifacts = _Listing.model_validate_json(listing).artifacts
        except ValidationError as error:
            raise ShotsProblem("GitHub's list of them could not be read") from error
        # The name alone proves nothing: any branch can upload an artifact called so. It must
        # come from a run on this very commit.
        mine = [
            artifact
            for artifact in artifacts
            if artifact.name == name
            and not artifact.expired
            and artifact.workflow_run is not None
            and artifact.workflow_run.head_sha == head
        ]
        if not mine:
            return ShotSet(state="none")
        newest = max(mine, key=lambda artifact: artifact.created_at)
        if newest.size_in_bytes > MAX_ARCHIVE:
            raise ShotsProblem("the archive is too large")
        refused = self._refused.get((repo, head))
        if refused is not None and refused[0] == newest.id:
            raise ShotsProblem(refused[1])
        place.parent.mkdir(parents=True, exist_ok=True)
        archive = place.with_name(f"{head}.zip")
        try:
            await self._download(
                ["api", f"repos/{repo}/actions/artifacts/{newest.id}/zip"], archive
            )
            if archive.stat().st_size > MAX_ARCHIVE:
                raise ShotsProblem("the archive is too large")
            found = await asyncio.to_thread(unpack, archive, place)
        except ShotsProblem as problem:
            self._refused[(repo, head)] = (newest.id, problem.reason)
            raise
        finally:
            archive.unlink(missing_ok=True)
        self._refused.pop((repo, head), None)
        await asyncio.to_thread(self._forget_old)
        return found

    def _forget_old(self) -> None:
        """Remove what has been on disk longer than KEEP_FOR: sets, and anything left half-made."""
        oldest = (self._clock() - KEEP_FOR).timestamp()
        for entry in self._folder.glob("*/*/*"):
            try:
                if entry.stat().st_mtime >= oldest:
                    continue
                if entry.is_dir():
                    shutil.rmtree(entry, ignore_errors=True)
                else:
                    entry.unlink(missing_ok=True)
            except OSError:
                continue


def _kept(place: Path, now: datetime) -> ShotSet | None:
    """The set already unpacked there, if it can still be read. Asking for it keeps it: a set is
    removed for not having been looked at (KEEP_FOR), not for its age."""
    try:
        found = ShotSet.model_validate_json((place / "set.json").read_text(encoding="utf-8"))
        os.utime(place, (now.timestamp(), now.timestamp()))
    except FileNotFoundError, NotADirectoryError:
        return None
    except OSError, ValidationError:
        shutil.rmtree(place, ignore_errors=True)
        return None
    return found
