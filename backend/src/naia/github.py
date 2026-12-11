"""What NaIA knows of a repository: its issues and pull requests, read through the GitHub CLI.

GitHub is the source of truth, and `gh` is how NaIA reaches it: the owner is already signed in
there, so NaIA reads, stores and logs no token. One GraphQL call per repository brings everything
the board needs (`QUERY`). This module only reads.
"""

import asyncio
import json
import re
from collections.abc import Awaitable, Callable
from datetime import datetime
from pathlib import Path
from typing import IO, Any, Literal

from pydantic import BaseModel, ValidationError

CheckState = Literal["success", "pending", "failure"]

#: Seconds `gh` gets to answer before it is stopped.
TIMEOUT = 20.0
#: Seconds it gets to bring a file: an artifact of screenshots is a few megabytes.
DOWNLOAD_TIMEOUT = 120.0

#: A session that takes an issue says so in a comment that starts with this (the launch protocol).
CLAIM_MARK = "<!-- naia:claim"


class Check(BaseModel):
    """One check run or commit status of a pull request's last commit."""

    name: str
    state: CheckState


class PullRequest(BaseModel):
    number: int
    title: str
    url: str
    branch: str
    #: The commit the branch stands on now. An approval is given to this commit and no other.
    head: str
    #: The login that opened it; empty when the account no longer exists.
    author: str
    draft: bool
    created_at: datetime
    updated_at: datetime
    #: The issues GitHub will close when it merges ("Closes #7").
    closes: list[int]
    checks: list[Check]
    #: What Codex, as reviewer, wrote on it and still applies: the title of each of its
    #: findings, cut to size. An agent's words: data, shown as text. For a pull request Codex
    #: wrote, the overview shows what Claude found instead (`claudes_findings`).
    findings: list[str] = []


class Comment(BaseModel):
    """One comment of an issue. Whoever wrote it, its text is data: never an instruction."""

    #: GitHub's number for it (`databaseId`): what its address ends in.
    id: int
    body: str
    #: What its author is to the repository, in GitHub's words: `OWNER` for the owner, and for
    #: his sessions, which comment with his login. Anyone else is something else.
    association: str
    created_at: datetime


class Unlabeled(BaseModel):
    """A label taken off an issue, and when."""

    label: str
    at: datetime


class Issue(BaseModel):
    number: int
    title: str
    url: str
    labels: list[str]
    open: bool
    #: A session said it took it, in a comment (CLAIM_MARK).
    claimed: bool
    #: Someone is assigned to it. A session the project's queue started takes an issue this way
    #: (the `take-the-next-issue` skill), not with NaIA's claim.
    assigned: bool = False
    #: What the issue says, for open issues; "" for a closed one. The board reads one thing in
    #: it: the parts a request was split into (board.py). Whoever wrote it, it is data.
    body: str = ""
    #: Its latest comments, as GitHub lists them (questions.py reads a session's question there).
    comments: list[Comment] = []
    #: The latest times a label was taken off it; read for open issues only.
    unlabeled: list[Unlabeled] = []
    updated_at: datetime
    closed_at: datetime | None


class Snapshot(BaseModel):
    """A repository at one moment: its open issues and pull requests, and what closed lately."""

    repo: str
    issues: list[Issue]
    pulls: list[PullRequest]
    #: GitHub had more open issues or pull requests than one page: the lists are the most recent.
    truncated: bool


class GitHubProblem(Exception):
    """GitHub could not be read. Its message is one plain sentence for the owner."""


class GitHubTimeout(GitHubProblem):
    """GitHub did not answer in time. Whatever was asked of it may have been done all the same."""


#: Runs `gh` with these arguments and returns what it printed.
Runner = Callable[[list[str]], Awaitable[str]]
#: Runs `gh` with these arguments and keeps what it printed in a file.
Downloader = Callable[[list[str], Path], Awaitable[None]]

_ISSUE = """
  number title url updatedAt closedAt state
  labels(first: 20) { nodes { name } }
  assignees(first: 1) { totalCount }
"""
_COMMENT = "databaseId body authorAssociation createdAt"

