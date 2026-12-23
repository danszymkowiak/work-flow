import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import grimp
import pytest

from tests.integration.frontmatter import frontmatter
from work_flow.domain.runtime_stamp import stamp_warning
from work_flow.domain.stop_check import HANDOFF_LIMIT, handoff_verdict
from work_flow.domain.test_guard import REASONS_PATH
from work_flow.io.git import GitHandoff
from work_flow.io.process import find_bash, find_git

pytestmark = pytest.mark.integration

SKILLS = Path(__file__).resolve().parents[2] / "plugins/work-flow/skills"
VENDORED = ["brainstorming", "writing-plans", "test-driven-development", "executing-plans"]
MANUAL_ONLY = [
    "hello",
    "simplify",
    "mutants",
    "endlesstask",
    "inbox",
    "setup",
    "setup-typing",
    "tidyup",
    *VENDORED,
]
MODEL_INVOCABLE = ["write-task", "brainteam", "debrief", "memory-optimization", "import-graph", "python-standards"]


@pytest.mark.parametrize("skill", MANUAL_ONLY + MODEL_INVOCABLE)
def test_skill_name_matches_its_folder(skill: str) -> None:
    assert frontmatter(SKILLS / skill / "SKILL.md")["name"] == skill


@pytest.mark.parametrize("skill", MANUAL_ONLY)
def test_manual_only_skills_disable_model_invocation(skill: str) -> None:
    assert frontmatter(SKILLS / skill / "SKILL.md")["disable-model-invocation"] == "true"


@pytest.mark.parametrize("skill", MODEL_INVOCABLE)
def test_model_invocable_skills_do_not_disable_it(skill: str) -> None:
    assert "disable-model-invocation" not in frontmatter(SKILLS / skill / "SKILL.md")


def test_notice_records_the_upstream_commit_and_every_vendored_skill() -> None:
    notice = (SKILLS.parent / "NOTICE").read_text()

    assert "22f0b463e7a5e579904dd6211a520321035526f7" in notice
    assert all(f"skills/{skill}/" in notice for skill in VENDORED)
    assert "MIT License" in (SKILLS.parent / "LICENSE-superpowers").read_text()


def test_writing_plans_ties_plans_to_the_backlog_task_and_its_criteria() -> None:
    text = (SKILLS / "writing-plans" / "SKILL.md").read_text()

    assert "**Backlog task:**" in text
    assert "**Decision:**" in text
    assert "backlog task edit TASK-<n> --check-ac" in text


def test_brainteam_finds_its_files_without_a_personal_skills_path() -> None:
    folder = SKILLS / "brainteam"
    for name in ("SKILL.md", "contract.md"):
        text = (folder / name).read_text(encoding="utf-8")
        assert "~/.claude/skills" not in text, name
    assert "cp <skill dir>/contract.md <skill dir>/check.py <folder>/" in (folder / "SKILL.md").read_text(
        encoding="utf-8"
    )


def test_debrief_updates_before_it_adds_and_sets_the_bar() -> None:
    text = (SKILLS / "debrief" / "SKILL.md").read_text(encoding="utf-8")
    assert "MEMORY.md" in text
    assert "5 minutes" in text
    assert text.index("## 4. Check what memory already holds") < text.index("## 5. Write")


ASKS_OR_WAITS = re.compile(
    r"\b(?:ask|asks|asking)\s+(?:the\s+user|which|whether)|\b(?:wait|waits|waiting)\s+for\b",
    re.IGNORECASE,
)
NEGATION = re.compile(r"\b(?:not|never|no)\b", re.IGNORECASE)


def sentences(text: str) -> list[str]:
    return re.split(r"(?<=[.!?])\s+", " ".join(text.split()))


def asks_or_waits(text: str) -> list[str]:
    """Sentences that tell the skill to ask the user or wait, with no negation in them."""
    return [s for s in sentences(text) if ASKS_OR_WAITS.search(s) and not NEGATION.search(s)]


def states(text: str, phrase: str) -> bool:
    """Some sentence holds the phrase and no negation."""
    return any(phrase in s and not NEGATION.search(s) for s in sentences(text))


def debrief_section(heading: str) -> str:
    text = (SKILLS / "debrief" / "SKILL.md").read_text(encoding="utf-8")
    return " ".join(setup_section(text, heading).split())


def test_asks_or_waits_flags_only_unnegated_sentences() -> None:
    assert asks_or_waits("List them. Ask the user which to keep. Wait for the answer.") == [
        "Ask the user which to keep.",
        "Wait for the answer.",
    ]
    assert asks_or_waits("Do not ask the user which to keep, and never wait for a reply.") == []
    assert asks_or_waits("Use when the user asks to debrief.") == []


def test_debrief_records_its_lessons_without_asking() -> None:
    description = frontmatter(SKILLS / "debrief" / "SKILL.md")["description"]
    pick = debrief_section("3. Pick the lessons")

    assert asks_or_waits(description) == []
    assert asks_or_waits(pick) == []
    assert forbids(description, "asking")
    assert forbids(pick, "ask")
    assert "5 minutes or more" in pick
    assert "secrets of any kind" in pick


def test_debrief_never_deletes_a_memory_and_proposes_the_deletion() -> None:
    check = debrief_section("4. Check what memory already holds")

    assert forbids(check, "deletes a memory file")
    assert states(check, "proposed deletion")
    assert states(check, "old text")


def test_debrief_report_lists_every_touched_memory_with_its_undo() -> None:
    report = debrief_section("Report")

    for phrase in (
        "every memory file it touched",
        "one-line hook",
        "delete the file and its line from `MEMORY.md`",
        "old text and its new text",
        "restore the old text",
        "proposed deletion",
    ):
        assert states(report, phrase), phrase


