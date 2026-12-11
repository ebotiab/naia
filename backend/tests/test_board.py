"""From a repository's snapshot to tasks in one state each. No GitHub, no clock: plain data in."""

import datetime as dt
import json
from pathlib import Path

from naia.board import STALLED_AFTER, STUCK_AFTER, Task, derive_tasks
from naia.github import (
    Check,
    CheckState,
    Comment,
    Issue,
    PullRequest,
    Snapshot,
    Unlabeled,
    parse_snapshot,
)
from naia.projects import Labels, Project

NOW = dt.datetime(2026, 12, 9, 15, 0, tzinfo=dt.UTC)
RECENT = NOW - dt.timedelta(minutes=10)
PROJECT = Project(repo="o/r")


def issue(number: int, *labels: str, claimed: bool = False, updated: dt.datetime = RECENT) -> Issue:
    return Issue(
        number=number,
        title=f"Issue {number}",
        url=f"https://github.com/o/r/issues/{number}",
        labels=list(labels),
        open=True,
        claimed=claimed,
        updated_at=updated,
        closed_at=None,
    )


def closed(number: int, when: dt.datetime) -> Issue:
    return issue(number, "approved").model_copy(
        update={"open": False, "closed_at": when, "updated_at": when}
    )


def pull(
    number: int,
    branch: str = "claude/thing-7",
    closes: tuple[int, ...] = (),
    updated: dt.datetime = RECENT,
    author: str = "ebotiab",
    **checks: CheckState,
) -> PullRequest:
    return PullRequest(
        number=number,
        title=f"Pull {number}",
        url=f"https://github.com/o/r/pull/{number}",
        branch=branch,
        author=author,
        draft=False,
        head=f"{number:040x}",
        created_at=updated,
        updated_at=updated,
        closes=list(closes),
        checks=[Check(name=name, state=state) for name, state in checks.items()],
    )


def tasks(
    issues: list[Issue], pulls: list[PullRequest] | None = None, project: Project = PROJECT
) -> list[Task]:
    snapshot = Snapshot(repo=project.repo, issues=issues, pulls=pulls or [], truncated=False)
    return derive_tasks(project, snapshot, NOW)


def only(found: list[Task]) -> Task:
    assert len(found) == 1, found
    return found[0]


def test_an_issue_the_owner_has_not_approved_is_an_idea() -> None:
    task = only(tasks([issue(3)]))
    assert (task.state, task.reason) == ("idea", None)
    assert (task.id, task.project, task.title) == ("o/r#3", "r", "Issue 3")
    assert task.issue is not None
    assert task.issue.number == 3
    assert task.pull is None


def test_an_approved_issue_nobody_took_is_ready() -> None:
    assert only(tasks([issue(3, "approved")])).state == "ready"


def test_a_claimed_issue_is_in_progress() -> None:
    assert only(tasks([issue(3, "approved", claimed=True)])).state == "in_progress"


def test_an_in_progress_label_counts_like_a_claim() -> None:
    project = Project(repo="o/r", labels=Labels(approved="listo", in_progress=["en curso"]))
    assert only(tasks([issue(3, "listo", "en curso")], project=project)).state == "in_progress"


def test_work_that_went_quiet_needs_the_owner() -> None:
    quiet = NOW - STALLED_AFTER - dt.timedelta(minutes=1)
    task = only(tasks([issue(3, "approved", claimed=True, updated=quiet)]))
    assert (task.state, task.reason) == ("needs_you", "stalled")


def test_the_queue_issue_is_not_a_task() -> None:
    assert tasks([issue(1, "queue")]) == []


def test_a_blocked_issue_needs_the_owner() -> None:
    task = only(tasks([issue(3, "approved", "parked")]))
    assert (task.state, task.reason) == ("needs_you", "blocked")


def test_labels_compare_without_case_and_blocked_wins_over_approved() -> None:
    task = only(tasks([issue(3, "Approved", "PARKED")]))
    assert (task.state, task.reason) == ("needs_you", "blocked")