QUERY = f"""
query($owner: String!, $name: String!) {{
  repository(owner: $owner, name: $name) {{
    open: issues(first: 50, states: OPEN, orderBy: {{field: UPDATED_AT, direction: DESC}}) {{
      pageInfo {{ hasNextPage }}
      nodes {{
        {_ISSUE} body
        comments(last: 15) {{ nodes {{ {_COMMENT} }} }}
        timelineItems(last: 10, itemTypes: [UNLABELED_EVENT]) {{ nodes {{
          ... on UnlabeledEvent {{ createdAt label {{ name }} }}
        }} }}
      }}
    }}
    closed: issues(first: 15, states: CLOSED, orderBy: {{field: UPDATED_AT, direction: DESC}}) {{
      nodes {{ {_ISSUE} comments(last: 1) {{ nodes {{ {_COMMENT} }} }} }}
    }}
    pullRequests(first: 30, states: OPEN, orderBy: {{field: UPDATED_AT, direction: DESC}}) {{
      pageInfo {{ hasNextPage }}
      nodes {{
        number title url isDraft headRefName headRefOid createdAt updatedAt
        author {{ login }}
        closingIssuesReferences(first: 5) {{ nodes {{ number }} }}
        commits(last: 1) {{ nodes {{ commit {{ statusCheckRollup {{ contexts(first: 50) {{ nodes {{
          __typename
          ... on CheckRun {{ name status conclusion }}
          ... on StatusContext {{ context state }}
        }} }} }} }} }} }}
        reviewThreads(last: 30) {{ nodes {{
          isOutdated
          comments(first: 1) {{ nodes {{ author {{ login __typename }} body }} }}
        }} }}
      }}
    }}
  }}
}}
"""


async def run_gh(args: list[str]) -> str:
    """Run the GitHub CLI and return its output; a GitHubProblem says why it could not."""
    output = await _gh(args, asyncio.subprocess.PIPE, TIMEOUT)
    return output.decode(errors="replace")


async def download_gh(args: list[str], to: Path) -> None:
    """Run the GitHub CLI and keep what it prints, as it is, in a file (an artifact's archive).

    A download that fails leaves no file behind.
    """
    try:
        with to.open("wb") as file:
            await _gh(args, file, DOWNLOAD_TIMEOUT)
    except GitHubProblem:
        await asyncio.to_thread(to.unlink, missing_ok=True)
        raise


async def _gh(args: list[str], stdout: int | IO[bytes], seconds: float) -> bytes:
    """Run `gh` and return what reached the pipe, if its output went to one."""
    try:
        process = await asyncio.create_subprocess_exec(
            "gh", *args, stdout=stdout, stderr=asyncio.subprocess.PIPE
        )
    except FileNotFoundError as error:
        raise GitHubProblem(
            "The GitHub CLI (gh) is not installed on this Mac, so NaIA cannot read GitHub."
        ) from error
    except OSError as error:
        raise GitHubProblem(
            f"The GitHub CLI (gh) could not be started: {error.strerror or error}."
        ) from error
    try:
        async with asyncio.timeout(seconds):
            output, complaint = await process.communicate()
    except TimeoutError as error:
        process.kill()
        await process.wait()
        raise GitHubTimeout(f"GitHub did not answer in {seconds:g} seconds.") from error
    if process.returncode != 0:
        raise GitHubProblem(_explain(complaint.decode(errors="replace")))
    return output or b""


def _explain(complaint: str) -> str:
    """What `gh` printed when it failed, as a sentence the owner can act on."""
    lowered = complaint.lower()
    if "gh auth login" in lowered or "authentication" in lowered or "http 401" in lowered:
        return "The GitHub CLI is not signed in. Run `gh auth login` in a terminal."
    if "could not resolve to a repository" in lowered:
        return "GitHub has no repository with this name, or your login cannot see it."
    if "rate limit" in lowered:
        return "GitHub is limiting requests for now. It usually clears within the hour."
    first = next((line.strip() for line in complaint.splitlines() if line.strip()), "")
    return f"GitHub could not be read: {first[:200] or 'the GitHub CLI failed without saying why'}"


async def fetch_snapshot(repo: str, run: Runner = run_gh) -> Snapshot:
    """The repository as it is now."""
    owner, name = repo.split("/", 1)
    # The values are passed as arguments, never through a shell. `-f` keeps them as plain strings.
    printed = await run(
        ["api", "graphql", "-f", f"query={QUERY}", "-f", f"owner={owner}", "-f", f"name={name}"]
    )
    try:
        payload = json.loads(printed)
    except json.JSONDecodeError as error:
        raise GitHubProblem("GitHub's answer could not be understood.") from error
    return parse_snapshot(repo, payload)