def test_executing_plans_task_start_runs_from_the_plugin(tmp_path: Path) -> None:
    git, bash = shutil.which("git"), shutil.which("bash")
    assert git is not None
    assert bash is not None
    subprocess.run([git, "init", "-q", str(tmp_path)], check=True)  # noqa: S603 - fixed command in a test
    subprocess.run(  # noqa: S603 - fixed command in a test
        [
            git,
            "-C",
            str(tmp_path),
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@t",
            "commit",
            "-q",
            "--allow-empty",
            "-m",
            "start",
        ],
        check=True,
    )
    plan = tmp_path / "plan.md"
    plan.write_text("# Plan\n\n### Task 1: First\n\nDo it.\n", encoding="utf-8")
    script = SKILLS / "executing-plans" / "scripts" / "task-start"

    result = subprocess.run(  # noqa: S603 - fixed command in a test
        [bash, str(script), str(plan), "1"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert "brief: " in result.stdout
    assert "base: " in result.stdout


def test_mutants_documents_its_state_file_and_triage_outcomes() -> None:
    text = (SKILLS / "mutants" / "SKILL.md").read_text(encoding="utf-8")

    assert '"last_checked"' in text
    assert '"accepted"' in text
    assert '"reason"' in text
    assert "survivors.py accept" in text
    assert "backlog task create" in text
    assert "~/.claude/skills" not in text


def test_endlesstask_names_only_plugin_pieces_that_exist() -> None:
    text = (SKILLS / "endlesstask" / "SKILL.md").read_text(encoding="utf-8")
    plugin = SKILLS.parent
    named = set(re.findall(r"work-flow:([a-z-]+)", text))
    hooks = (plugin / "hooks" / "hooks.json").read_text(encoding="utf-8")

    assert {"reviewer", "write-task", "brainteam", "debrief", "mutants"} <= named
    for name in named:
        assert (SKILLS / name / "SKILL.md").is_file() or (plugin / "agents" / f"{name}.md").is_file()
    for hook in re.findall(r"`([a-z-]+)` \| hook", text):
        assert f"hook {hook}" in hooks, hook
    assert "~/.claude/skills" not in text


def test_endlesstask_hook_table_names_the_runtime_warning_and_what_the_run_does_with_it() -> None:
    text = (SKILLS / "endlesstask" / "SKILL.md").read_text(encoding="utf-8")
    row = next(line for line in text.splitlines() if line.startswith("| `session-start` | hook (SessionStart) |"))
    end = skill_step("endlesstask", "Report", 2)

    assert "`.claude/work-flow/lib` differs from the plugin's runtime" in row
    assert "stale copy" in row
    assert forbids(row, "refresh it")
    assert "the runtime warning from session start, with its refresh command;" in end


def test_endlesstask_keeps_the_inbox_rules() -> None:
    text = (SKILLS / "endlesstask" / "SKILL.md").read_text(encoding="utf-8")

    assert "Never AskUserQuestion, never wait for a reply." in text
    assert "Make the task wait on the inbox." in text
    assert "Pushing is an inbox question." in text


def test_setup_covers_new_and_existing_repos_on_github_and_bitbucket() -> None:
    text = (SKILLS / "setup" / "SKILL.md").read_text(encoding="utf-8")

    assert "~/.claude/skills" not in text
    assert "## New repository" in text
    assert "## Existing repository" in text
    assert "**GitHub:**" in text
    assert "**Bitbucket:**" in text
    assert "--integration-mode mcp" in text
    for plugin in ("pytest-testmon", "pytest-randomly"):
        assert plugin in setup_step("New repository", 4), plugin
    assert "pytest-xdist" not in setup_step("New repository", 4)


def test_setup_merges_the_timing_plugin_into_an_existing_conftest() -> None:
    merge = setup_step("Existing repository", 1)

    assert '`pytest_plugins = ["tests.timing"]`' in merge
    assert "`tests/conftest.py`" in merge


def test_python_standards_says_how_to_speed_up_slow_tests() -> None:
    text = (SKILLS / "python-standards" / "testing.md").read_text(encoding="utf-8")
    section = text.split("## Speeding up a slow test\n", 1)[1].split("\n## ", 1)[0]

    for remedy in ("--durations", "-X importtime", 'scope="session"', "importlib.import_module", "time.sleep"):
        assert remedy in section, remedy


def test_python_test_rules_live_in_python_standards_only() -> None:
    tdd = (SKILLS / "test-driven-development" / "SKILL.md").read_text(encoding="utf-8")
    testing = (SKILLS / "python-standards" / "testing.md").read_text(encoding="utf-8")

    assert "work-flow:python-standards" in tdd
    assert "xdist" not in tdd
    assert "pytest-randomly" in testing


def test_python_standards_names_only_semgrep_rules_and_settings_that_exist() -> None:
    skill = (SKILLS / "python-standards" / "SKILL.md").read_text(encoding="utf-8")
    template = (SKILLS / "setup" / "templates" / "pyproject.toml.tmpl").read_text(encoding="utf-8")

    for setting in ("disallow_any_explicit", "ignore-without-code", "ANN401", "PGH003", "TID251"):
        assert setting in skill, setting
        assert setting in template, setting
    assert (SKILLS / "setup" / "templates" / "semgrep" / "python-standards.yml").is_file()


def setup_section(text: str, heading: str) -> str:
    return text.split(f"## {heading}\n", 1)[1].split("\n## ", 1)[0]


def skill_step(skill: str, heading: str, number: int) -> str:
    text = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
    steps = setup_section(text, heading)
    return " ".join(steps.split(f"\n{number}. ", 1)[1].split(f"\n{number + 1}. ", 1)[0].split())


def setup_step(heading: str, number: int) -> str:
    return skill_step("setup", heading, number)


def says_sandbox_off(step: str, *commands: str) -> bool:
    """Each command is followed, in the same sentence, by an unnegated "sandbox off"."""
    for command in commands:
        after = step.split(command, 1)[1]
        sentence = re.split(r"\.\s", after, maxsplit=1)[0]
        if "sandbox off" not in sentence or re.search(r"\b(not|never|no need)\b", sentence):
            return False
    return True


def test_setup_names_the_runtime_warning_and_that_the_refresh_rewrites_the_stamp() -> None:
    text = (SKILLS / "setup" / "SKILL.md").read_text(encoding="utf-8")
    current = " ".join(setup_section(text, "Keeping the runtime current").split())

    words = "differs from the installed plugin's runtime"
    assert words in str(stamp_warning("old", "new", "refresh"))
    assert words in current
    assert "session start" in current
    assert "edited by hand" in current
    assert "`uv run --python <version> --no-project <skill dir>/scaffold.py runtime .`" in current
    assert "rewrites `.claude/work-flow/lib/STAMP`" in current
    assert "scaffold.py files" not in current


def test_setup_runs_scaffold_with_uv_not_the_system_python() -> None:
    text = (SKILLS / "setup" / "SKILL.md").read_text(encoding="utf-8")

    assert "python3 <skill dir>/scaffold.py" not in text
    runs = re.findall(r"`uv run --python [^`]*?<skill dir>/scaffold\.py", text)
    assert len(runs) >= 2, runs


def test_setup_names_the_steps_that_need_the_sandbox_off() -> None:
    hooks = setup_step("New repository", 6)
    verify = setup_step("New repository", 7)

    assert hooks.startswith("**Hooks:**")
    assert "pre-commit install" in hooks
    assert says_sandbox_off(hooks, "`make setup`")
    assert says_sandbox_off(verify, "`uv run pre-commit run --all-files`")
    assert not says_sandbox_off("Run `make check`; the sandbox off is not needed.", "`make check`")


def test_setup_writes_blocked_placeholders_outside_the_sandbox_and_stages_without_them() -> None:
    text = (SKILLS / "setup" / "SKILL.md").read_text(encoding="utf-8")
    scaffold = setup_step("New repository", 3)
    verify = setup_step("New repository", 7)

    assert "blocked by the sandbox" in scaffold
    assert "with the sandbox off" in scaffold
    assert "rerun the same command" in scaffold
    assert "git add -A" not in text
    assert "git add . ':!.mcp.json' ':!.claude/settings.json'" in verify


def test_setup_existing_repository_covers_readme_and_gitignore() -> None:
    existing = setup_section((SKILLS / "setup" / "SKILL.md").read_text(encoding="utf-8"), "Existing repository")
    readme = setup_step("Existing repository", 4)
    gitignore = setup_step("Existing repository", 5)

    assert "step 3 of the new repository" in existing.split("\n1. ", 1)[0]
    assert readme.startswith("**`README.md`:**")
    assert "stub" in readme
    assert "take the template's" in readme
    assert "merge" in readme
    assert gitignore.startswith("**`.gitignore`:**")
    assert "keep the repository's" in gitignore
    assert "`<skill dir>/templates/gitignore` it lacks" in gitignore


def test_setup_installs_cosmic_ray_with_the_dev_dependencies() -> None:
    dev = setup_step("New repository", 4)

    assert dev.startswith("**Dev dependencies,**")
    adds = re.findall(r"`uv add --dev ([^`]*)`", dev)
    assert len(adds) == 1, adds
    assert "cosmic-ray" in adds[0].split()


def test_mutants_adds_cosmic_ray_only_as_a_fallback() -> None:
    run = skill_step("mutants", "Steps", 3)

    assert run.startswith("**Run cosmic-ray.**")
    first = re.split(r"\.\s", run.removeprefix("**Run cosmic-ray.**"), maxsplit=1)[0]
    assert first.lstrip().startswith("Setup installs it as a dev dependency")
    assert "`uv run cosmic-ray --version` fails" in first
    assert "`uv add --dev cosmic-ray`" in first
    assert first.index("fails") < first.index("`uv add --dev cosmic-ray`")
    assert run.count("uv add") == 1


def test_mutants_runs_cosmic_ray_in_a_detached_worktree_outside_the_repository() -> None:
    run = skill_step("mutants", "Steps", 3)

    assert "outside the repository" in run
    assert "uncommitted edits are not checked" in run
    assert "literal folder `mktemp -d` printed" in run
    add = run.index("`git worktree add --detach <tmp>/wt HEAD`")
    assert run.index("`git rev-parse HEAD > <tmp>/commit`") < add
    assert run.index("`git status --porcelain > <tmp>/status-before`") < add
    sync = run.index("`cd <tmp>/wt && uv sync`")
    gate = run.index("`cd <tmp>/wt && uv run pytest -n 0 --testmon`")
    assert "stop" in run[gate:].split(". ", 1)[1].split(". ", 1)[0]
    init = run.index("`cd <tmp>/wt && uv run cosmic-ray init")
    exec_ = run.index("`cd <tmp>/wt && uv run cosmic-ray exec")
    dump = run.index("`cd <tmp>/wt && uv run cosmic-ray dump")
    remove = run.index("`git worktree remove --force <tmp>/wt`")
    assert add < sync < gate < init < exec_ < dump < remove
    runs = re.findall(r"`([^`]*uv run cosmic-ray (?:init|exec|dump)[^`]*)`", run)
    assert len(runs) >= 3, runs
    assert all(cmd.startswith("cd <tmp>/wt && ") for cmd in runs), runs
    for name in ("cosmic-ray.toml", "session.sqlite", "dump.jsonl"):
        assert f"<tmp>/{name}" in run
        assert f"<tmp>/wt/{name}" not in run
    assert "<tmp>/status-before" in run[remove:]
    assert "`git worktree list`" in run[remove:]


def test_mutants_runs_integration_tests_by_default_and_unit_only_as_an_option() -> None:
    run = skill_step("mutants", "Steps", 3)
    summary = skill_step("mutants", "Steps", 7)
    toml = run.split("```toml", 1)[1].split("```", 1)[0]
    before = run.split("**Resuming:**", 1)[0]
    init = before.index("`cd <tmp>/wt && uv run cosmic-ray init")
    gate = before.index("`cd <tmp>/wt && uv run pytest -n 0 --testmon`")

    assert 'test-command = "uv run pytest -x -q -n 0 --testmon-nocollect"' in toml
    assert "not integration" not in toml
    assert gate < init
    choice = before.index("**Unit tests only:**")
    assert choice < gate
    option = before[choice:gate]
    assert "slow" in option
    assert "add `-m 'not integration' --testmon-forceselect` to the baseline command and to `test-command`" in option
    assert re.search(r"limit `module-path` to [^.]*`domain` and `workflows`", option)
    assert "not checked (unit-only)" in option
    assert "not checked (unit-only)" in summary


def test_mutants_ties_the_timeout_to_the_measured_test_run() -> None:
    run = skill_step("mutants", "Steps", 3)
    before = run.split("**Resuming:**", 1)[0]
    gate = before.index("`cd <tmp>/wt && uv run pytest -n 0 --testmon`")
    toml = before.index("```toml")
    sentences = re.split(r"\.\s", before[gate:toml])
    timing = [s for s in sentences if "`timeout`" in s]

    assert "time out as killed" in before[gate:toml]
    assert len(timing) == 1, timing
    assert "three times" in timing[0]
    assert "never below 30" in timing[0]
    assert "unit-only option" in before[gate:toml].split(timing[0], 1)[1]


def test_mutants_runs_only_affected_tests_with_a_full_suite_fallback() -> None:
    before = skill_step("mutants", "Steps", 3).split("**Resuming:**", 1)[0]
    baseline = before.index("`cd <tmp>/wt && uv run pytest -n 0 --testmon`")
    fallback = before[before.index("**Without testmon:**") : before.index("**Unit tests only:**")]

    assert baseline < before.index("cosmic-ray init")
    assert '`cd <tmp>/wt && uv run python -c "import testmon"` fails' in fallback
    assert '`test-command = "uv run pytest -x -q"`' in fallback
    assert "leave `-n 0 --testmon` out of the baseline command" in fallback
    assert "never `--testmon` alone" in before
    assert "child process" in before


def test_mutants_keeps_the_baseline_and_the_mutant_runs_on_the_same_options() -> None:
    before = skill_step("mutants", "Steps", 3).split("**Resuming:**", 1)[0]
    limit = before.split("`-o unit_test_limit=60` added", 1)[1].split(". ", 1)[0]
    switch = before.split("take the unit-only option:", 1)[1].split(". ", 1)[0]

    assert "add the same option to `test-command`" in limit
    assert "delete `<tmp>/wt/.testmondata`" in switch
    assert "build the baseline again" in switch
    assert "take the time from that run" in switch


def test_mutants_checks_for_false_survivors_with_the_full_suite() -> None:
    triage = skill_step("mutants", "Steps", 5)
    false = triage[triage.index("**A false survivor**") : triage.index("**A real gap:**")]

    assert "its own git worktree" in skill_step("mutants", "Steps", 4)
    assert "only if the run used testmon or the unit-only option" in false
    assert "before you write a test or a task" in false
    assert states(false, "`uv run pytest -x -q`, passes on the unchanged code")
    assert states(false, "run the suite again and revert the change")
    assert "Do not accept it" in false
    assert "false survivors" in skill_step("mutants", "Steps", 7)


def test_mutants_says_how_to_resume_and_that_worktrees_need_the_sandbox_off() -> None:
    run = skill_step("mutants", "Steps", 3)

    assert says_sandbox_off(run, "`git worktree add", "`git worktree remove")
    resume = run.split("**Resuming:**", 1)[1]
    assert says_sandbox_off(resume, "`git worktree prune`", "`git worktree add")
    assert "fresh worktree" in resume
    assert "`git worktree add --detach <tmp>/wt $(cat <tmp>/commit)`" in resume
    assert "any other commit is invalid" in resume
    assert "same `<tmp>/session.sqlite`" in resume
    assert "`cd <tmp>/wt && uv run cosmic-ray exec" in resume
    assert "cosmic-ray init" not in resume


def endlesstask_section(heading: str) -> str:
    text = (SKILLS / "endlesstask" / "SKILL.md").read_text(encoding="utf-8")
    return " ".join(setup_section(text, heading).split())


def test_endlesstask_names_the_comment_command_with_its_fallback() -> None:
    ask = skill_step("endlesstask", "When a task is blocked", 2)
    inbox = endlesstask_section("The inbox task")

    assert "backlog task edit <inbox-id> --comment" in ask
    assert "--append-notes" in ask.split("--comment", 1)[1]
    assert "without `--comment`" in ask
    assert re.search(r"Questions go in as comments: `backlog task edit <inbox-id> --comment", inbox)
    assert re.search(r"\bThe user answers\b[^.]*`--comment`", inbox)


def test_endlesstask_skips_tasks_with_a_configurable_set_of_labels() -> None:
    text = (SKILLS / "endlesstask" / "SKILL.md").read_text(encoding="utf-8")
    first = " ".join(setup_section(text, "The loop").split("\n2. ", 1)[0].split())

    assert "`backlog task list --ready --sort priority --json`" in first
    assert "`.tasks[]`" in first
    assert "`labels`" in first
    assert re.search(r"\bLeave out every task whose `labels` hold any label of the skip set\b", first)
    assert "`inbox` and `owner` are always skipped" in first
    assert "`WORK_FLOW_SKIP_LABELS` adds labels to them" in first
    assert "`work-flow-recommendation`" in first
    assert 'echo "${WORK_FLOW_SKIP_LABELS:-}"' in first
    assert ".claude/settings.json" in first


def test_endlesstask_defers_a_later_answer_to_an_owner_task() -> None:
    blocked = endlesstask_section("When a task is blocked")
    deferred = blocked.split("**Answer: later.**", 1)[1]

    assert "-l owner" in deferred
    assert "--dep" in deferred
    assert "repoint the waiting task to the owner task" in deferred
    assert "`.task.dependencies`" in deferred
    assert "drop the inbox id" in deferred
    assert re.search(r"\bother dependencies\b[^.]*\binstead of the inbox\b", deferred)
    assert '`backlog task edit <id> --dep <other-ids>,<owner-id> -s "To Do"`' in deferred


def test_endlesstask_routes_a_later_answer_from_loop_step_2() -> None:
    take = skill_step("endlesstask", "The loop", 2)

    assert "Take the first remaining task, in the listed (priority) order." in take
    assert re.search(r"If the answer is that it waits until later, follow \*\*Answer: later\*\*", take)


def test_endlesstask_report_lists_open_owner_tasks() -> None:
    report = endlesstask_section("Report")

    assert "the open owner tasks, each with the task waiting on it;" in report


def test_endlesstask_report_records_the_debrief_lessons_without_an_inbox_question() -> None:
    debrief = skill_step("endlesstask", "Report", 1)
    end = skill_step("endlesstask", "Report", 2)

    assert "work-flow:debrief" in debrief
    assert states(debrief, "It records the lessons that pass its filter itself")
    assert forbids(debrief, "inbox")
    assert "record none" not in debrief
    assert "the debrief's report: the memory files it touched and the deletions it proposes;" in end


def test_python_standards_name_free_text_generation_and_its_remedy() -> None:
    text = (SKILLS / "python-standards" / "testing.md").read_text(encoding="utf-8")
    [rule] = [line for line in text.splitlines() if "`st.text()`" in line]

    assert "`st.sampled_from(...)`" in rule
    for tricky in ("empty", "spaces", "non-ASCII"):
        assert tricky in rule, tricky


def forbids(text: str, action: str) -> bool:
    """Some clause of the text puts the action under "do not" or "never"."""
    return re.search(rf"\b(?i:do not|never)\b[^.;:]*\b{re.escape(action)}\b", text) is not None


def endlesstask_brief() -> tuple[str, str, str]:
    work = skill_step("endlesstask", "The loop", 4)
    brief = work.split("The brief holds:", 1)[1].split("The subagent returns:", 1)[0]
    back = work.split("The subagent returns:", 1)[1]
    return work, brief, back


def test_endlesstask_hands_each_task_to_a_subagent_with_a_brief() -> None:
    work, brief, back = endlesstask_brief()

    assert re.search(r"\bHand the task to a subagent\b", work)
    assert "one at a time: tasks share the working tree" in work
    assert "standing brief file in the scratchpad" in work
    assert re.search(r"note its path in the run's first task's notes, and rewrite it if it is lost", work)
    assert "recent commits changed in the same files" in work
    for item in ("the task id", "CLAUDE.md", "`work-flow:test-driven-development`"):
        assert item in brief, item
    for action in (
        "commit",
        "push",
        "change the status",
        "check off criteria",
        "write the final summary",
        "edit other tasks",
        "weaken tests",
        "AskUserQuestion",
    ):
        assert forbids(brief, action), action
    assert "explain any test change" in brief
    assert "a question comes back as a blocked report" in brief
    assert re.search(r"conditions of \*\*When a task is blocked\*\*, not its numbered steps", brief)
    assert "leave the working tree as it is" in brief
    assert "inbox form" in brief
    for handed_back in ("reviewer", "--comment", "stash", "brainteam"):
        assert handed_back not in brief, handed_back
    assert "`STATUS: done | blocked`" in back
    assert "failed" not in back
    assert re.search(r"3 different approaches is blocked too, with a question", back)
    for item in (
        "the files changed and why",
        "each criterion with the command that shows it",
        "the check results",
        "tests changed, with reasons",
        "if blocked, the inbox question and what was tried",
        "work found outside the task",
    ):
        assert item in back, item


def test_endlesstask_keeps_review_check_off_done_and_commit_with_the_main_session() -> None:
    work, _, back = endlesstask_brief()
    verify = skill_step("endlesstask", "The loop", 5)
    done = skill_step("endlesstask", "The loop", 6)

    assert "Subagents cannot start agents" in work
    assert re.search(r"\breviewer[^.]*stay with this session", work)
    assert re.search(
        r"On a blocked report, this session follows \*\*When a task is blocked\*\* from its step 1",
        back,
    )
    assert re.search(r"Without an agent tool[^.]*\binline\b", work)
    assert "rerun the checks yourself" in verify
    assert re.search(r"`stop-check` hook does not gate a subagent[^.]*this rerun is the gate", verify)
    assert re.search(r"back to the same subagent \(`SendMessage`", verify)
    assert re.search(r"without `SendMessage`, start a new subagent with the findings and the diff", verify)
    assert "blocked reply goes to **When a task is blocked**" in verify
    assert re.search(r"After the fixes, rerun the checks and review again, once", verify)
    assert "`--check-ac <n>`" in verify
    assert done.startswith("This session, not the subagent:")
    assert "`-s Done`" in done
    assert "local commit" in done


STASH_SAVE = [
    'i="$(git rev-parse --absolute-git-dir)/wip-index"',
    'GIT_INDEX_FILE="$i" git read-tree HEAD',
    'GIT_INDEX_FILE="$i" git add -- <task paths>',
    't=$(GIT_INDEX_FILE="$i" git write-tree)',
    'test "$t" != "$(git rev-parse HEAD^{tree})"',
    'h=$(git commit-tree -p HEAD -p "$(git commit-tree -p HEAD -m index "$t")" -m "wip TASK-<n>" "$t")',
    'git stash store -m "wip TASK-<n>" "$h"',
]
STASH_CLEANUP = [
    "git restore --staged --worktree -- <tracked task paths>",
    "git rm -q -r -f --cached --ignore-unmatch -- <new task paths>",
    "git clean -q -f -d -- <new task paths>",
]


def endlesstask_stash_chain() -> str:
    save = skill_step("endlesstask", "When a task is blocked", 3)
    found = re.search(r"`(i=\"\$\(git rev-parse [^`]*)`", save)
    assert found is not None
    return found.group(1)


def test_endlesstask_stashes_only_the_task_paths_and_pops_the_stash_on_resume() -> None:
    save = skill_step("endlesstask", "When a task is blocked", 3)
    start = skill_step("endlesstask", "The loop", 3)
    text = (SKILLS / "endlesstask" / "SKILL.md").read_text(encoding="utf-8")

    assert "stash push" not in text
    status = save.index("`git status --short`")
    chain = save.index(endlesstask_stash_chain())
    assert status < chain
    assert re.search(r"tracked[^.]*and new ones", save[status:chain])
    assert "Other changes in the tree stay where they are" in save
    assert endlesstask_stash_chain().split(" && ") == STASH_SAVE + STASH_CLEANUP
    assert "the task's own paths" in save
    assert forbids(save, "every untracked file")
    assert forbids(save, "sandbox placeholder")
    assert re.search(r"If the notes name a stash[^.]*`git stash pop[^.]*before handing the task over", start)


def test_endlesstask_leaves_out_the_parts_whose_path_list_is_empty() -> None:
    save = skill_step("endlesstask", "When a task is blocked", 3)

    assert re.search(r"Leave out each part whose path list is empty", save)
    assert "the `git rm` and `git clean` with no new paths, the `git restore` with no tracked ones" in save
    assert "The `test` stops the call when there is nothing to save" in save


def test_endlesstask_reruns_only_the_cleanup_once_the_stash_is_stored() -> None:
    save = skill_step("endlesstask", "When a task is blocked", 3)

    count = save.index("Count the `wip TASK-<n>` entries in `git stash list`")
    assert count < save.index(endlesstask_stash_chain())
    assert re.search(
        r"Count the `wip TASK-<n>` entries again: one more than before means the stash is stored, "
        r"so rerun only the cleanup, not the store",
        save,
    )
    assert re.search(r"Otherwise rerun the whole call", save)
    assert "An older `wip TASK-<n>`" in save


def test_endlesstask_checks_the_stash_holds_exactly_the_task_paths() -> None:
    save = skill_step("endlesstask", "When a task is blocked", 3)

    assert re.search(
        r"check with `git stash show --name-only stash@\{0\}` that the stash holds exactly the task's paths", save
    )


def run_stash_chain(
    repo: Path, tracked: str = "tracked.txt", new: str = "newdir", parts: list[str] | None = None
) -> subprocess.CompletedProcess[str]:
    """Run the chain from SKILL.md (or some of its parts), leaving out a part whose path list is empty."""
    chosen = parts if parts is not None else endlesstask_stash_chain().split(" && ")
    kept = [
        part
        for part in chosen
        if not (("<tracked task paths>" in part and not tracked) or ("<new task paths>" in part and not new))
    ]
    chain = (
        " && ".join(kept)
        .replace("<n>", "1")
        .replace("<tracked task paths>", tracked)
        .replace("<new task paths>", new)
        .replace("<task paths>", f"{tracked} {new}".strip())
    )
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@t",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@t",
    }
    return subprocess.run(  # noqa: S603
        [find_bash(), "-c", chain],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]


def git(repo: Path, *args: str) -> str:
    done = subprocess.run(  # noqa: S603
        [*GIT, "-C", str(repo), *args], capture_output=True, text=True, check=True
    )
    return done.stdout


@pytest.fixture
def sha256_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    # The developer's own git config (signing, hooks) must not decide this.
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "--object-format=sha256")
    (repo / "tracked.txt").write_text("one\n")
    (repo / "other.txt").write_text("o\n")
    git(repo, "add", "tracked.txt", "other.txt")
    git(repo, "commit", "-q", "-m", "base")
    (repo / ".placeholder").write_text("")
    return repo