def test_blocked_wins_even_with_a_green_pull_request() -> None:
    task = only(tasks([issue(7, "approved", "parked")], [pull(14, closes=(7,), Backend="success")]))
    assert (task.state, task.reason) == ("needs_you", "blocked")
    assert task.pull is not None
    assert task.pull.number == 14


def test_a_pull_request_with_checks_running_is_being_checked() -> None:
    task = only(
        tasks(
            [issue(7, "approved")], [pull(14, closes=(7,), Backend="success", Frontend="pending")]
        )
    )
    assert (task.state, task.reason) == ("checking", None)
    assert task.title == "Issue 7"
    assert task.engine == "claude"
    assert [check.name for check in task.checks] == ["Backend", "Frontend"]


def test_green_checks_with_the_gate_pending_wait_for_the_owners_eye() -> None:
    task = only(
        tasks([issue(7, "approved")], [pull(14, closes=(7,), Backend="success", Design="pending")])
    )
    assert (task.state, task.reason) == ("needs_you", "design")


def test_the_gate_alone_is_not_a_design_waiting() -> None:
    # Nothing else has run yet: there is nothing to look at.
    assert only(tasks([], [pull(14, Design="pending")])).state == "checking"


def test_the_gate_has_the_name_the_project_gives_it() -> None:
    project = Project(repo="o/r", gate="Diseño")
    checks = [Check(name="Backend", state="success"), Check(name="Diseño", state="pending")]
    waiting = pull(14).model_copy(update={"checks": checks})
    assert only(tasks([], [waiting], project=project)).reason == "design"


def test_a_failing_check_is_the_agents_to_fix_for_a_while() -> None:
    assert only(tasks([], [pull(14, Backend="failure", Design="pending")])).state == "checking"


def test_a_check_that_stays_failing_needs_the_owner() -> None:
    old = NOW - STUCK_AFTER - dt.timedelta(minutes=1)
    task = only(tasks([], [pull(14, updated=old, Backend="failure")]))
    assert (task.state, task.reason) == ("needs_you", "stuck")


def test_a_green_pull_request_nobody_merges_needs_the_owner() -> None:
    old = NOW - STUCK_AFTER - dt.timedelta(minutes=1)
    task = only(tasks([], [pull(14, updated=old, Backend="success", Design="success")]))
    assert (task.state, task.reason) == ("needs_you", "stuck")


def test_a_draft_is_still_being_worked_on_whatever_its_checks_say() -> None:
    old = NOW - STUCK_AFTER - dt.timedelta(minutes=1)
    green = pull(14, Backend="success", Design="pending").model_copy(update={"draft": True})
    idle = pull(15, updated=old, Backend="success").model_copy(update={"draft": True})
    found = {task.id: task.state for task in tasks([], [green, idle])}
    assert found == {"o/r!14": "checking", "o/r!15": "checking"}


def test_a_pull_request_with_no_checks_is_being_checked() -> None:
    assert only(tasks([], [pull(14)])).state == "checking"


def test_a_pull_request_with_no_issue_is_a_task_of_its_own() -> None:
    task = only(tasks([], [pull(2, branch="dependabot/npm/x", Backend="pending")]))
    assert (task.id, task.title, task.issue, task.engine) == ("o/r!2", "Pull 2", None, None)


def test_a_pull_request_that_closes_a_missing_issue_is_one_task_without_an_issue() -> None:
    task = only(tasks([issue(3)], [pull(14, branch="fix", closes=(999,))])[-1:])
    assert (task.id, task.issue) == ("o/r!14", None)
    assert len(tasks([issue(3)], [pull(14, branch="fix", closes=(999,))])) == 2


def test_a_branch_that_ends_or_starts_with_the_issue_number_belongs_to_it() -> None:
    ends = only(tasks([issue(7, "approved")], [pull(14, branch="claude/green-heading-7")]))
    starts = only(tasks([issue(6, "approved")], [pull(20, branch="6-spike-one-line")]))
    assert (ends.id, starts.id) == ("o/r#7", "o/r#6")
    assert (ends.engine, starts.engine) == ("claude", None)