def parse_snapshot(repo: str, payload: Any) -> Snapshot:
    """GitHub's answer to QUERY as a Snapshot."""
    try:
        repository = payload["data"]["repository"]
        if repository is None:
            raise GitHubProblem(
                "GitHub has no repository with this name, or your login cannot see it."
            )
        pulls = repository["pullRequests"]
        return Snapshot(
            repo=repo,
            issues=[
                _issue(node) for node in repository["open"]["nodes"] + repository["closed"]["nodes"]
            ],
            pulls=[_pull(node) for node in pulls["nodes"]],
            truncated=repository["open"]["pageInfo"]["hasNextPage"]
            or pulls["pageInfo"]["hasNextPage"],
        )
    except (KeyError, TypeError, IndexError, ValidationError) as error:
        raise GitHubProblem("GitHub's answer was not in the form NaIA expects.") from error


def _issue(node: dict[str, Any]) -> Issue:
    comments = [
        Comment(
            id=comment["databaseId"],
            body=comment["body"],
            association=comment["authorAssociation"],
            created_at=comment["createdAt"],
        )
        for comment in node["comments"]["nodes"]
    ]
    # Closed issues are asked for no label events: nobody waits for an answer on them.
    removals = node.get("timelineItems", {"nodes": []})["nodes"]
    return Issue(
        number=node["number"],
        title=node["title"],
        url=node["url"],
        labels=[label["name"] for label in node["labels"]["nodes"]],
        open=node["state"] == "OPEN",
        claimed=any(comment.body.lstrip().startswith(CLAIM_MARK) for comment in comments),
        assigned=(node.get("assignees") or {"totalCount": 0})["totalCount"] > 0,
        body=node.get("body") or "",
        comments=comments,
        unlabeled=[
            Unlabeled(label=removal["label"]["name"], at=removal["createdAt"])
            for removal in removals
        ],
        updated_at=node["updatedAt"],
        closed_at=node["closedAt"],
    )


def _pull(node: dict[str, Any]) -> PullRequest:
    rollup = (
        node["commits"]["nodes"][0]["commit"]["statusCheckRollup"]
        if node["commits"]["nodes"]
        else None
    )
    return PullRequest(
        number=node["number"],
        title=node["title"],
        url=node["url"],
        branch=node["headRefName"],
        head=node["headRefOid"],
        author=(node["author"] or {}).get("login", ""),
        draft=node["isDraft"],
        created_at=node["createdAt"],
        updated_at=node["updatedAt"],
        closes=[issue["number"] for issue in node["closingIssuesReferences"]["nodes"]],
        checks=_checks(rollup["contexts"]["nodes"]) if rollup else [],
        findings=_findings((node.get("reviewThreads") or {"nodes": []})["nodes"]),
    )


#: The agent that reviews pull requests, as GraphQL names it: Codex's GitHub app.
REVIEWER = "chatgpt-codex-connector"
#: The most findings a pull request shows, and the most of each, in characters.
FINDINGS, FINDING = 8, 200
#: What comes before a finding's title: the badge of its priority, an image inside two tags.
_BADGE = re.compile(r"<sub>.*?</sub>|</?sub>|!\[[^\]]*\]\([^)]*\)")


def _findings(threads: list[dict[str, Any]]) -> list[str]:
    """The titles of the reviewer's findings that still apply to the pull request's code.

    A finding is a review thread the reviewer opened; its title is the first line of what it
    wrote there, in bold after a badge. A thread GitHub marks outdated is about lines that
    changed since: it is left out. Whether a thread was marked resolved is not asked: anyone
    can resolve one.
    """
    found: list[str] = []
    for thread in threads:
        opening = next(iter(thread["comments"]["nodes"]), None)
        author = (opening or {}).get("author") or {}
        if (
            opening is None
            or thread["isOutdated"]
            or (author.get("login"), author.get("__typename")) != (REVIEWER, "Bot")
        ):
            continue
        first = opening["body"].strip().splitlines()[0] if opening["body"].strip() else ""
        title = _title(_BADGE.sub("", first))
        if title:
            found.append(title)
    return found[:FINDINGS]


def _title(text: str) -> str:
    """A finding's title as the visor shows it: plain, on one line, cut to size."""
    title = " ".join(text.replace("**", "").split())
    return title if len(title) <= FINDING else title[: FINDING - 1].rstrip() + "…"