def stash_list(repo: Path) -> str:
    return git(repo, "stash", "list")


def write_task_work(repo: Path) -> None:
    (repo / "tracked.txt").write_text("one\ntwo\n")
    (repo / "newdir").mkdir()
    (repo / "newdir" / "new.py").write_text("new\n")


def test_endlesstask_stash_chain_saves_the_task_and_leaves_other_files(sha256_repo: Path) -> None:
    write_task_work(sha256_repo)

    assert run_stash_chain(sha256_repo).returncode == 0
    assert "wip TASK-1" in stash_list(sha256_repo)
    assert (sha256_repo / "tracked.txt").read_text() == "one\n"
    assert not (sha256_repo / "newdir").exists()
    assert (sha256_repo / ".placeholder").exists()
    assert git(sha256_repo, "status", "--short") == "?? .placeholder\n"


def test_endlesstask_stash_chain_leaves_an_unrelated_change_and_pops_beside_it(sha256_repo: Path) -> None:
    write_task_work(sha256_repo)
    (sha256_repo / "other.txt").write_text("o\nx\n")

    assert run_stash_chain(sha256_repo).returncode == 0
    assert (sha256_repo / "other.txt").read_text() == "o\nx\n"
    assert git(sha256_repo, "status", "--short") == " M other.txt\n?? .placeholder\n"
    assert "other.txt" not in git(sha256_repo, "stash", "show", "--name-only", "stash@{0}")

    git(sha256_repo, "stash", "pop", "stash@{0}")  # the resume in loop step 3

    assert (sha256_repo / "tracked.txt").read_text() == "one\ntwo\n"
    assert (sha256_repo / "newdir" / "new.py").read_text() == "new\n"
    assert (sha256_repo / "other.txt").read_text() == "o\nx\n"
    assert stash_list(sha256_repo) == ""