def test_a_bots_branch_that_happens_to_end_in_a_number_takes_no_issue() -> None:
    # "…/checkout-5" is version 5 of an action, not issue 5.
    bump = pull(
        30,
        branch="dependabot/github_actions/actions/checkout-5",
        author="dependabot",
        Backend="success",
    )
    found = {task.id: task for task in tasks([issue(5)], [bump])}
    assert found["o/r#5"].state == "idea"
    assert found["o/r#5"].pull is None
    assert found["o/r!30"].title == "Pull 30"
    assert len(found) == 2


def test_an_issue_closed_while_its_pull_request_is_still_open_is_one_card_not_two() -> None:
    waiting = pull(14, closes=(8,), Backend="success", Design="pending")
    task = only(tasks([closed(8, NOW - dt.timedelta(days=1))], [waiting]))
    assert (task.id, task.state, task.reason) == ("o/r!14", "needs_you", "design")


def test_a_task_carries_the_commit_its_pull_request_stands_on() -> None:
    task = only(tasks([issue(7, "approved")], [pull(14, closes=(7,))]))
    assert task.head == f"{14:040x}"
    assert only(tasks([issue(3)])).head is None


def test_a_bots_pull_request_is_automatic_and_a_persons_is_not() -> None:
    bump = only(tasks([], [pull(30, branch="dependabot/npm/x", author="dependabot")]))
    app = only(tasks([], [pull(31, branch="x", author="renovate[bot]")]))
    mine = only(tasks([], [pull(32, branch="fix")]))
    worked = only(tasks([issue(7, "approved")], [pull(14, closes=(7,), author="dependabot")]))
    assert (bump.automatic, app.automatic, mine.automatic, worked.automatic) == (
        True,
        True,
        False,
        False,
    )


def test_a_codex_branch_names_its_engine() -> None:
    assert only(tasks([], [pull(14, branch="codex/thing")])).engine == "codex"


def test_two_pull_requests_for_one_issue_do_not_hide_each_other() -> None:
    found = tasks([issue(7, "approved")], [pull(14, closes=(7,)), pull(15, closes=(7,))])
    assert sorted(task.id for task in found) == ["o/r!15", "o/r#7"]


def test_an_issue_closed_this_week_is_done_and_an_older_one_is_gone() -> None:
    found = tasks([closed(8, NOW - dt.timedelta(days=6)), closed(9, NOW - dt.timedelta(days=8))])
    task = only(found)
    assert (task.id, task.state) == ("o/r#8", "done")


def test_what_needs_the_owner_comes_first_and_the_longest_wait_leads() -> None:
    older = NOW - dt.timedelta(hours=1)
    found = tasks(
        [issue(1), issue(2, "parked"), issue(3, "parked", updated=older), issue(4, updated=older)],
    )
    assert [task.id for task in found] == ["o/r#3", "o/r#2", "o/r#4", "o/r#1"]


def test_the_sandbox_as_recorded() -> None:
    fixture = Path(__file__).parent / "fixtures" / "snapshot-naia-sandbox.json"
    snapshot = parse_snapshot(
        "ebotiab/naia-sandbox", json.loads(fixture.read_text(encoding="utf-8"))
    )
    project = Project(repo="ebotiab/naia-sandbox")
    found = {task.id: task for task in derive_tasks(project, snapshot, NOW)}
    heading, line = found["ebotiab/naia-sandbox#7"], found["ebotiab/naia-sandbox#6"]
    assert (heading.state, heading.reason, heading.engine) == ("needs_you", "design", "claude")
    assert (line.state, line.reason, line.engine) == ("needs_you", "design", None)
    assert heading.head is not None
    assert not heading.automatic
    assert found["ebotiab/naia-sandbox!2"].automatic
    for number in (2, 3):
        dependabot = found[f"ebotiab/naia-sandbox!{number}"]
        assert (dependabot.state, dependabot.reason, dependabot.issue) == (
            "needs_you",
            "stuck",
            None,
        )
    assert "ebotiab/naia-sandbox#1" not in found
    assert {found[f"ebotiab/naia-sandbox#{n}"].state for n in (4, 5, 8, 9)} == {"done"}
    assert len(found) == 8


QUESTION = "<!-- naia:question session=cse_015MWtKFqZhGTp9C5jVV6J3M -->\n### Question\nWhich?\n### Options\n- One (recommended)\n- Two\n"


