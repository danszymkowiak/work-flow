from dataclasses import dataclass, field

from work_flow.application.guard_edit import guard_edit

ROOT = "/repo"


@dataclass
class FakeRepository:
    on_base: dict[str, bool | None] = field(default_factory=dict)
    files: dict[str, str] = field(default_factory=dict)
    root: str | None = ROOT
    base_queries: list[str] = field(default_factory=list)
    links: dict[str, str] = field(default_factory=dict)

    def real_path(self, path: str) -> str:
        return self.links.get(path, path)

    def root_of(self, path: str) -> str | None:
        return self.root

    def exists_on_base(self, root: str, base: str, path: str) -> bool | None:
        self.base_queries.append(f"{base}:{path}")
        return self.on_base.get(path, False)

    def read_current(self, path: str) -> str | None:
        return self.files.get(path)

    def exists(self, path: str) -> bool:
        return path in self.files


def edit(path: str, old: str, new: str) -> dict[str, object]:
    return {"file_path": path, "old_string": old, "new_string": new}


def test_non_test_file_is_allowed_without_asking_git() -> None:
    repo = FakeRepository()

    verdict = guard_edit("Edit", edit("/repo/src/a.py", "x", "y"), "origin/main", repo)

    assert verdict.allow
    assert repo.base_queries == []


def test_new_test_file_is_allowed() -> None:
    write = {"file_path": "/repo/tests/test_new.py", "content": "def test(): ..."}

    assert guard_edit("Write", write, "origin/main", FakeRepository()).allow


def test_changing_a_test_on_base_is_blocked() -> None:
    repo = FakeRepository(on_base={"tests/test_a.py": True})

    verdict = guard_edit("Edit", edit("/repo/tests/test_a.py", "x", "y"), "main", repo)

    assert not verdict.allow
    assert repo.base_queries == ["main:tests/test_a.py"]


def test_adding_to_a_test_on_base_is_allowed() -> None:
    repo = FakeRepository(on_base={"tests/test_a.py": True}, files={"/repo/tests/test_a.py": "x\n"})

    assert guard_edit("Edit", edit("/repo/tests/test_a.py", "x", "x\ny"), "main", repo).allow


def test_overwriting_a_test_on_base_compares_with_the_current_file() -> None:
    repo = FakeRepository(
        on_base={"tests/test_a.py": True}, files={"/repo/tests/test_a.py": "a\nb\n"}
    )
    path = "/repo/tests/test_a.py"

    assert guard_edit("Write", {"file_path": path, "content": "a\nb\nc\n"}, "m", repo).allow
    assert not guard_edit("Write", {"file_path": path, "content": "a\n"}, "m", repo).allow


def test_override_file_allows() -> None:
    repo = FakeRepository(
        on_base={"tests/test_a.py": True}, files={"/repo/.work-flow/allow-test-edits": ""}
    )

    assert guard_edit("Edit", edit("/repo/tests/test_a.py", "x", "y"), "main", repo).allow


def test_no_repository_allows_test_edits_with_a_warning() -> None:
    verdict = guard_edit(
        "Edit", edit("/elsewhere/tests/t.py", "x", "y"), "main", FakeRepository(root=None)
    )

    assert verdict.allow
    assert verdict.message is not None


def test_unknown_base_allows_with_a_warning() -> None:
    repo = FakeRepository(on_base={"tests/test_a.py": None})

    verdict = guard_edit("Edit", edit("/repo/tests/test_a.py", "x", "y"), "main", repo)

    assert verdict.allow
    assert verdict.message is not None


def test_input_without_a_file_path_is_allowed_with_a_warning() -> None:
    verdict = guard_edit("Edit", {}, "main", FakeRepository())

    assert verdict.allow
    assert verdict.message is not None


def test_unreadable_edit_input_on_a_base_test_is_blocked() -> None:
    repo = FakeRepository(on_base={"tests/test_a.py": True})

    verdict = guard_edit("Edit", {"file_path": "/repo/tests/test_a.py"}, "main", repo)

    assert not verdict.allow


def test_a_mid_line_edit_that_rewrites_an_assert_is_blocked() -> None:
    path = "/repo/tests/test_a.py"
    repo = FakeRepository(
        on_base={"tests/test_a.py": True}, files={path: "    assert total == 10\n"}
    )
    weaken = edit(path, "total == 10", "True or \\\ntotal == 10")

    assert not guard_edit("Edit", weaken, "main", repo).allow


def test_windows_paths_from_claude_are_checked_against_git_root() -> None:
    path = "C:\\repo\\tests\\test_a.py"
    repo = FakeRepository(root="C:/repo", on_base={"tests/test_a.py": True}, files={path: "x\n"})

    assert not guard_edit("Edit", edit(path, "x", "y"), "main", repo).allow
    assert repo.base_queries == ["main:tests/test_a.py"]


def test_a_symlinked_path_is_resolved_before_asking_git() -> None:
    link, real = "/link/tests/test_a.py", "/repo/tests/test_a.py"
    repo = FakeRepository(
        on_base={"tests/test_a.py": True}, files={link: "x\n"}, links={link: real}
    )

    assert not guard_edit("Edit", edit(link, "x", "y"), "main", repo).allow


def test_a_path_outside_the_root_allows_with_a_warning() -> None:
    repo = FakeRepository(on_base={"tests/test_a.py": True})

    verdict = guard_edit("Edit", edit("/other/tests/test_a.py", "x", "y"), "main", repo)

    assert verdict.allow
    assert verdict.message is not None
    assert repo.base_queries == []


def test_the_root_is_resolved_like_the_file_path() -> None:
    path = "X:/repo/tests/test_a.py"
    repo = FakeRepository(
        root="X:/repo",
        on_base={"tests/test_a.py": True},
        files={path: "x\n"},
        links={path: "D:/real/repo/tests/test_a.py", "X:/repo": "D:/real/repo"},
    )

    assert not guard_edit("Edit", edit(path, "x", "y"), "main", repo).allow


def test_an_addition_matched_only_through_curly_quotes_is_blocked() -> None:
    path = "/repo/tests/test_a.py"
    repo = FakeRepository(on_base={"tests/test_a.py": True}, files={path: "msg = “hi”\n"})
    add = edit(path, 'msg = "hi"\n', 'msg = "hi"\nmore = 1\n')

    assert not guard_edit("Edit", add, "main", repo).allow