def test_endlesstask_stash_chain_saves_a_task_with_only_new_files(sha256_repo: Path) -> None:
    (sha256_repo / "newdir").mkdir()
    (sha256_repo / "newdir" / "new.py").write_text("new\n")

    assert run_stash_chain(sha256_repo, tracked="").returncode == 0
    assert "wip TASK-1" in stash_list(sha256_repo)
    assert not (sha256_repo / "newdir").exists()
    git(sha256_repo, "stash", "pop")
    assert (sha256_repo / "newdir" / "new.py").read_text() == "new\n"


def test_endlesstask_stash_chain_saves_a_task_with_only_tracked_edits(sha256_repo: Path) -> None:
    (sha256_repo / "tracked.txt").write_text("one\ntwo\n")

    assert run_stash_chain(sha256_repo, new="").returncode == 0
    assert "wip TASK-1" in stash_list(sha256_repo)
    assert (sha256_repo / "tracked.txt").read_text() == "one\n"
    git(sha256_repo, "stash", "pop")
    assert (sha256_repo / "tracked.txt").read_text() == "one\ntwo\n"


def test_endlesstask_stash_chain_keeps_the_work_when_the_save_stops(sha256_repo: Path) -> None:
    write_task_work(sha256_repo)

    before = git(sha256_repo, "status", "--short")

    done = run_stash_chain(sha256_repo, tracked="tracked.txt missing.txt")  # a wrong path stops the save

    assert done.returncode != 0
    assert stash_list(sha256_repo) == ""
    assert git(sha256_repo, "status", "--short") == before  # nothing staged in the real index
    assert (sha256_repo / "tracked.txt").read_text() == "one\ntwo\n"
    assert (sha256_repo / "newdir" / "new.py").exists()


def test_endlesstask_stash_chain_stores_nothing_when_there_is_nothing_to_save(sha256_repo: Path) -> None:
    before = git(sha256_repo, "status", "--short")

    done = run_stash_chain(sha256_repo, new="")  # tracked.txt is unchanged

    assert (done.returncode, done.stderr) == (1, "")  # the empty-stash guard stopped it
    assert stash_list(sha256_repo) == ""
    assert git(sha256_repo, "status", "--short") == before


def test_endlesstask_stash_chain_keeps_a_staged_unrelated_change_staged(sha256_repo: Path) -> None:
    write_task_work(sha256_repo)
    (sha256_repo / "other.txt").write_text("o\nx\n")
    git(sha256_repo, "add", "--", "other.txt")

    assert run_stash_chain(sha256_repo).returncode == 0
    assert git(sha256_repo, "diff", "--cached", "--name-only") == "other.txt\n"
    assert git(sha256_repo, "status", "--short") == "M  other.txt\n?? .placeholder\n"

    git(sha256_repo, "stash", "pop", "stash@{0}")

    assert git(sha256_repo, "status", "--short") == "A  newdir/new.py\nM  other.txt\n M tracked.txt\n?? .placeholder\n"


def test_endlesstask_stash_chain_saves_a_deleted_tracked_path(sha256_repo: Path) -> None:
    (sha256_repo / "tracked.txt").unlink()

    assert run_stash_chain(sha256_repo, new="").returncode == 0
    assert (sha256_repo / "tracked.txt").read_text() == "one\n"
    assert git(sha256_repo, "stash", "show", "--name-only", "stash@{0}") == "tracked.txt\n"

    git(sha256_repo, "stash", "pop", "stash@{0}")

    assert not (sha256_repo / "tracked.txt").exists()
    assert git(sha256_repo, "status", "--short") == " D tracked.txt\n?? .placeholder\n"


