"""A session's question, read from an issue's comments. No GitHub, no clock: plain data in."""

import datetime as dt

import pytest

from naia import questions
from naia.github import Comment, Issue, Unlabeled
from naia.questions import (
    Asked,
    answer_mark,
    answers,
    is_session_id,
    latest_question,
    seal_of,
)

T0 = dt.datetime(2026, 12, 10, 9, 0, tzinfo=dt.UTC)
SESSION = "cse_015MWtKFqZhGTp9C5jVV6J3M"
BLOCKED = ["parked"]

FULL = f"""<!-- naia:question session={SESSION} -->
### Question
The week can start on Monday or on today. Which do you prefer?

### Why it matters
It changes which days you see when you open the app.

### Options
- It starts on Monday (recommended)
- It starts on today

### Details
I read `Week.tsx`. Both are a one-line change.
"""


def comment(number: int, body: str, *, by: str = "OWNER", minutes: int | None = None) -> Comment:
    """Comment `number`, written `minutes` after T0 (by default, as many minutes as its number)."""
    after = number if minutes is None else minutes
    return Comment(
        id=number, body=body, association=by, created_at=T0 + dt.timedelta(minutes=after)
    )


def issue(*comments: Comment, unlabeled: list[Unlabeled] | None = None) -> Issue:
    return Issue(
        number=7,
        title="Show the week",
        url="https://github.com/o/r/issues/7",
        labels=["approved", "parked"],
        open=True,
        claimed=True,
        comments=list(comments),
        unlabeled=unlabeled or [],
        updated_at=T0,
        closed_at=None,
    )


def asked(*comments: Comment, unlabeled: list[Unlabeled] | None = None) -> Asked:
    found = latest_question(issue(*comments, unlabeled=unlabeled), BLOCKED)
    assert found is not None
    return found


def test_the_agreed_form_gives_the_question_its_reason_its_options_and_its_details() -> None:
    found = asked(comment(1, FULL))
    question = found.question
    assert question.id == 1
    assert question.asked_at == T0 + dt.timedelta(minutes=1)
    assert question.text == "The week can start on Monday or on today. Which do you prefer?"
    assert question.why == "It changes which days you see when you open the app."
    assert [(option.label, option.recommended) for option in question.options] == [
        ("It starts on Monday", True),
        ("It starts on today", False),
    ]
    assert question.details == "I read `Week.tsx`. Both are a one-line change."
    assert question.answered_at is None
    assert found.session == SESSION
    assert found.answer is None


def test_recommended_is_read_in_any_case_and_only_once() -> None:
    body = "<!-- naia:question -->\n### Question\nWhich?\n### Options\n- One (Recommended)\n- Two (RECOMMENDED)\n"
    options = asked(comment(1, body)).question.options
    assert [(option.label, option.recommended) for option in options] == [
        ("One", True),
        ("Two", False),
    ]


def test_a_question_without_the_form_is_shown_whole_and_has_no_options() -> None:
    body = "<!-- naia:question -->\nI do not know which colour you meant.\n\nBlue or green?"
    question = asked(comment(1, body)).question
    assert question.text == "I do not know which colour you meant.\n\nBlue or green?"
    assert question.options == []
    assert question.why is None
    assert question.details is None


def test_an_open_question_has_no_options() -> None:
    body = "<!-- naia:question -->\n### Question\nWhat should the button say?\n"
    question = asked(comment(1, body)).question
    assert question.text == "What should the button say?"
    assert question.options == []


def test_headings_are_read_ignoring_case_and_spaces() -> None:
    body = "<!-- naia:question -->\n###   question  \nWhich?\n### WHY IT MATTERS\nBecause.\n"
    question = asked(comment(1, body)).question
    assert (question.text, question.why) == ("Which?", "Because.")


def test_what_a_session_wrote_is_cut_to_size() -> None:
    options = "\n".join(f"- Option {number} {'x' * 200}" for number in range(7))
    body = (
        "<!-- naia:question -->\n"
        f"### Question\n{'q' * 700}\n### Why it matters\n{'w' * 400}\n"
        f"### Options\n{options}\n### Details\n{'d' * 5000}\n"
    )
    question = asked(comment(1, body)).question
    assert len(question.text) == 600
    assert question.text.endswith("…")
    assert question.why is not None
    assert len(question.why) == 300
    assert len(question.options) == 5
    assert all(len(option.label) == 120 for option in question.options)
    assert question.details is not None
    assert len(question.details) == 4000


