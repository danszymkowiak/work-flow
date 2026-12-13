import pytest

from work_flow.domain.decision_check import Branch, check

BASE = """
[project]
name = "x"
dependencies = ["requests>=2"]

[dependency-groups]
dev = ["pytest"]

[tool.ruff]
line-length = 100

[tool.importlinter]
root_package = "x"
"""


def branch(
    after: str | None = BASE,
    paths: tuple[str, ...] = ("pyproject.toml",),
    messages: str = "Change things",
    before: str | None = BASE,
) -> Branch:
    return Branch(before, after, paths, messages)


@pytest.mark.parametrize(
    "after",
    [
        BASE.replace('["requests>=2"]', '["requests>=2", "httpx"]'),
        BASE.replace('dev = ["pytest"]', 'dev = ["pytest", "ruff"]'),
        BASE.replace('root_package = "x"', 'root_package = "y"'),
        BASE + '\n[project.optional-dependencies]\nfast = ["orjson"]\n',
    ],
)
def test_dependency_or_contract_change_without_reference_fails(after: str) -> None:
    [problem] = check(branch(after))

    assert "decision" in problem


@pytest.mark.parametrize(
    ("paths", "messages"),
    [
        (("pyproject.toml", "docs/decisions/0007-use-httpx.md"), "Add httpx"),
        (("pyproject.toml",), "Add httpx (ADR 0007)"),
        (("pyproject.toml",), "Add httpx\n\nSee docs/decisions/0007-use-httpx.md"),
    ],
)
def test_dependency_change_with_a_reference_passes(paths: tuple[str, ...], messages: str) -> None:
    after = BASE.replace('["requests>=2"]', '["requests>=2", "httpx"]')

    assert check(branch(after, paths, messages)) == ()


@pytest.mark.parametrize(
    "change",
    [
        branch(BASE.replace("line-length = 100", "line-length = 88")),
        branch(paths=("src/x.py", "uv.lock")),
        branch(None, (), before=None),
    ],
)
def test_unrelated_change_passes(change: Branch) -> None:
    assert check(change) == ()


@pytest.mark.parametrize(
    "path", ["requirements.txt", "requirements-dev.txt", "requirements/base.txt", ".importlinter"]
)
def test_changed_requirements_or_contract_file_needs_a_reference(path: str) -> None:
    assert check(branch(paths=(path,))) != ()


def test_new_or_removed_pyproject_compares_against_nothing() -> None:
    assert check(branch(before=None)) != ()
    assert check(branch(after=None)) != ()


def test_unreadable_pyproject_counts_as_changed() -> None:
    assert check(branch(after="[project")) != ()


def test_text_files_outside_requirements_need_no_reference() -> None:
    assert check(branch(paths=("docs/notes.txt", "tests/data.txt"))) == ()


def test_other_dotfiles_need_no_reference() -> None:
    assert check(branch(paths=(".gitignore",))) == ()


def test_a_markdown_file_outside_docs_decisions_is_no_reference() -> None:
    [problem] = check(branch(paths=("requirements.txt", "README.md")))

    assert problem.startswith("decision check: requirements.txt changed")


def test_pyproject_is_named_first_then_the_files_in_branch_order() -> None:
    """Kills the changed.insert(0, ...) to 1 and to -1 mutants."""
    after = BASE.replace('["requests>=2"]', '["requests>=2", "httpx"]')

    [problem] = check(branch(after, paths=("pyproject.toml", "requirements.txt", ".importlinter")))

    assert problem.startswith(
        "decision check: pyproject.toml (dependencies or import contracts), requirements.txt, "
        ".importlinter changed without a decision reference."
    )