def test_endlesstask_stash_chain_rerun_of_the_cleanup_stores_no_second_stash(sha256_repo: Path) -> None:
    write_task_work(sha256_repo)
    assert run_stash_chain(sha256_repo, parts=STASH_SAVE).returncode == 0  # the call stopped after the store

    assert run_stash_chain(sha256_repo, parts=STASH_CLEANUP).returncode == 0
    assert run_stash_chain(sha256_repo, parts=STASH_CLEANUP).returncode == 0  # and again: no harm

    assert stash_list(sha256_repo).count("wip TASK-1") == 1
    assert git(sha256_repo, "status", "--short") == "?? .placeholder\n"


def resume_command(fragment: str) -> str:
    """The command in loop step 3 (the resume) that holds `fragment`, with the stash at <k> = 0."""
    commands: list[str] = re.findall(r"`([^`]*)`", skill_step("endlesstask", "The loop", 3))
    found = [command for command in commands if fragment in command]
    assert len(found) == 1, found
    return found[0].replace("<k>", "0")


def bash(repo: Path, command: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603
        [find_bash(), "-c", command],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )


def run_resume(repo: Path) -> tuple[str, int, str]:
    """Resume as loop step 3 says: check the stash's paths, pop, and after a stopped pop list the conflicts and restore.

    Returns the paths the check printed, the pop's exit code (-1 when it did not pop) and the conflicting files.
    """
    dirty = bash(repo, resume_command("git status --porcelain")).stdout
    if dirty:
        return dirty, -1, ""
    popped = bash(repo, resume_command("git stash pop"))
    if popped.returncode == 0:
        return "", 0, ""
    conflicts = git(repo, *resume_command("--diff-filter=U").split()[1:])
    restored = bash(repo, resume_command("git restore"))
    assert restored.returncode == 0, restored.stderr
    return "", popped.returncode, conflicts


def stash_then_commit_over_it(repo: Path, tracked: str = "tracked.txt") -> None:
    """Block a task (stash its work), then a later task commits a change to the same file."""
    write_task_work(repo)
    assert run_stash_chain(repo, tracked=tracked).returncode == 0
    (repo / "tracked.txt").write_text("one\nlater\n")
    git(repo, "commit", "-q", "-a", "-m", "later")


def test_endlesstask_resume_whose_pop_conflicts_keeps_the_stash_and_restores_the_tree(sha256_repo: Path) -> None:
    stash_then_commit_over_it(sha256_repo)
    (sha256_repo / "other.txt").write_text("o\nx\n")  # an unrelated change
    git(sha256_repo, "add", "--", "other.txt")
    (sha256_repo / "untracked.txt").write_text("u\n")
    before = git(sha256_repo, "status", "--short")

    assert run_resume(sha256_repo) == ("", 1, "tracked.txt\n")
    assert "wip TASK-1" in stash_list(sha256_repo)
    assert git(sha256_repo, "status", "--short") == before
    assert (sha256_repo / "tracked.txt").read_text() == "one\nlater\n"
    assert not (sha256_repo / "newdir").exists()
    assert (sha256_repo / "other.txt").read_text() == "o\nx\n"
    assert (sha256_repo / "untracked.txt").read_text() == "u\n"


def test_endlesstask_resume_with_a_change_in_a_stash_path_blocks_without_popping(sha256_repo: Path) -> None:
    (sha256_repo / "multi.txt").write_text("1\n2\n3\n")
    git(sha256_repo, "add", "--", "multi.txt")
    git(sha256_repo, "commit", "-q", "-m", "multi")
    (sha256_repo / "multi.txt").write_text("1x\n2\n3\n")  # the task's change
    stash_then_commit_over_it(sha256_repo, tracked="tracked.txt multi.txt")
    (sha256_repo / "multi.txt").write_text("1\n2\n3y\n")  # a staged user change that would merge cleanly
    git(sha256_repo, "add", "--", "multi.txt")
    before = git(sha256_repo, "status", "--short")

    assert run_resume(sha256_repo) == ("M  multi.txt\n", -1, "")
    assert "wip TASK-1" in stash_list(sha256_repo)
    assert git(sha256_repo, "status", "--short") == before
    assert (sha256_repo / "multi.txt").read_text() == "1\n2\n3y\n"


def test_endlesstask_resume_with_an_untracked_file_in_the_way_blocks_without_popping(sha256_repo: Path) -> None:
    stash_then_commit_over_it(sha256_repo)
    (sha256_repo / "newdir").mkdir()
    (sha256_repo / "newdir" / "new.py").write_text("mine\n")

    assert run_resume(sha256_repo) == ("?? newdir/new.py\n", -1, "")
    assert (sha256_repo / "newdir" / "new.py").read_text() == "mine\n"
    assert "wip TASK-1" in stash_list(sha256_repo)


def test_endlesstask_resume_restores_when_the_later_commit_also_deleted_a_stashed_deletion(sha256_repo: Path) -> None:
    (sha256_repo / "other.txt").unlink()  # the task deletes other.txt
    stash_then_commit_over_it(sha256_repo, tracked="tracked.txt other.txt")
    git(sha256_repo, "rm", "-q", "--", "other.txt")
    git(sha256_repo, "commit", "-q", "-m", "delete")
    before = git(sha256_repo, "status", "--short")

    assert run_resume(sha256_repo) == ("", 1, "tracked.txt\n")
    assert "wip TASK-1" in stash_list(sha256_repo)
    assert git(sha256_repo, "status", "--short") == before
    assert (sha256_repo / "tracked.txt").read_text() == "one\nlater\n"


def test_endlesstask_resume_whose_pop_stops_blocks_the_task_naming_the_conflicting_files() -> None:
    start = skill_step("endlesstask", "The loop", 3)

    check = start.index("git status --porcelain")
    pop = start.index("Pop.")
    assert check < pop
    assert re.search(r"If it prints paths, do not pop", start)
    assert re.search(r"A pop that stops keeps the stash", start)
    assert re.search(
        r"follows \*\*When a task is blocked\*\* with a question naming the conflicting files[^.]*skips its step 3",
        start,
    )


def test_endlesstask_commits_in_its_own_call_then_checks_each_closed_task() -> None:
    done = skill_step("endlesstask", "The loop", 6)

    close = done.index("`-s Done`")
    commit = done.index("a local commit")
    view = done.index("`backlog task view`")
    assert close < commit < view
    assert re.search(r"a local commit[^.]*in a Bash call of its own", done)
    assert "separate from the backlog edits" in done
    assert re.search(r"`backlog task view`[^.]*each task it closed is Done", done)
    blocked = done[view:]
    assert re.search(r"If a hook blocks the commit, set the task back to `In Progress`", blocked)


def test_endlesstask_turns_findings_left_after_the_second_review_into_tasks() -> None:
    verify = skill_step("endlesstask", "The loop", 5)
    end = skill_step("endlesstask", "Report", 2)

    assert re.search(
        r"Findings still standing after the second review become tasks through "
        r"`work-flow:write-task`[^.]*listed in the \*\*Report\*\*",
        verify,
    )
    assert forbids(verify, "fix them in a third round")
    assert "the review findings left standing, each with its new task;" in end


def test_endlesstask_question_lists_every_committed_test_the_change_breaks() -> None:
    _, brief, _ = endlesstask_brief()
    ask = skill_step("endlesstask", "When a task is blocked", 2)

    for text in (brief, ask):
        assert re.search(
            r"list every committed test the proposed change breaks or changes, so one answer "
            r"covers them all",
            text,
        )


def inbox_step(number: int) -> str:
    return skill_step("inbox", "Steps", number)


def endlesstask_question_form() -> str:
    ask = skill_step("endlesstask", "When a task is blocked", 2)
    found = re.search(r'--comment "(TASK-<n>: [^"]*)"', ask)
    assert found is not None
    return found.group(1)


def endlesstask_later_dep() -> str:
    deferred = endlesstask_section("When a task is blocked").split("**Answer: later.**", 1)[1]
    found = re.search(r"`backlog task edit <id> --dep [^`]*`", deferred)
    assert found is not None
    return found.group(0)


def test_inbox_reads_questions_in_the_endlesstask_form_and_answers_in_any_form() -> None:
    sort = inbox_step(2)

    assert sort.startswith("**Sort the comments.**")
    assert f"`{endlesstask_question_form()}`" in sort
    assert states(sort, "Any later comment that names `TASK-<n>` and asks nothing itself counts as its answer")
    assert "`Answer to TASK-<n>: <answer>`" in sort
    assert "`Answer to TASK-<n> (<short question>): <answer>`" in sort
    assert "more than one question" in sort
    other = [s for s in sentences(sort) if "neither asks nor answers" in s]
    assert len(other) == 1, other
    for action in ("asked about", "holds the inbox open"):
        assert forbids(other[0], action), action
    assert "is listed once" in other[0]
    assert "FYI" not in (SKILLS / "inbox" / "SKILL.md").read_text(encoding="utf-8")


def test_inbox_asks_one_question_per_call_after_context_implications_and_recommendation() -> None:
    ask = inbox_step(3)

    assert ask.startswith("**Take the open questions one at a time,**")
    context = ask.index("**Context:**")
    implications = ask.index("**Implications:**")
    recommendation = ask.index("**Recommendation:**")
    call = ask.index("**Ask:**")
    assert context < implications < recommendation < call
    assert "the blocked task" in ask[context:implications]
    assert "what was done" in ask[context:implications]
    assert "each option" in ask[implications:recommendation]
    asking = ask[call:]
    assert asks_or_waits(asking)
    assert states(asking, "one AskUserQuestion call with exactly one question")
    assert forbids(asking, "put two questions in one call")
    choices = [s for s in sentences(asking) if "The choices are" in s]
    assert len(choices) == 1, choices
    assert "**Later**" in choices[0]
    assert "`(Recommended)`" in choices[0]