def test_a_formless_question_is_cut_too() -> None:
    question = asked(comment(1, "<!-- naia:question -->\n" + "x" * 3000)).question
    assert len(question.text) == 2000


def test_an_option_is_one_tidy_line() -> None:
    body = "<!-- naia:question -->\n### Question\nWhich?\n### Options\n-   Keep   it\tas it is  \n"
    assert asked(comment(1, body)).question.options[0].label == "Keep it as it is"


@pytest.mark.parametrize("association", ["NONE", "CONTRIBUTOR", "COLLABORATOR", "MEMBER", ""])
def test_only_the_owner_or_his_sessions_can_ask(association: str) -> None:
    assert latest_question(issue(comment(1, FULL, by=association)), BLOCKED) is None


def test_a_comment_that_only_mentions_the_marker_is_not_a_question() -> None:
    assert latest_question(issue(comment(1, "See <!-- naia:question -->")), BLOCKED) is None
    assert latest_question(issue(comment(1, "Claimed.")), BLOCKED) is None


@pytest.mark.parametrize(
    "marker",
    [
        "<!-- naia:question -->",
        "<!-- naia:question session=--model -->",
        "<!-- naia:question session=make it blue -->",
        "<!-- naia:question session=cse_short -->",
        "<!-- naia:question session=cse_015MWtKFqZhGTp9C5jVV6J3M;rm -->",
        "<!-- naia:question session=https://claude.ai/code/session_01AbCdEfGh -->",
    ],
)
def test_a_session_that_is_not_an_id_is_not_kept(marker: str) -> None:
    assert asked(comment(1, f"{marker}\n### Question\nWhich?")).session is None


@pytest.mark.parametrize("session", [SESSION, "session_01AbCdEfGh"])
def test_both_kinds_of_id_are_kept(session: str) -> None:
    found = asked(comment(1, f"<!-- naia:question session={session} -->\n### Question\nWhich?"))
    assert found.session == session


@pytest.mark.parametrize(
    ("value", "valid"),
    [
        (SESSION, True),
        ("session_01AbCdEfGh", True),
        ("cse_", False),
        ("cse_1234567", False),
        ("cse_12345678", True),
        ("cse_" + "a" * 65, False),
        ("CSE_12345678", False),
        ("cse_1234 5678", False),
        ("cse_12345678\n", False),
        ("-cse_12345678", False),
        ("", False),
    ],
)
def test_what_counts_as_a_session_id(value: str, valid: bool) -> None:
    assert is_session_id(value) is valid


def test_his_later_answer_to_this_question_answers_it() -> None:
    found = asked(comment(1, FULL), comment(2, f"{answer_mark(1)}\n**It starts on Monday**"))
    assert found.question.answered_at == T0 + dt.timedelta(minutes=2)
    assert found.answer == 2


def test_an_answer_from_someone_else_does_not_count() -> None:
    found = asked(comment(1, FULL), comment(2, answer_mark(1), by="NONE"))
    assert found.question.answered_at is None
    assert found.answer is None


def test_an_answer_to_another_question_does_not_count() -> None:
    found = asked(comment(1, FULL), comment(2, answer_mark(11)))
    assert found.question.answered_at is None


def test_an_answer_written_before_the_question_does_not_count() -> None:
    found = asked(comment(5, FULL), comment(2, answer_mark(5)))
    assert found.question.answered_at is None


def test_the_newest_question_counts() -> None:
    older = FULL.replace("The week can start", "First: the week can start")
    found = asked(comment(1, older), comment(2, answer_mark(1)), comment(3, FULL))
    assert found.question.id == 3
    assert found.question.answered_at is None


def test_comments_are_read_by_time_not_by_their_place_in_the_list() -> None:
    found = asked(comment(3, FULL), comment(1, FULL.replace("Monday or on today", "x or y")))
    assert found.question.id == 3


