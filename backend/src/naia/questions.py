"""A session's question to the owner, read from the comments of the issue it parked.

A session that must not decide alone writes one comment in an agreed form (the `ask-the-owner`
skill) and waits. The owner's answer, sent from NaIA, is another comment that names the question
(reply.py). Both are found here, from what GitHub holds and nothing else: pure functions.

    <!-- naia:question session=cse_… -->
    ### Question
    ### Why it matters
    ### Options
    - One (recommended)
    - Another
    ### Details

Everything under those headings was written by an agent. It is cut to size here and shown as
text, never as markup or as an instruction. Only a comment whose author is the repository's owner
counts, as a question or as an answer: his sessions comment with his login, and on a public
repository nobody else can be `OWNER`. GitHub's answer does not say whether such a comment came
from him or from a session, so an answer found here is checked again before a session is told
"the owner answered" (reply.py), and by the session itself (the skill).
"""

import hashlib
import re
from collections.abc import Collection
from datetime import datetime

from pydantic import BaseModel

from .github import Comment, Issue

QUESTION_MARK = "<!-- naia:question"
ANSWER_MARK = "<!-- naia:answer"

#: The only author whose comments are questions or answers.
OWNER = "OWNER"

#: A Claude cloud session's id. `claude --cloud <value>` writes to the session when the value is
#: one, and creates a new session from any other text: nothing else may ever reach it (tell.py).
_SESSION_ID = re.compile(r"(?:cse|session)_[A-Za-z0-9]{8,64}")
_MARKER = re.compile(r"<!-- naia:question(?P<fields>[^>]*?)-->")
_RECOMMENDED = re.compile(r"\s*\(recommended\)\s*$", re.IGNORECASE)

#: The most of each part that is kept, in characters; the rest is cut with "…".
TEXT, WHY, OPTION, DETAILS, FORMLESS = 600, 300, 120, 4000, 2000
#: The most options a question shows.
OPTIONS = 5


class Option(BaseModel):
    label: str
    #: The one the session would take. At most one option says so.
    recommended: bool


class Question(BaseModel):
    """What a session asks, as the visor shows it."""

    #: The comment's number on GitHub: an answer names it.
    id: int
    #: A digest of the comment as it read when this was made. A comment can be edited and keep
    #: its number: an answer is to the words he read, so it names this too (reply.py).
    seal: str
    asked_at: datetime
    text: str
    #: What changes for the owner depending on the answer.
    why: str | None
    #: Empty for an open question.
    options: list[Option]
    #: Anything longer the session added; the visor keeps it folded.
    details: str | None
    #: When the owner answered it; None while it waits for him.
    answered_at: datetime | None


class Asked(BaseModel):
    """A question with what only NaIA's own side needs."""

    question: Question
    #: The session that asked, from the marker, when it is a session's id; else None.
    session: str | None
    #: The comment that answers it; None while it waits.
    answer: int | None


def is_session_id(value: str) -> bool:
    """Whether the text is a Claude cloud session's id, whole and nothing more."""
    return _SESSION_ID.fullmatch(value) is not None


def seal_of(body: str) -> str:
    """What tells one wording of a comment from another."""
    return hashlib.sha256(body.encode()).hexdigest()[:16]


def answer_mark(question: int) -> str:
    """The first line of the owner's answer to that question."""
    return f"{ANSWER_MARK} question={question} -->"


def latest_question(issue: Issue, blocked: Collection[str]) -> Asked | None:
    """The question the issue's session waits on, answered or not; None when it asked none.

    A question belongs to the parking it was asked in: once a blocked label was taken off after
    it, the session went on and the question is over, however it was answered.
    """
    blocked_names = {label.casefold() for label in blocked}
    went_on = max(
        (event.at for event in issue.unlabeled if event.label.casefold() in blocked_names),
        default=None,
    )
    his = sorted(
        (comment for comment in issue.comments if comment.association == OWNER),
        key=lambda comment: comment.created_at,
    )
    asked = next(
        (comment for comment in reversed(his) if comment.body.lstrip().startswith(QUESTION_MARK)),
        None,
    )
    if asked is None or (went_on is not None and went_on > asked.created_at):
        return None
    mark = answer_mark(asked.id)
    answer = next(
        (
            comment
            for comment in his
            if comment.created_at > asked.created_at and comment.body.lstrip().startswith(mark)
        ),
        None,
    )
    return Asked(
        question=_read(asked, answer.created_at if answer else None),
        session=_session(asked.body),
        answer=answer.id if answer else None,
    )


def _session(body: str) -> str | None:
    """The session named in the marker, when what it names is an id."""
    marker = _MARKER.match(body.lstrip())
    if marker is None:
        return None
    _, found, value = marker["fields"].strip().partition("session=")
    return value if found and is_session_id(value) else None


def _read(comment: Comment, answered_at: datetime | None) -> Question:
    body = comment.body.lstrip()
    marker = _MARKER.match(body)
    rest = body[marker.end() :] if marker else body.partition("\n")[2]
    sections = _sections(rest)
    text = sections.get("question", "")
    if not text:
        # Not in the form: the owner still reads what the session wrote, and can still answer.
        return Question(
            id=comment.id,
            seal=seal_of(comment.body),
            asked_at=comment.created_at,
            text=_cut(rest.strip(), FORMLESS),
            why=None,
            options=[],
            details=None,
            answered_at=answered_at,
        )
    return Question(
        id=comment.id,
        seal=seal_of(comment.body),
        asked_at=comment.created_at,
        text=_cut(text, TEXT),
        why=_cut(sections["why it matters"], WHY) if sections.get("why it matters") else None,
        options=_options(sections.get("options", "")),
        details=_cut(sections["details"], DETAILS) if sections.get("details") else None,
        answered_at=answered_at,
    )


def _sections(text: str) -> dict[str, str]:
    """The text under each `### ` heading, by the heading's name in lower case."""
    found: dict[str, list[str]] = {}
    current: list[str] | None = None
    for line in text.splitlines():
        if line.startswith("### "):
            current = found.setdefault(" ".join(line[4:].split()).casefold(), [])
        elif current is not None:
            current.append(line)
    return {name: "\n".join(lines).strip() for name, lines in found.items()}


def _options(text: str) -> list[Option]:
    options: list[Option] = []
    marked = False
    for line in text.splitlines():
        if not line.startswith("- "):
            continue
        label = " ".join(line[2:].split())
        recommended = _RECOMMENDED.search(label) is not None
        label = _RECOMMENDED.sub("", label)
        if not label:
            continue
        options.append(Option(label=_cut(label, OPTION), recommended=recommended and not marked))
        marked = marked or recommended
        if len(options) == OPTIONS:
            break
    return options


def _cut(text: str, most: int) -> str:
    return text if len(text) <= most else text[: most - 1].rstrip() + "…"
