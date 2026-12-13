import pytest

from work_flow.domain.backlog_lint import lint


def task(status: str, criteria: str | None = "- [ ] #1 does a thing\n", task_id: str = "1") -> str:
    ac = (
        ""
        if criteria is None
        else f"## Acceptance Criteria\n<!-- AC:BEGIN -->\n{criteria}<!-- AC:END -->\n"
    )
    return f"---\nid: TASK-{task_id}\ntitle: x\nstatus: {status}\n---\n\n## Description\n\n{ac}"


def test_in_progress_without_criteria_fails() -> None:
    [problem] = lint({"backlog/tasks/task-1 - x.md": task("In Progress", None)})

    assert (
        problem == "backlog/tasks/task-1 - x.md: TASK-1 is In Progress without acceptance criteria"
    )


@pytest.mark.parametrize("criteria", ["", "\n", "no checkbox here\n"])
def test_in_progress_with_an_empty_criteria_block_fails(criteria: str) -> None:
    assert lint({"t.md": task("In Progress", criteria)}) != ()


@pytest.mark.parametrize("criteria", ["- [ ] #1 a\n", "- [x] #1 a\n- [ ] #2 b\n"])
def test_in_progress_with_criteria_passes(criteria: str) -> None:
    assert lint({"t.md": task("In Progress", criteria)}) == ()


@pytest.mark.parametrize("status", ["To Do", "Done"])
def test_other_statuses_pass_without_criteria(status: str) -> None:
    assert lint({"t.md": task(status, None)}) == ()


@pytest.mark.parametrize("status", ["'In Progress'", '"In Progress"'])
def test_quoted_status_is_read(status: str) -> None:
    assert lint({"t.md": task(status, None)}) != ()


def test_criteria_of_the_definition_of_done_do_not_count() -> None:
    text = (
        task("In Progress", None)
        + "## Definition of Done\n<!-- DOD:BEGIN -->\n- [ ] #1 x\n<!-- DOD:END -->\n"
    )

    assert lint({"t.md": text}) != ()


def test_status_outside_the_frontmatter_is_ignored() -> None:
    text = "---\nid: TASK-2\nstatus: To Do\n---\nstatus: In Progress\n"

    assert lint({"t.md": text}) == ()


def test_problems_are_sorted_by_path_and_files_without_an_id_use_the_path() -> None:
    files = {"b.md": "---\nstatus: In Progress\n---\n", "a.md": task("In Progress", None, "9")}

    assert lint(files) == (
        "a.md: TASK-9 is In Progress without acceptance criteria",
        "b.md: b.md is In Progress without acceptance criteria",
    )