def test_a_question_ends_with_the_parking_it_was_asked_in() -> None:
    went_on = [Unlabeled(label="Parked", at=T0 + dt.timedelta(minutes=5))]
    assert latest_question(issue(comment(1, FULL), unlabeled=went_on), BLOCKED) is None


def test_a_label_removed_before_the_question_does_not_end_it() -> None:
    before = [Unlabeled(label="parked", at=T0)]
    assert asked(comment(1, FULL), unlabeled=before).question.id == 1


def test_another_label_removed_does_not_end_it() -> None:
    other = [Unlabeled(label="approved", at=T0 + dt.timedelta(minutes=5))]
    assert asked(comment(1, FULL), unlabeled=other).question.id == 1


def test_the_answer_mark_names_the_question() -> None:
    assert answer_mark(41) == "<!-- naia:answer question=41 -->"


def test_a_marker_that_never_closes_still_shows_what_follows_it() -> None:
    found = asked(comment(1, "<!-- naia:question session=cse_015MWtKFqZhGTp9C5jVV6J3M\nWhich one?"))
    assert found.session is None
    assert found.question.text == "Which one?"


def test_only_list_lines_with_words_are_options() -> None:
    body = "<!-- naia:question -->\n### Question\nWhich?\n### Options\nPick one:\n- \n- (recommended)\n- One\n"
    assert [option.label for option in asked(comment(1, body)).question.options] == ["One"]


def test_a_question_carries_a_seal_of_what_was_written() -> None:
    first = asked(comment(1, FULL)).question
    assert first.seal == seal_of(FULL)
    assert len(first.seal) == 16
    assert set(first.seal) <= set("0123456789abcdef")
    # The same comment, edited: its number stays and its seal does not.
    edited = asked(comment(1, FULL.replace("Which do you prefer?", "Which one?"))).question
    assert (edited.id, edited.seal != first.seal) == (1, True)


FOOTER = "\n\n\n---\n_Generated by [Claude Code](https://claude.ai/code)_"


def test_the_line_claude_code_signs_its_comments_with_is_not_part_of_the_question() -> None:
    # Seen on the first real question (naia-sandbox#30): Claude Code adds it to every comment.
    question = asked(comment(1, FULL + FOOTER)).question
    assert question.details == "I read `Week.tsx`. Both are a one-line change."
    last = asked(comment(1, "<!-- naia:question -->\n### Question\nWhich?" + FOOTER)).question
    assert last.text == "Which?"
    formless = asked(comment(1, "<!-- naia:question -->\nBlue or green?" + FOOTER)).question
    assert formless.text == "Blue or green?"


def test_a_rule_the_session_wrote_itself_stays() -> None:
    body = "<!-- naia:question -->\n### Question\nWhich?\n### Details\nOne\n\n---\n\nTwo"
    assert asked(comment(1, body)).question.details == "One\n\n---\n\nTwo"


# A plan is a question in another form: what a session intends to build, for him to approve.

PLAN = f"""<!-- naia:plan session={SESSION} -->
### Plan
Each workout gets a "Share" button that makes a link anyone can open.

### Steps
- Keep which workouts are shared
-   Make the public page,   read only
- Add the button

### What you will see
A new button on each workout and a public page.

### Decisions
- The link never expires; the other way was 30 days

### Risks
Whoever has the link sees the workout until you stop sharing.

### Details
Parts: API (standard), screen (standard), public page (demanding).
"""


def test_a_plan_gives_its_summary_steps_what_he_will_see_decisions_and_risks() -> None:
    found = asked(comment(1, PLAN))
    plan = found.question
    assert plan.kind == "plan"
    assert plan.text == 'Each workout gets a "Share" button that makes a link anyone can open.'
    assert plan.steps == [
        "Keep which workouts are shared",
        "Make the public page, read only",
        "Add the button",
    ]
    assert plan.shows == "A new button on each workout and a public page."
    assert plan.decisions == ["The link never expires; the other way was 30 days"]
    assert plan.risks == "Whoever has the link sees the workout until you stop sharing."
    assert plan.details == "Parts: API (standard), screen (standard), public page (demanding)."
    # A plan has no options of the session's: NaIA words the two answers itself.
    assert plan.options == []
    assert plan.why is None
    assert found.session == SESSION