def test_inbox_records_each_answer_with_the_endlesstask_comment_command() -> None:
    record = inbox_step(4)
    endlesstask = skill_step("endlesstask", "When a task is blocked", 2)

    assert record.startswith("**Record the answer**")
    assert "backlog task edit <inbox-id> --comment" in endlesstask
    assert '`backlog task edit <inbox-id> --comment "Answer to TASK-<n>: <answer>"`' in record
    assert "--append-notes" in record.split("--comment", 1)[1]
    assert states(record, "before the next question")
    assert states(record, "A **Later** answer is recorded by step 5 only")


def test_inbox_hands_a_later_answer_to_the_endlesstask_owner_flow() -> None:
    later = inbox_step(5)

    assert later.startswith("**A Later answer**")
    assert "**Answer: later**" in later
    ask_first = later.index("AskUserQuestion")
    create = later.index("-l owner")
    assert ask_first < create
    assert "what the user will do" in later[:create]
    assert "`.task.dependencies`" in later
    assert "drop the inbox id" in later
    assert endlesstask_later_dep() in later
    assert "`Answer to TASK-<n>: later, waits on TASK-<owner>.`" in later
    assert len(re.findall(r"--comment", later)) == 1


def test_endlesstask_works_a_task_already_deferred_once_instead_of_deferring_it_again() -> None:
    take = skill_step("endlesstask", "The loop", 2)
    later = inbox_step(5)

    marker = "`waits on TASK-<owner>`"
    assert marker in take
    assert "waits on TASK-<owner>" in later
    after = take.split(marker, 1)[1].split(". ", 1)[0]
    assert "go-ahead" in after
    assert "the task is worked" in after
    deferred = endlesstask_section("When a task is blocked").split("**Answer: later.**", 1)[1]
    assert '--append-notes "Deferred: waits on TASK-<owner>"' in deferred


def test_endlesstask_points_the_user_at_the_inbox_skill() -> None:
    inbox = endlesstask_section("The inbox task")
    end = skill_step("endlesstask", "Report", 2)

    assert "`/work-flow:inbox`" in inbox
    assert "one line on answering: run `/work-flow:inbox`" in end


def test_inbox_checks_the_waiting_tasks_before_it_marks_the_inbox_done() -> None:
    close = inbox_step(6)

    assert close.startswith("**Close the inbox.**")
    dependents = close.index("Dependents")
    done = close.index("`backlog task edit <inbox-id> -s Done`")
    assert dependents < done
    assert "no question in the inbox" in close[:done]
    assert re.search(r"\bask the user\b[^.]*\beach\b", close[:done], re.IGNORECASE)
    assert forbids(close, "mark it Done over them")
    assert states(close, "every question has an answer")
    assert states(close, "every task waiting on it becomes ready for the next endlesstask run")
    assert forbids(close, "mark it Done")


def tidyup_step(number: int) -> str:
    return skill_step("tidyup", "Steps", number)


def test_tidyup_covers_each_area_in_order_and_ends_with_mutants() -> None:
    steps = setup_section((SKILLS / "tidyup" / "SKILL.md").read_text(encoding="utf-8"), "Steps")
    leads = re.findall(r"^\d+\. (\*\*[^*]+\*\*)", steps, re.MULTILINE)

    assert leads == [
        "**Main branch.**",
        "**Stray files.**",
        "**Merged branches.**",
        "**Stale worktrees.**",
        "**Confirm.**",
        "**Remove.**",
        "**Backlog.**",
        "**Mutants.**",
    ]
    assert "`git ls-files --others --exclude-standard`" in tidyup_step(2)
    assert "`git branch --merged <main>`" in tidyup_step(3)
    assert "`git worktree list --porcelain`" in tidyup_step(4)
    mutants = tidyup_step(8)
    assert "work-flow:mutants" in mutants
    assert "`skills/mutants/`" in mutants
    assert states(mutants, "read its SKILL.md")
    assert "cannot invoke it" in mutants


def test_tidyup_leaves_nested_worktrees_and_repositories_out_of_the_stray_files() -> None:
    stray = tidyup_step(2)

    assert re.search(r"every path at or under a worktree path from `git worktree list", stray)
    assert re.search(r"every path at or under a folder holding its own `\.git`", stray)
    assert "`rm -r <path>` only for a directory the user said yes to by itself" in tidyup_step(6)


def test_tidyup_defaults_stray_files_to_leave_and_never_deletes_secrets() -> None:
    stray = tidyup_step(2)
    confirm = tidyup_step(5)

    assert "delete, ignore or leave" in stray
    assert states(stray, "**leave** is the default")
    assert "Deleting cannot be undone" in stray
    assert "size and age" in stray
    secret = next(s for s in sentences(stray) if "`.env*`" in s)
    for pattern in ("`*.pem`", "`*.key`", "`*credential*`", "`*secret*`"):
        assert pattern in secret, pattern
    assert forbids(secret, "delete")
    assert "deleting cannot be undone" in confirm
    assert "each question in its own call" in confirm
    assert "the stray files: which to delete" in confirm


def test_tidyup_ignores_local_files_in_the_clone_and_tool_output_in_gitignore() -> None:
    remove = tidyup_step(6)

    assert re.search(r"`\.git/info/exclude` when only this clone has it", remove)
    assert re.search(r"`\.gitignore` only when it is tool output every clone produces", remove)


def test_tidyup_counts_ignored_files_other_than_caches_as_worktree_changes() -> None:
    worktrees = tidyup_step(4)

    assert "`git -C <path> status --porcelain --ignored`" in worktrees
    lost = next(s for s in sentences(worktrees) if "Any other ignored file" in s)
    assert "would be lost" in lost
    assert "counts as one with changes" in lost


def test_tidyup_prunes_only_after_a_dry_run_lists_only_the_approved_paths() -> None:
    remove = tidyup_step(6)
    worktrees = tidyup_step(4)

    assert remove.index("`git worktree prune --dry-run`") < remove.index("`git worktree prune`")
    assert "lists the approved paths and nothing else" in remove
    assert "for each approved path only" in remove
    assert states(worktrees, "A detached worktree is kept, and so is a locked one, even when")
    assert "kept even when its folder is gone" in remove


def test_tidyup_brings_the_backlog_up_to_date_from_the_open_tasks_only() -> None:
    backlog = tidyup_step(7)

    assert "`backlog task list --exclude-status Done --plain`" in backlog
    assert forbids(backlog, "archived")
    assert "overlapping" in backlog
    assert "A commit subject alone is not evidence." in backlog
    yes = backlog.index("wait for the user's yes before any of them")
    check = backlog.index('`backlog task edit <id> --check-ac <n> --append-notes "AC #<n>: <evidence>"`')
    close = re.search(r"`backlog task edit <id> --final-summary [^`]*-s Done`", backlog)
    assert close is not None
    assert yes < check
    assert yes < close.start()
    assert states(backlog, "List the check-offs, each with its evidence")


def test_tidyup_never_removes_a_worktree_a_mutants_run_is_using() -> None:
    worktrees = tidyup_step(4)
    mutants = skill_step("mutants", "Steps", 3)

    assert "`git worktree add --detach <tmp>/wt HEAD`" in mutants
    assert "`<tmp>/wt`" in worktrees
    assert forbids(worktrees, "propose a detached worktree")


def test_tidyup_lists_every_removal_and_waits_for_the_yes() -> None:
    confirm = tidyup_step(5)
    remove = tidyup_step(6)

    assert states(confirm, "every removal")
    assert asks_or_waits(confirm)
    assert forbids(remove, "remove anything the user did not say yes to")
    assert asks_or_waits(tidyup_step(2)) == []
    assert asks_or_waits(tidyup_step(3)) == []
    assert asks_or_waits(tidyup_step(4)) == []


def test_tidyup_asks_about_each_unmerged_branch_and_changed_worktree_on_its_own() -> None:
    branches = tidyup_step(3)
    confirm = tidyup_step(5)

    assert "AskUserQuestion, each question in its own call" in confirm
    assert "each unmerged branch, one call per branch" in confirm
    assert "each worktree with changes, one call per worktree" in confirm
    gone = next(s for s in sentences(branches) if "`[gone]`" in s)
    assert "list it apart, as unmerged" in gone
    assert "Leave out `<main>`, the current branch and every branch an open task mentions" in (branches)


def test_tidyup_keeps_unmerged_work_without_an_explicit_yes() -> None:
    branches = tidyup_step(3)
    worktrees = tidyup_step(4)
    remove = tidyup_step(6)

    assert forbids(branches, "unmerged branch")
    assert forbids(worktrees, "worktree with changes")
    assert "`git branch -d <branch>`" in remove
    for forced in ("`git branch -D <branch>`", "`git worktree remove --force <path>`"):
        found = [s for s in sentences(remove) if forced in s]
        assert found, forced
        assert all(re.search(r"\bonly\b", s) and not NEGATION.search(s) for s in found), found
        assert any("explicit yes" in s for s in found), forced
    refuses = next(s for s in sentences(remove) if "If `-d` refuses" in s)
    assert "keep the branch" in refuses
    assert forbids(refuses, "fall back")
    assert says_sandbox_off(remove, "`git worktree remove <path>`", "`git worktree prune`")