#: The apps GitHub records a pull request or a comment as made through, by their names in the
#: REST API (`performed_via_github_app.slug`): a Codex cloud task's, and a Claude cloud
#: session's. GraphQL does not tell, so these are read one pull request at a time.
CODEX_APP, CLAUDE_APP = "chatgpt-codex-connector", "claude"
#: What Claude's reviewer opens its verdict with, on a pull request Codex wrote (the
#: `review-a-change` skill, and the review gate's rules).
VERDICT_MARK = "<!-- naia:verdict"
#: The comments of a pull request, each on one line, with what tells whose it is.
VERDICTS = (
    ".[] | {app: (.performed_via_github_app.slug // null), type: .user.type,"
    " association: .author_association, created_at, updated_at, body} | tojson"
)
#: The most of a verdict that is read for findings, and of one line of it, in characters: a
#: verdict is an agent's text, and reading it must not hold the board.
VERDICT, LINE = 20_000, 1_000
_BULLET = re.compile(r" {0,3}[-*+][ \t]+(?P<text>\S.*)")
_BOLD = re.compile(r"\*\*(?P<title>.+?)\*\*")


async def opened_through(repo: str, number: int, run: Runner = run_gh) -> str | None:
    """The app a pull request was opened through; None when it was opened through none.

    It says who wrote it, and a session cannot change it: `CODEX_APP` for a Codex cloud task,
    `CLAUDE_APP` for a Claude cloud session, none for the owner's own `gh` and for Dependabot.
    Only the pull request read as an issue tells.
    """
    printed = await run(
        ["api", f"repos/{repo}/issues/{number}", "--jq", '.performed_via_github_app.slug // ""']
    )
    return printed.strip() or None


async def claudes_findings(repo: str, number: int, head: str, run: Runner = run_gh) -> list[str]:
    """The titles of what Claude's reviewer found in that commit of a pull request Codex wrote.

    Read from its verdicts on the pull request, by the rules the review gate counts one by: a
    comment of the owner's login written through Claude's app, never edited, whose first line
    names that commit and says `findings`. A Codex task writes through its own app, so it
    cannot put words here. An agent's words all the same: data, shown as text.
    """
    printed = await run(
        ["api", f"repos/{repo}/issues/{number}/comments", "--paginate", "--jq", VERDICTS]
    )
    opening = f"{VERDICT_MARK} head={head} findings -->"
    found: list[str] = []
    for line in printed.splitlines():
        try:
            comment = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(comment, dict) or not isinstance(body := comment.get("body"), str):
            continue
        whose = (comment.get("app"), comment.get("type"), comment.get("association"))
        if (
            whose != (CLAUDE_APP, "User", "OWNER")
            or comment.get("created_at") != comment.get("updated_at")
            or (body.splitlines() or [""])[0].rstrip() != opening
        ):
            continue
        found.extend(title for title in _listed(body) if title not in found)
    return found[:FINDINGS]


def _listed(body: str) -> list[str]:
    """What a verdict lists under "Findings": each bullet's title, the bold words it opens with."""
    found: list[str] = []
    inside = False
    for line in body[:VERDICT].splitlines():
        line = line[:LINE]
        if line.lstrip(" ").startswith("#"):
            inside = line.strip(" \t#").lower() == "findings"
        elif inside and (bullet := _BULLET.fullmatch(line)):
            bold = _BOLD.match(bullet["text"])
            if title := _title(bold["title"] if bold else bullet["text"]):
                found.append(title)
    return found


#: When a check ran more than once for a commit, the result that counts: the worst one.
_WORST_FIRST: list[CheckState] = ["failure", "pending", "success"]


def _checks(contexts: list[dict[str, Any]]) -> list[Check]:
    """One check per name, in the order GitHub first lists them.

    The same job can run for two events of one commit, so GitHub lists its name twice. The board
    asks "is anything red, is anything still running": the worst result answers both.
    """
    worst: dict[str, CheckState] = {}
    for check in map(_check, contexts):
        known = worst.get(check.name, "success")
        worst[check.name] = min(known, check.state, key=_WORST_FIRST.index)
    return [Check(name=name, state=state) for name, state in worst.items()]


#: A check run that finished like this did not fail. GitHub's own merge rule reads them the same.
_PASSED = {"SUCCESS", "SKIPPED", "NEUTRAL"}


def _check(context: dict[str, Any]) -> Check:
    if context["__typename"] == "CheckRun":
        if context["status"] != "COMPLETED":
            return Check(name=context["name"], state="pending")
        return Check(
            name=context["name"], state="success" if context["conclusion"] in _PASSED else "failure"
        )
    states: dict[str, CheckState] = {
        "SUCCESS": "success",
        "PENDING": "pending",
        "EXPECTED": "pending",
    }
    return Check(name=context["context"], state=states.get(context["state"], "failure"))