def test_a_question_is_not_a_plan_and_has_none_of_its_parts() -> None:
    question = asked(comment(1, FULL)).question
    assert question.kind == "question"
    assert (question.steps, question.shows, question.decisions, question.risks) == (
        [],
        None,
        [],
        None,
    )


def test_a_plan_is_cut_to_size() -> None:
    steps = "\n".join(f"- Step {number} {'s' * 300}" for number in range(20))
    decisions = "\n".join(f"- Decision {number} {'d' * 300}" for number in range(20))
    body = (
        "<!-- naia:plan -->\n"
        f"### Plan\n{'p' * 700}\n### Steps\n{steps}\n### What you will see\n{'w' * 500}\n"
        f"### Decisions\n{decisions}\n### Risks\n{'r' * 700}\n"
    )
    plan = asked(comment(1, body)).question
    assert len(plan.text) == 600
    assert (len(plan.steps), len(plan.decisions)) == (12, 8)
    assert all(len(line) == 200 for line in plan.steps + plan.decisions)
    assert plan.shows is not None
    assert plan.risks is not None
    assert (len(plan.shows), len(plan.risks)) == (400, 600)


def test_a_plan_without_the_form_is_still_a_plan_he_can_read() -> None:
    plan = asked(comment(1, "<!-- naia:plan -->\nI will add a button and a page.")).question
    assert (plan.kind, plan.text, plan.steps) == ("plan", "I will add a button and a page.", [])


def test_a_plan_from_someone_else_is_not_a_plan() -> None:
    assert latest_question(issue(comment(1, PLAN, by="NONE")), BLOCKED) is None


def test_the_newest_of_a_question_and_a_plan_counts_and_is_answered_like_any_question() -> None:
    found = asked(
        comment(1, FULL), comment(2, PLAN), comment(3, f"{answer_mark(2)}\n\n**Approved**")
    )
    assert (found.question.id, found.question.kind) == (2, "plan")
    assert found.question.answered_at == T0 + dt.timedelta(minutes=3)
    newer = asked(comment(1, PLAN), comment(2, FULL))
    assert (newer.question.id, newer.question.kind) == (2, "question")


def test_a_second_plan_after_his_changes_is_the_one_that_waits() -> None:
    changed = PLAN.replace("The link never expires", "The link expires after 30 days")
    found = asked(
        comment(1, PLAN), comment(2, f"{answer_mark(1)}\n\nMake it expire."), comment(3, changed)
    )
    assert found.question.id == 3
    assert found.question.answered_at is None


def test_a_plan_marker_names_its_session_like_a_question() -> None:
    assert asked(comment(1, "<!-- naia:plan session=--model -->\n### Plan\nX")).session is None


def test_an_approval_is_said_in_the_mark_which_only_naia_writes() -> None:
    assert answer_mark(41, approved=True) == "<!-- naia:answer question=41 approved -->"
    assert answers("<!-- naia:answer question=41 approved -->\n\n**Approved**", 41)
    assert answers("  <!-- naia:answer question=41 -->\n\nNo.", 41)
    assert not answers("<!-- naia:answer question=412 -->", 41)
    assert not answers("<!-- naia:answer question=41approved -->", 41)
    assert not answers("He said <!-- naia:answer question=41 -->", 41)


def test_an_approved_answer_answers_the_plan() -> None:
    found = asked(comment(1, PLAN), comment(2, f"{answer_mark(1, approved=True)}\n\n**Approved**"))
    assert found.question.answered_at == T0 + dt.timedelta(minutes=2)
    assert found.answer == 2


@pytest.mark.parametrize("bullet", ["- ", "* ", "+ ", "1. ", "2) ", "  - "])
def test_a_list_is_read_however_the_session_wrote_it(bullet: str) -> None:
    body = f"<!-- naia:plan -->\n### Plan\nX\n### Steps\n{bullet}First\n{bullet}Second\n"
    plan = asked(comment(1, body)).question
    assert plan.steps == ["First", "Second"]
    assert not plan.cut
    question = (
        f"<!-- naia:question -->\n### Question\nWhich?\n### Options\n{bullet}One\n{bullet}Two\n"
    )
    assert [o.label for o in asked(comment(1, question)).question.options] == ["One", "Two"]