def test_endlesstask_says_how_to_give_the_test_guard_a_reason() -> None:
    rules = endlesstask_section("Rules for the whole run")
    row = rules.split("| The test guard flags", 1)[1].split("| Push |", 1)[0]

    assert f"`{REASONS_PATH}`" in row
    assert "`<key> <reason>`" in row


def write_task_kept_test_check() -> str:
    text = (SKILLS / "write-task" / "SKILL.md").read_text(encoding="utf-8")
    refuse = " ".join(setup_section(text, "2. Refuse criteria that cannot be run").split())
    found = [s for s in sentences(refuse) if "unchanged" in s]
    assert found, "step 2 says nothing about a committed test kept unchanged"
    return refuse


def test_write_task_checks_criteria_against_a_committed_test_they_keep_unchanged() -> None:
    refuse = write_task_kept_test_check()
    kept = refuse.split("unchanged", 1)[1]

    assert states(refuse, "a criterion keeps a committed test unchanged")
    assert states(kept, "read that test")
    assert states(kept, "compare its assertions with the other criteria")
    assert states(kept, "before creating the task")
    assert "Do not create the task with it." in kept
    assert forbids(kept, "in the working tree")


def test_write_task_asks_about_a_contradiction_in_its_one_question_naming_the_assertion() -> None:
    refuse = write_task_kept_test_check()
    ask = [s for s in sentences(refuse) if s.startswith("Ask once")]

    assert len(ask) == 1, ask
    assert "unclear criteria" in ask[0]
    assert "contradiction" in ask[0]
    assert "naming the conflicting assertion" in ask[0]
    assert refuse.index("unchanged") < refuse.index(ask[0])


def test_endlesstask_never_runs_mutation_testing_even_when_a_task_asks_for_it() -> None:
    rules = endlesstask_section("Rules for the whole run")
    row = rules.split("| Mutation testing |", 1)[1].split("\n", 1)[0]

    assert "Never run it: not `/work-flow:mutants`, not cosmic-ray, not `/work-flow:tidyup`" in row
    assert "even when a task asks for it" in row
    assert "Only the user runs it" in row


def test_endlesstask_brief_forbids_mutation_testing() -> None:
    _, brief, _ = endlesstask_brief()

    assert "never run mutation testing (`/work-flow:mutants`, cosmic-ray, `/work-flow:tidyup`)" in brief
    assert "even when a criterion asks for it" in brief


def test_endlesstask_hands_mutation_runs_to_owner_tasks() -> None:
    take = skill_step("endlesstask", "The loop", 2)
    mutation = take.split("Mutation testing is the user's to run", 1)[1]
    back, rest = mutation.split("Otherwise,", 1)

    assert "waits on TASK-<owner>" not in mutation
    assert states(back, "`Mutation run: TASK-<owner>` has come back from that run")
    assert states(back, "the owner task being Done means the user ran it and triaged every survivor")
    assert states(back, "Check off the criteria the owner task lists, citing it, then go to step 6")
    assert states(rest, "a task whose work is a mutation run or a tidyup is for the user")
    assert states(rest, "`backlog task edit <id> --add-label owner`, then go to 1")
    assert states(rest, "leave that criterion unchecked; step 6 hands it to the user")


def test_endlesstask_step_6_hands_mutation_criteria_to_an_owner_task_before_closing() -> None:
    done = skill_step("endlesstask", "The loop", 6)
    handoff, close = done.split("Otherwise: ", 1)

    assert handoff.startswith("This session, not the subagent: when a criterion is left for a mutation run (step 2)")
    assert "`--final-summary`" in close
    assert "skip `--final-summary` and `-s Done`, and commit the work" in handoff
    assert states(handoff, "create one owner task for all such criteria of the task")
    assert '`backlog task create "Run /work-flow:mutants for TASK-<n>" -l owner`' in handoff
    assert states(handoff, "asks the user to triage every survivor before marking it Done")
    assert states(handoff, "Make the task wait on it as in **Answer: later**")
    assert "`Mutation run: TASK-<owner>`" in handoff
    assert states(handoff, "commit those backlog edits")


GRAPH = SKILLS / "import-graph" / "graph.py"


def run_graph(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603
        [sys.executable, str(GRAPH), *args], cwd=repo, capture_output=True, text=True, check=False
    )


@pytest.fixture(params=["src", "."])
def shop(tmp_path: Path, request: pytest.FixtureRequest) -> Path:
    """cli -> service -> domain.price, in a src or a flat layout, not installed anywhere."""
    package = tmp_path / str(request.param) / "shop_fixture"
    (package / "domain").mkdir(parents=True)
    for name, body in {
        "__init__.py": "",
        "domain/__init__.py": "",
        "domain/price.py": "",
        "service.py": "from shop_fixture.domain import price\n",
        "cli.py": "from shop_fixture import service\nraise RuntimeError('imported')\n",
    }.items():
        (package / name).write_text(body, encoding="utf-8")
    return tmp_path


def test_import_graph_lists_what_a_module_imports_and_what_reaches_it(shop: Path) -> None:
    result = run_graph(shop, "shop_fixture", "shop_fixture.service")

    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [
        "shop_fixture.service (inside shop_fixture only)",
        "  imports: shop_fixture.domain.price",
        "  imported by: shop_fixture.cli",
        "  affected by a change: shop_fixture.cli",
    ]


def test_import_graph_treats_a_package_as_all_its_modules(shop: Path) -> None:
    result = run_graph(shop, "shop_fixture", "shop_fixture.domain")

    assert result.stdout.splitlines() == [
        "shop_fixture.domain (inside shop_fixture only)",
        "  imports: none",
        "  imported by: shop_fixture.service",
        "  affected by a change: shop_fixture.cli, shop_fixture.service",
    ]


def test_import_graph_without_a_module_shows_the_top_level_dependencies(shop: Path) -> None:
    result = run_graph(shop, "shop_fixture")

    assert result.stdout.splitlines() == [
        "shop_fixture.cli -> shop_fixture.service",
        "shop_fixture.domain -> none",
        "shop_fixture.service -> shop_fixture.domain",
    ]


def test_import_graph_leaves_no_files_in_the_repo(shop: Path) -> None:
    before = sorted(shop.rglob("*"))

    assert run_graph(shop, "shop_fixture").returncode == 0
    assert sorted(shop.rglob("*")) == before


def test_import_graph_names_a_module_that_does_not_exist(shop: Path) -> None:
    result = run_graph(shop, "shop_fixture", "shop_fixture.nope")

    assert result.returncode != 0
    assert "no module shop_fixture.nope in shop_fixture" in result.stderr


def test_write_task_reads_the_import_graph_before_it_sizes_the_task() -> None:
    text = (SKILLS / "write-task" / "SKILL.md").read_text(encoding="utf-8")
    gather = " ".join(setup_section(text, "1. Gather").split())
    size = " ".join(setup_section(text, "3. Check the size").split())

    assert "`work-flow:import-graph`" in gather
    assert "import graph" in size


def test_endlesstask_brief_reads_the_import_graph_before_and_after_the_change() -> None:
    _, brief, _ = endlesstask_brief()

    assert "`work-flow:import-graph`" in brief
    assert "before the first edit" in brief
    assert "after the change" in brief


def test_import_graph_overview_shows_what_the_root_init_imports(shop: Path) -> None:
    root = next(shop.rglob("shop_fixture/__init__.py"))
    root.write_text("from shop_fixture.domain import price\n", encoding="utf-8")

    result = run_graph(shop, "shop_fixture")

    assert result.stdout.splitlines()[0] == "shop_fixture (its __init__) -> shop_fixture.domain"


def test_import_graph_rejects_a_subpackage_as_the_package_without_running_code(shop: Path) -> None:
    root = next(shop.rglob("shop_fixture/__init__.py"))
    root.write_text("raise RuntimeError('imported')\n", encoding="utf-8")

    result = run_graph(shop, "shop_fixture.domain")

    assert result.returncode != 0
    assert "imported" not in result.stderr
    assert "pass shop_fixture as the package and shop_fixture.domain as a module" in result.stderr


def test_import_graph_says_where_it_looked_for_a_missing_package(tmp_path: Path) -> None:
    result = run_graph(tmp_path, "absent_fixture")

    assert result.returncode != 0
    assert "Traceback" not in result.stderr
    assert f"no package absent_fixture in {tmp_path / 'src'} or {tmp_path}" in result.stderr


def test_import_graph_skill_gives_the_command_and_the_limits_of_the_graph() -> None:
    text = (SKILLS / "import-graph" / "SKILL.md").read_text(encoding="utf-8")
    read = " ".join(setup_section(text, "1. Read the graph").split())
    work = " ".join(setup_section(text, "3. Use it to carry out a task").split())

    assert "uv run --no-project --with grimp python <skill dir>/graph.py <package> <module>..." in read
    for limit in ("outside the package", "`__init__.py`", "Plugins loaded by name"):
        assert limit in read, limit
    assert "overview" in work.split("**Choose the place**", 1)[0]
    assert "grep the test folder" in work


def test_write_task_passes_the_architecture_lines_to_the_create_command() -> None:
    text = (SKILLS / "write-task" / "SKILL.md").read_text(encoding="utf-8")

    assert '-d "<outcome> <architecture lines, if any>"' in setup_section(text, "5. Create")


def test_import_graph_names_only_grimp_calls_that_exist() -> None:
    text = (SKILLS / "import-graph" / "SKILL.md").read_text(encoding="utf-8")
    calls = set(re.findall(r"\bgraph\.(\w+)\(", text))

    assert {"find_shortest_chains", "chain_exists", "get_import_details", "add_import"} <= calls
    assert [c for c in sorted(calls) if not hasattr(grimp.ImportGraph, c)] == []


