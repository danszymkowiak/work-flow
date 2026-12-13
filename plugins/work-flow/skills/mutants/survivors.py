"""Triage helper for the mutants skill: survivors in a cosmic-ray dump, and the state file.

Usage:
  python survivors.py report DUMP [--state .mutants.json]
  python survivors.py accept KEY --reason TEXT --dump DUMP [--state .mutants.json]
  python survivors.py mark COMMIT [--state .mutants.json]
  python survivors.py last [--state .mutants.json]

DUMP is the output of ``cosmic-ray dump <session>`` (one JSON array per line). A survivor's
key comes from its module, operator and changed lines, so it stays the same when the code
around it moves. Needs only the standard library (Python 3.13+).
"""

import argparse
import hashlib
import json
import sys
from dataclasses import dataclass
from pathlib import Path

STATE = ".mutants.json"


@dataclass(frozen=True)
class Survivor:
    module: str
    operator: str
    line: int
    change: str

    @property
    def key(self) -> str:
        text = f"{self.module}\0{self.operator}\0{self.change}"
        return hashlib.sha256(text.encode()).hexdigest()[:12]


def _change(diff: str) -> str:
    lines = diff.splitlines()
    start = next((i for i, line in enumerate(lines) if line.startswith("@@")), len(lines))
    return "\n".join(
        f"{line[0]} {line[1:].strip()}" for line in lines[start + 1 :] if line[:1] in ("+", "-")
    )


def survivors(dump: str) -> list[Survivor]:
    """Return the mutants that survived, in dump order."""
    found = []
    for raw in dump.splitlines():
        if not raw.strip():
            continue
        item, result = json.loads(raw)
        if not result or result.get("test_outcome") != "survived":
            continue
        mutation = item["mutations"][0]
        found.append(
            Survivor(
                module=mutation["module_path"],
                operator=mutation["operator_name"],
                line=mutation["start_pos"][0],
                change=_change(result.get("diff", "")),
            )
        )
    return found


def _load(path: Path) -> dict:
    if not path.is_file():
        return {"last_checked": None, "accepted": {}}
    state = json.loads(path.read_text(encoding="utf-8"))
    state.setdefault("accepted", {})
    return state


def _save(path: Path, state: dict) -> None:
    path.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _report(dump: Path, state_path: Path) -> int:
    accepted = _load(state_path)["accepted"]
    found = survivors(dump.read_text(encoding="utf-8"))
    new = [s for s in found if s.key not in accepted]
    for survivor in new:
        print(f"{survivor.key}  {survivor.module}:{survivor.line} {survivor.operator}")
        for line in survivor.change.splitlines():
            print(f"    {line}")
    print(f"{len(found)} survived, {len(found) - len(new)} already accepted, {len(new)} to triage")
    return 0


def _accept(key: str, reason: str, dump: Path, state_path: Path) -> int:
    match = [s for s in survivors(dump.read_text(encoding="utf-8")) if s.key == key]
    if not match:
        print(f"no survivor with key {key} in {dump}")
        return 1
    state = _load(state_path)
    survivor = match[0]
    state["accepted"][key] = {
        "module": survivor.module,
        "operator": survivor.operator,
        "change": survivor.change,
        "reason": reason,
    }
    _save(state_path, state)
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="mutants skill helper")
    commands = parser.add_subparsers(dest="command", required=True)
    report = commands.add_parser("report", help="list survivors not yet accepted")
    report.add_argument("dump", type=Path)
    accept = commands.add_parser("accept", help="record a survivor as accepted, with a reason")
    accept.add_argument("key")
    accept.add_argument("--reason", required=True)
    accept.add_argument("--dump", type=Path, required=True)
    mark = commands.add_parser("mark", help="set the last checked commit")
    mark.add_argument("commit")
    commands.add_parser("last", help="print the last checked commit")
    for command in (report, accept, mark, commands.choices["last"]):
        command.add_argument("--state", type=Path, default=Path(STATE))
    args = parser.parse_args(argv)
    if args.command == "report":
        return _report(args.dump, args.state)
    if args.command == "accept":
        return _accept(args.key, args.reason, args.dump, args.state)
    state = _load(args.state)
    if args.command == "mark":
        state["last_checked"] = args.commit
        _save(args.state, state)
        return 0
    if not state["last_checked"]:
        return 1
    print(state["last_checked"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
