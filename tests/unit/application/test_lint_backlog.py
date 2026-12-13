from work_flow.application.lint_backlog import lint_backlog

IN_PROGRESS = b"---\nid: TASK-1\nstatus: In Progress\n---\n"


class FakeTrees:
    def __init__(self, files: dict[str, bytes]) -> None:
        self.files = files
        self.asked: list[tuple[str, str]] = []

    def read_tree(self, root: str, under: str) -> dict[str, bytes]:
        self.asked.append((root, under))
        return self.files


def test_reads_the_task_folder_and_lints_only_markdown() -> None:
    trees = FakeTrees({"backlog/tasks/task-1.md": IN_PROGRESS, "backlog/tasks/x.txt": IN_PROGRESS})

    assert lint_backlog("/repo", trees) == (
        "backlog/tasks/task-1.md: TASK-1 is In Progress without acceptance criteria",
    )
    assert trees.asked == [("/repo", "backlog/tasks")]


def test_undecodable_bytes_do_not_stop_the_lint() -> None:
    assert lint_backlog("/repo", FakeTrees({"backlog/tasks/t.md": IN_PROGRESS + b"\xff"})) != ()
