"""Tests for survivors.py: run with python -m unittest (make skills)."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import survivors


def job(module: str, operator: str, old: str, new: str, outcome: str | None) -> str:
    item = {
        "job_id": "j",
        "mutations": [
            {"module_path": module, "operator_name": operator, "occurrence": 0, "start_pos": [7, 4]}
        ],
    }
    diff = f"--- mutation diff ---\n--- a/{module}\n+++ b/{module}\n@@ -1 +1 @@\n-{old}\n+{new}\n"
    result = None if outcome is None else {"test_outcome": outcome, "diff": diff}
    return json.dumps([item, result])


DUMP = (
    "\n".join(
        [
            job("src/a.py", "core/Add_Sub", "    return a + b", "    return a - b", "survived"),
            job("src/a.py", "core/Add_Mul", "    return a + b", "    return a * b", "killed"),
            job("src/b.py", "core/Eq_NotEq", "    if x == 1:", "    if x != 1:", "survived"),
            job("src/b.py", "core/Lt_LtE", "    if x < 1:", "    if x <= 1:", None),
        ]
    )
    + "\n"
)


class Files(unittest.TestCase):
    def setUp(self) -> None:
        folder = Path(tempfile.mkdtemp())
        self.dump = folder / "dump.jsonl"
        self.dump.write_text(DUMP, encoding="utf-8")
        self.state = folder / ".mutants.json"

    def run_main(self, *args: str) -> tuple[int, str]:
        out = io.StringIO()
        with redirect_stdout(out):
            code = survivors.main([*args, "--state", str(self.state)])
        return code, out.getvalue()

    def keys(self) -> list[str]:
        return [s.key for s in survivors.survivors(DUMP)]


class SurvivorsTest(Files):
    def test_only_survived_jobs_are_survivors(self) -> None:
        found = survivors.survivors(DUMP)

        assert [s.module for s in found] == ["src/a.py", "src/b.py"]
        assert found[0].line == 7
        assert found[0].change == "- return a + b\n+ return a - b"

    def test_key_survives_a_line_shift_but_not_another_mutation(self) -> None:
        moved = DUMP.replace("[7, 4]", "[9, 4]")
        other = DUMP.replace("a - b", "a // b")

        assert self.keys() == [s.key for s in survivors.survivors(moved)]
        assert self.keys()[0] != survivors.survivors(other)[0].key

    def test_report_lists_new_survivors_with_their_keys(self) -> None:
        code, out = self.run_main("report", str(self.dump))

        assert code == 0
        assert self.keys()[0] in out
        assert "src/b.py:7 core/Eq_NotEq" in out
        assert "2 survived, 0 already accepted, 2 to triage" in out

    def test_accepted_survivors_are_not_reported_again(self) -> None:
        key = self.keys()[0]
        assert (
            self.run_main("accept", key, "--reason", "equivalent", "--dump", str(self.dump))[0] == 0
        )

        _, out = self.run_main("report", str(self.dump))

        assert key not in out
        assert "2 survived, 1 already accepted, 1 to triage" in out
        state = json.loads(self.state.read_text(encoding="utf-8"))
        assert state["accepted"][key]["reason"] == "equivalent"
        assert state["accepted"][key]["module"] == "src/a.py"

    def test_accepting_an_unknown_key_fails(self) -> None:
        code, out = self.run_main("accept", "nope", "--reason", "x", "--dump", str(self.dump))

        assert code == 1
        assert "nope" in out

    def test_mark_moves_the_last_checked_commit_and_keeps_accepted(self) -> None:
        self.run_main("accept", self.keys()[0], "--reason", "r", "--dump", str(self.dump))

        assert self.run_main("mark", "abc123")[0] == 0
        assert self.run_main("last")[1].strip() == "abc123"
        state = json.loads(self.state.read_text(encoding="utf-8"))
        assert len(state["accepted"]) == 1

    def test_last_without_a_state_file_prints_nothing_and_fails(self) -> None:
        assert self.run_main("last") == (1, "")


if __name__ == "__main__":
    unittest.main()