def said(number: int, body: str, minutes: int) -> Comment:
    return Comment(
        id=number, body=body, association="OWNER", created_at=RECENT + dt.timedelta(minutes=minutes)
    )


def test_a_parked_task_shows_the_question_its_session_asked() -> None:
    parked = issue(7, "approved", "parked", claimed=True).model_copy(
        update={"comments": [said(41, QUESTION, 1)]}
    )
    task = only(tasks([parked]))
    assert (task.state, task.reason) == ("needs_you", "blocked")
    assert task.question is not None
    assert task.question.id == 41
    assert [option.label for option in task.question.options] == ["One", "Two"]
    assert task.question.answered_at is None


def test_a_question_he_answered_is_unheard_until_the_session_goes_on() -> None:
    parked = issue(7, "approved", "parked", claimed=True).model_copy(
        update={
            "comments": [
                said(41, QUESTION, 1),
                said(42, "<!-- naia:answer question=41 -->\n**One**", 2),
            ]
        }
    )
    task = only(tasks([parked]))
    assert (task.state, task.reason) == ("needs_you", "unheard")
    assert task.question is not None
    assert task.question.answered_at == RECENT + dt.timedelta(minutes=2)


def test_a_parked_task_without_a_question_is_blocked_as_before() -> None:
    parked = issue(7, "approved", "parked").model_copy(
        update={"comments": [said(41, "Tried three fixes; the check still fails.", 1)]}
    )
    task = only(tasks([parked]))
    assert (task.state, task.reason) == ("needs_you", "blocked")
    assert task.question is None


def test_a_question_is_not_shown_once_the_task_is_no_longer_parked() -> None:
    going = issue(7, "approved", claimed=True).model_copy(
        update={"comments": [said(41, QUESTION, 1)]}
    )
    task = only(tasks([going]))
    assert task.state == "in_progress"
    assert task.question is None


def test_a_project_with_its_own_blocked_label_reads_questions_under_it() -> None:
    project = Project(repo="o/r", labels=Labels(blocked=["Bloqueada"]))
    parked = issue(7, "approved", "bloqueada").model_copy(
        update={
            "comments": [said(41, QUESTION, 1)],
            "unlabeled": [Unlabeled(label="BLOQUEADA", at=RECENT + dt.timedelta(minutes=5))],
        }
    )
    # The label came off after the question and is on again: that question is over.
    task = only(tasks([parked], project=project))
    assert (task.reason, task.question) == ("blocked", None)


# A task's level: how much model it needs, from its `level:` label.


def test_a_task_carries_the_level_its_issue_is_labelled_with() -> None:
    assert only(tasks([issue(3, "approved", "level:standard")])).level == "standard"
    assert only(tasks([issue(3, "approved", "Level:Demanding")])).level == "demanding"
    assert only(tasks([issue(3, "level:light")])).level == "light"


def test_a_task_with_no_level_or_an_unknown_one_has_none() -> None:
    assert only(tasks([issue(3, "approved")])).level is None
    assert only(tasks([issue(3, "approved", "level:huge", "levelling")])).level is None


def test_between_two_levels_the_higher_one_counts() -> None:
    assert (
        only(tasks([issue(3, "approved", "level:light", "level:demanding")])).level == "demanding"
    )
    assert only(tasks([issue(3, "approved", "level:standard", "level:light")])).level == "standard"


def test_a_pull_request_of_an_issue_keeps_the_issues_level() -> None:
    task = only(
        tasks([issue(7, "approved", "level:light")], [pull(14, closes=(7,), Backend="success")])
    )
    assert task.level == "light"


def test_a_pull_request_nobody_opened_an_issue_for_has_no_level() -> None:
    assert only(tasks([], [pull(2, branch="dependabot/x", author="dependabot")])).level is None


# A request split into parts: his own words, now the list of its parts. It is work in progress,
# not an idea, and it says how far it is.

PARTS = """Add three lines to the README.

## Parts

- [ ] #37 Line 1: asking for a change
- [x] #38 Line 2: seeing the plan
- [ ] #39 Line 3: answering a question
"""