def test_import_graph_snippet_runs_beside_a_graph_module_of_the_project(shop: Path) -> None:
    (shop / "graph.py").write_text("raise RuntimeError('imported')\n", encoding="utf-8")
    text = (SKILLS / "import-graph" / "SKILL.md").read_text(encoding="utf-8")
    code = text.split("python -P -B -c '\n", 1)[1].split("\n'\n", 1)[0]
    for placeholder, name in {
        "<package>": "shop_fixture",
        "<A>": "shop_fixture.cli",
        "<B>": "shop_fixture.domain",
    }.items():
        code = code.replace(placeholder, name)

    result = subprocess.run(  # noqa: S603
        [sys.executable, "-P", "-B", "-c", code],
        cwd=shop,
        env={**os.environ, "PYTHONPATH": str(GRAPH.parent)},
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "{('shop_fixture.cli', 'shop_fixture.service', 'shop_fixture.domain.price')}"


def loop_command(number: int, fragment: str, project: Path | str = "<project root>") -> str:
    """The one command quoted in this step of the loop that holds ``fragment``, for ``project``."""
    step = skill_step("endlesstask", "The loop", number)
    found: list[str] = [c for c in re.findall(r"`([^`]+)`", step) if fragment in c]
    assert len(found) == 1, found
    return found[0].replace("<project root>", str(project)).replace("<plugin dir>", str(SKILLS.parent))


MARK = 'touch "$d/handoff"'
UNMARK = 'rm -f "$d/work-flow/handoff"'
JUDGE = "hook stop-check"


def test_endlesstask_handoff_commands_write_and_remove_the_marker_the_hook_reads(sha256_repo: Path) -> None:
    before = git(sha256_repo, "status", "--porcelain")
    handoff = GitHandoff(find_git())
    assert handoff.age(str(sha256_repo)) is None

    for _ in range(2):  # a second hand-off of the same task renews the marker
        assert bash(sha256_repo, loop_command(4, MARK, sha256_repo)).returncode == 0
    age = handoff.age(str(sha256_repo))
    assert age is not None
    assert handoff_verdict(age) is not None
    assert git(sha256_repo, "status", "--porcelain") == before

    for _ in range(2):  # removing a marker that is gone is no error
        assert bash(sha256_repo, loop_command(5, UNMARK, sha256_repo)).returncode == 0
    assert handoff.age(str(sha256_repo)) is None


def test_endlesstask_handoff_commands_reach_the_project_from_another_repository(
    sha256_repo: Path, tmp_path: Path
) -> None:
    other = tmp_path / "other"
    other.mkdir()
    git(other, "init", "-q")
    handoff = GitHandoff(find_git())

    assert bash(other, loop_command(4, MARK, sha256_repo)).returncode == 0
    assert handoff.age(str(sha256_repo)) is not None
    assert handoff.age(str(other)) is None

    assert bash(other, loop_command(4, MARK, other)).returncode == 0
    assert bash(other, loop_command(5, UNMARK, sha256_repo)).returncode == 0
    assert handoff.age(str(sha256_repo)) is None
    assert handoff.age(str(other)) is not None


@pytest.mark.parametrize(("number", "fragment"), [(4, MARK), (5, UNMARK)])
def test_endlesstask_handoff_commands_fail_on_a_folder_outside_git(
    number: int, fragment: str, sha256_repo: Path, tmp_path: Path
) -> None:
    outside = tmp_path / "plain"
    outside.mkdir()

    assert bash(sha256_repo, loop_command(number, fragment, outside)).returncode != 0
    assert GitHandoff(find_git()).age(str(sha256_repo)) is None


def test_endlesstask_judges_a_test_weakened_during_a_handoff_before_its_commit_hides_it(sha256_repo: Path) -> None:
    # No upstream and no origin/main: a stop judges only what is not committed yet.
    test = sha256_repo / "tests" / "test_a.py"
    test.parent.mkdir()
    test.write_text("def test_a():\n    assert f() == 1\n")
    git(sha256_repo, "add", "tests")
    git(sha256_repo, "commit", "-q", "-m", "a test")
    hook = f'CLAUDE_PROJECT_DIR="{sha256_repo}" bash "{SKILLS.parent}/scripts/work-flow" hook stop-check'
    assert bash(sha256_repo, loop_command(4, MARK, sha256_repo)).returncode == 0
    test.write_text("def test_a():\n    assert f()\n")
    assert bash(sha256_repo, hook).returncode == 0  # the stop during the hand-off

    assert bash(sha256_repo, loop_command(5, UNMARK, sha256_repo)).returncode == 0
    judged = bash(sha256_repo, loop_command(5, JUDGE, sha256_repo))

    assert judged.returncode == 2, judged.stderr
    assert "assert f() == 1" in judged.stderr
    (sha256_repo / ".git" / "work-flow" / "reported").unlink()  # or the next run would pass for that alone
    git(sha256_repo, "commit", "-q", "-am", "weaken")
    assert bash(sha256_repo, hook).returncode == 0  # why it cannot wait for the next stop


def test_endlesstask_judges_a_type_check_switched_off_during_a_handoff(sha256_repo: Path) -> None:
    assert bash(sha256_repo, loop_command(4, MARK, sha256_repo)).returncode == 0
    (sha256_repo / "a.py").write_text("x = f()  # type: ignore[misc]\n")
    assert bash(sha256_repo, loop_command(5, UNMARK, sha256_repo)).returncode == 0

    judged = bash(sha256_repo, loop_command(5, JUDGE, sha256_repo))

    assert judged.returncode == 2, judged.stderr
    assert "type: ignore[misc]" in judged.stderr


def test_endlesstask_stop_check_by_hand_does_not_wait_for_hook_input(sha256_repo: Path) -> None:
    reader, writer = os.pipe()  # held open: a hook that reads it waits forever
    try:
        done = subprocess.run(  # noqa: S603
            [find_bash(), "-c", loop_command(5, JUDGE, sha256_repo)],
            stdin=reader,
            capture_output=True,
            check=False,
            timeout=20,
        )
    finally:
        os.close(reader)
        os.close(writer)

    assert done.returncode == 0, done.stderr


def test_endlesstask_runs_the_stop_check_by_hand_before_every_commit_of_handed_off_work() -> None:
    _, _, back = endlesstask_brief()
    verify = skill_step("endlesstask", "The loop", 5)
    save = skill_step("endlesstask", "When a task is blocked", 3)

    assert verify.index(UNMARK) < verify.index(JUDGE) < verify.index("`work-flow:reviewer`")
    assert "before any commit" in verify
    assert "test guard and the type guard" in verify
    assert "`.work-flow/type-reasons` needs the owner" in verify
    assert "the hook by hand included" in verify.split("After the fixes, rerun the checks", 1)[1]
    assert "remove the hand-off marker" in back.split("On a blocked report", 1)[1]
    assert re.search(r"Green and complete in itself: run the hook by hand as in loop step 5[^.]*commit it", save)
    assert "exit 0 on a rerun does not show that a reported finding is gone" in verify
    assert "test guard or type guard finding that is neither fixed nor given a reason is not green" in save


def test_endlesstask_removes_a_marker_an_earlier_run_left_before_the_first_task() -> None:
    before = " ".join(setup_section(endlesstask_text(), "The loop").split("\n1. ", 1)[0].split())

    assert "At the start of a run" in before
    assert "step 5's command" in before
    assert "2-hour limit" in before


def test_endlesstask_writes_the_marker_at_every_handoff_and_removes_it_before_the_checks() -> None:
    work, _, back = endlesstask_brief()
    verify = skill_step("endlesstask", "The loop", 5)
    row = next(line for line in endlesstask_text().splitlines() if line.startswith("| `stop-check` | hook (Stop) |"))

    assert work.index("touch") < work.index("The brief holds:")
    assert f"{HANDOFF_LIMIT // 3600} hours" in work
    assert "remove the hand-off marker" in back.split("On a blocked report", 1)[1]
    assert verify.index(loop_command(5, UNMARK)) < verify.index("rerun the checks yourself")
    resend = verify.split("(`SendMessage`", 1)[1].split("After the fixes", 1)[0]
    assert "write the marker again" in resend
    assert "remove it" in resend
    assert "hand-off marker" in row
    assert "skips all of them" in row


def endlesstask_text() -> str:
    return (SKILLS / "endlesstask" / "SKILL.md").read_text(encoding="utf-8")


def test_setup_reviews_the_files_that_differ_from_their_templates_after_a_plugin_update() -> None:
    text = (SKILLS / "setup" / "SKILL.md").read_text(encoding="utf-8")
    current = " ".join(setup_section(text, "Keeping the runtime current").split())
    review = current.split("### Templates after a plugin update", 1)[1]

    assert "step 3 of the new repository" in review
    assert "`differs from its template`" in review
    assert re.search(r"\bReview each file\b", review)
    assert "`not compared`" in review
    assert "never overwritten" in review


def test_setup_removes_only_what_the_rerun_created_and_the_project_had_left_out() -> None:
    text = (SKILLS / "setup" / "SKILL.md").read_text(encoding="utf-8")
    review = " ".join(setup_section(text, "Keeping the runtime current").split())
    review = review.split("### Templates after a plugin update", 1)[1]

    assert review.index("`git status --short`") < review.index("rerun the scaffold command")
    assert re.search(r"again after it", review)
    assert "`wrote: `" in review
    assert re.search(r"Remove only files this rerun created that the project had left out on purpose", review)
    assert "starter ADR" in review