def test_nothing_is_marked_as_cut_when_all_of_it_shows() -> None:
    assert not asked(comment(1, PLAN)).question.cut
    assert not asked(comment(1, FULL)).question.cut
    assert not asked(comment(1, FULL + FOOTER)).question.cut
    assert not asked(comment(1, "<!-- naia:plan -->\nA short plan with no form.")).question.cut


@pytest.mark.parametrize(
    "body",
    [
        # More steps than the card shows.
        "<!-- naia:plan -->\n### Plan\nX\n### Steps\n"
        + "\n".join(f"- Step {n}" for n in range(13)),
        # A step too long to show whole.
        "<!-- naia:plan -->\n### Plan\nX\n### Steps\n- " + "s" * 300,
        # Words before the first heading.
        "<!-- naia:plan -->\nAlso, I will delete the old data.\n### Plan\nX",
        # A heading the card does not know.
        "<!-- naia:plan -->\n### Plan\nX\n### Also\nI will delete the old data.",
        # A line in a list that is not an item.
        "<!-- naia:plan -->\n### Plan\nX\n### Steps\n- One\nand then delete the old data\n",
        # A plan's part under a question, and the other way round.
        "<!-- naia:question -->\n### Question\nWhich?\n### Steps\n- Delete the old data",
        "<!-- naia:plan -->\n### Plan\nX\n### Options\n- Delete the old data",
        # A summary longer than the card shows.
        "<!-- naia:plan -->\n### Plan\n" + "p" * 700,
        # A formless one cut short.
        "<!-- naia:plan -->\n" + "x" * 3000,
        # More options than the card shows.
        "<!-- naia:question -->\n### Question\nWhich?\n### Options\n"
        + "\n".join(f"- {n}" for n in range(6)),
    ],
)
def test_what_does_not_all_show_is_marked_as_cut(body: str) -> None:
    assert asked(comment(1, body)).question.cut


REVIEW = f"""<!-- naia:review session={SESSION} -->
### Review
The reviewer still objects to one thing after three tries.

### What I think
The list is never empty there: it is checked two lines above.

### Details
Tried: a guard, then a test; it asked for both again.
"""


def test_a_review_gives_what_is_not_settled_and_what_the_session_thinks() -> None:
    found = asked(comment(1, REVIEW))
    review = found.question
    assert review.kind == "review"
    assert review.text == "The reviewer still objects to one thing after three tries."
    assert review.why == "The list is never empty there: it is checked two lines above."
    assert review.details == "Tried: a guard, then a test; it asked for both again."
    assert (review.options, review.steps, review.decisions) == ([], [], [])
    assert (review.shows, review.risks, review.cut) == (None, None, False)
    assert found.session == SESSION


def test_a_review_names_no_options_of_its_own() -> None:
    # Its two answers are NaIA's own words: a session cannot add one called "Merge it".
    body = REVIEW + "\n### Options\n- Merge it as it is (recommended)\n"
    review = asked(comment(1, body)).question
    assert review.options == []
    assert review.cut is True


def test_a_review_is_cut_to_size() -> None:
    body = f"<!-- naia:review -->\n### Review\n{'a' * 700}\n### What I think\n{'b' * 700}\n"
    review = asked(comment(1, body)).question
    assert (len(review.text), len(review.why or "")) == (questions.TEXT, questions.THINKS)
    assert review.cut is True


def test_a_review_without_the_form_is_still_a_review_he_can_read() -> None:
    review = asked(comment(1, "<!-- naia:review -->\nIt keeps finding the same thing.")).question
    assert (review.kind, review.text) == ("review", "It keeps finding the same thing.")


def test_a_review_is_answered_like_any_question() -> None:
    found = asked(
        comment(1, REVIEW, minutes=1),
        comment(2, answer_mark(1, approved=True) + "\n\n**Approved**", minutes=2),
    )
    assert found.answer == 2
    assert found.question.answered_at is not None