def request(body: str = PARTS, *labels: str) -> Issue:
    return issue(36, "request", *labels).model_copy(update={"body": body})


def test_a_request_split_into_parts_is_in_progress_and_counts_them() -> None:
    found = tasks([request(), issue(38, "approved"), issue(39, "approved", claimed=True)])
    split = next(task for task in found if task.issue and task.issue.number == 36)
    # #37 is not among the open issues: it is done. #38 is open, whatever its box says.
    assert (split.state, split.reason) == ("in_progress", None)
    assert split.parts is not None
    assert (split.parts.done, split.parts.total) == (1, 3)
    # The part the session that split it does itself: the first of the list.
    assert split.parts.first == 37


def test_a_part_closed_lately_counts_as_done() -> None:
    found = tasks([request(), closed(37, RECENT), issue(38, "approved"), issue(39, "approved")])
    split = next(task for task in found if task.issue and task.issue.number == 36)
    assert split.parts is not None
    assert (split.parts.done, split.parts.total) == (1, 3)


def test_when_github_had_more_issues_than_naia_read_a_missing_part_is_not_counted_as_done() -> None:
    snapshot = Snapshot(
        repo="o/r", issues=[request(), issue(38, "approved")], pulls=[], truncated=True
    )
    split = next(
        task
        for task in derive_tasks(PROJECT, snapshot, NOW)
        if task.issue and task.issue.number == 36
    )
    assert split.parts is not None
    assert (split.parts.done, split.parts.total) == (0, 3)


def test_an_issue_that_is_no_request_does_not_become_work_by_listing_parts() -> None:
    idea = issue(36).model_copy(update={"body": PARTS})
    task = only(tasks([idea]))
    assert (task.state, task.parts) == ("idea", None)


def test_a_request_without_parts_is_what_its_labels_say() -> None:
    assert only(tasks([request("Just words.")])).state == "idea"
    waiting = only(tasks([request("Just words.", "approved")]))
    assert (waiting.state, waiting.parts) == ("ready", None)


def test_a_request_still_approved_is_judged_as_any_task_and_carries_its_parts() -> None:
    # The session has not taken `approved` off yet: the task is what it was a moment ago.
    task = only(tasks([request(PARTS, "approved").model_copy(update={"claimed": True})]))
    assert task.state == "in_progress"


def test_parts_are_read_from_the_list_and_nothing_else() -> None:
    body = (
        "See #5 and #6.\n\n## Parts\n\n- [ ] #37 one\n* [X] #38 two\n- [ ] not a part\n"
        "- [ ] #37 again\n- #40 no box\n\n## Notes\n\n- [ ] #99 not a part: another section\n"
    )
    found = tasks([request(body), issue(37, "approved"), issue(38, "approved")])
    split = next(task for task in found if task.issue and task.issue.number == 36)
    assert split.parts is not None
    assert split.parts.total == 2


def test_a_parked_request_with_parts_still_needs_him() -> None:
    task = only(tasks([request(PARTS, "parked")]))
    assert (task.state, task.reason) == ("needs_you", "blocked")


def test_a_task_says_that_its_review_is_waited_for() -> None:
    task = only(tasks([], [pull(14, Backend="success", Review="pending")]))
    assert (task.state, task.reason, task.review) == ("checking", None, "waiting")


def test_a_task_says_that_its_review_found_problems() -> None:
    found = pull(14, Backend="success", Review="failure").model_copy(
        update={"findings": ["Return zero for an empty list"]}
    )
    task = only(tasks([], [found]))
    assert (task.state, task.review) == ("checking", "problems")
    assert task.findings == ["Return zero for an empty list"]


def test_a_review_that_passed_says_nothing() -> None:
    task = only(tasks([], [pull(14, Backend="success", Review="success", Design="pending")]))
    assert (task.state, task.reason, task.review) == ("needs_you", "design", None)


def test_the_look_is_not_asked_for_while_the_review_is_pending() -> None:
    task = only(tasks([], [pull(14, Backend="success", Review="pending", Design="pending")]))
    assert (task.state, task.reason) == ("checking", None)


def test_a_review_nobody_asked_for_ends_up_with_the_owner() -> None:
    old = NOW - STUCK_AFTER - dt.timedelta(minutes=1)
    task = only(tasks([], [pull(14, updated=old, Backend="success", Review="pending")]))
    assert (task.state, task.reason, task.review) == ("needs_you", "stuck", "waiting")
    # Something else still running is not a forgotten review.
    running = pull(14, updated=old, Backend="pending", Review="pending")
    assert only(tasks([], [running])).state == "checking"


def test_the_review_has_the_name_the_project_gives_it() -> None:
    project = Project(repo="o/r", review="Revisión")
    checks = [Check(name="Backend", state="success"), Check(name="Revisión", state="failure")]
    task = only(tasks([], [pull(14).model_copy(update={"checks": checks})], project=project))
    assert task.review == "problems"
    assert only(tasks([], [pull(14, Review="failure")], project=project)).review is None


def test_a_task_without_a_pull_request_has_no_review() -> None:
    task = only(tasks([issue(7, "approved")]))
    assert (task.review, task.findings) == (None, [])


REVIEW_ASKED = "<!-- naia:review session=cse_015MWtKFqZhGTp9C5jVV6J3M -->\n### Review\nNot settled."


def passed_review(*, approved: bool = True, **checks: CheckState) -> Task:
    """Issue #7, parked on a review question he answered, with its pull request #14."""
    mark = f"<!-- naia:answer question=1{' approved' if approved else ''} -->"
    parked = issue(7, "approved", "parked").model_copy(
        update={"comments": [said(1, REVIEW_ASKED, -30), said(2, f"{mark}\n\nFine.", -10)]}
    )
    change = pull(14, closes=(7,)).model_copy(
        update={"checks": [Check(name=name, state=state) for name, state in checks.items()]}
    )
    return only(tasks([parked], [change]))


def test_a_change_he_passed_goes_on_to_the_look_he_has_to_approve() -> None:
    # Its issue is still parked: the session may be gone. What is left is the pull request's.
    task = passed_review(Backend="success", Review="success", Design="pending")
    assert (task.state, task.reason, task.question) == ("needs_you", "design", None)


def test_a_change_he_passed_is_being_checked_until_its_checks_are_done() -> None:
    task = passed_review(Backend="success", Review="failure")
    assert (task.state, task.reason, task.question) == ("checking", None, None)


def test_a_review_he_answered_with_words_stays_with_its_session() -> None:
    task = passed_review(approved=False, Backend="success", Review="failure")
    assert (task.state, task.reason) == ("needs_you", "unheard")
    assert task.question is not None


def test_an_approved_plan_is_not_a_passed_change() -> None:
    plan = "<!-- naia:plan -->\n### Plan\nA button."
    parked = issue(7, "approved", "parked").model_copy(
        update={
            "comments": [
                said(1, plan, -30),
                said(2, "<!-- naia:answer question=1 approved -->\n\n**Approved**", -10),
            ]
        }
    )
    task = only(tasks([parked], [pull(14, closes=(7,), Backend="success", Design="pending")]))
    assert (task.state, task.reason) == ("needs_you", "unheard")


def test_a_passed_review_without_a_pull_request_stays_parked() -> None:
    parked = issue(7, "approved", "parked").model_copy(
        update={
            "comments": [
                said(1, REVIEW_ASKED, -30),
                said(2, "<!-- naia:answer question=1 approved -->", -10),
            ]
        }
    )
    assert only(tasks([parked])).reason == "unheard"


def test_an_issue_someone_is_assigned_to_is_taken() -> None:
    # A session the queue started says so with an assignee, not with NaIA's claim comment.
    taken = issue(3, "approved").model_copy(update={"assigned": True})
    assert only(tasks([taken])).state == "in_progress"
    quiet = NOW - STALLED_AFTER - dt.timedelta(minutes=1)
    stalled = issue(3, "approved", updated=quiet).model_copy(update={"assigned": True})
    assert (only(tasks([stalled])).state, only(tasks([stalled])).reason) == ("needs_you", "stalled")
    # An idea nobody approved is still an idea, whoever is assigned to it.
    idea = issue(3).model_copy(update={"assigned": True})
    assert only(tasks([idea])).state == "idea"
