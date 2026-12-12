#!/usr/bin/env python3
"""check.py - is a brainteam brief folder complete enough to go on?

  python3 check.py <brief-folder> --stage brief    before dispatching the red team
  python3 check.py <brief-folder> --stage critique  run by the red team on its own files
  python3 check.py <brief-folder>                  before writing the report (stage final)

Prints one line per problem and exits 1 if there are any. It checks form only: that every
required file, table cell, ruling and verdict is there and uses the agreed words. Whether the
contents are true is still the author's job.
"""

import argparse
import re
import sys
from pathlib import Path

TIERS = ("light", "standard", "heavy")
CLAIMS = ("meets", "not shown")
VERDICTS = ("pass", "fail", "not shown")
SEVERITIES = ("fatal", "major", "minor")
HOW_CHECKED = ("probed", "simulated", "read", "arithmetic", "argued")
RULINGS = ("accepted", "rejected", "user call")
RESOLUTIONS = ("fixed", "rejected", "user call", "moot")
EVIDENCE = ("checked", "reasoned", "user call")
CRUX_STATUS = ("settled", "open")

BRIEF_FILES = ("run.md", "contract.md", "problem.md", "solutions.md")
CRITIQUE_FILES = BRIEF_FILES + ("flags.md", "blind-proposal.md", "critique.md")
FINAL_FILES = CRITIQUE_FILES + ("final.md",)


def starts_with(cell, words):
    return cell.strip().lower().startswith(words)


def section(text, heading):
    """Body of the first section whose heading line is `heading`, up to the next heading of that level or higher."""
    level = len(heading) - len(heading.lstrip("#"))
    body, inside = [], False
    for line in text.splitlines():
        if inside and re.match(rf"#{{1,{level}}} ", line):
            break
        if inside:
            body.append(line)
        elif line.strip().lower() == heading.lower():
            inside = True
    return "\n".join(body) if inside else None


def table(text):
    """Rows of the first markdown table in text as lists of cells; header first, separator dropped."""
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            if rows:
                break
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if all(re.fullmatch(r":?-+:?", c) for c in cells):
            continue
        rows.append(cells)
    return rows


def records(text, heading, columns, problems, where):
    """Table under heading as dicts keyed by lower-cased header; reports a missing table or column."""
    body = section(text, heading)
    rows = table(body) if body is not None else []
    if not rows:
        problems.append(f"{where}: no table under '{heading}'")
        return []
    header = [h.lower() for h in rows[0]]
    missing = [c for c in columns if c.lower() not in header]
    if missing:
        problems.append(f"{where}: '{heading}' table lacks column(s) {', '.join(missing)}")
        return []
    return [dict(zip(header, r + [""] * (len(header) - len(r)))) for r in rows[1:]]


def criteria_ids(problem):
    body = section(problem, "## Acceptance criteria") or ""
    return re.findall(r"^(\d+)\.", body, flags=re.M)


def constraint_ids(problem):
    body = section(problem, "## Hard constraints") or ""
    return re.findall(r"^- (H\d+):", body, flags=re.M)


def candidates(solutions):
    return re.findall(r"^## ([A-Z])\s*$", solutions, flags=re.M)


def check_run(text):
    problems = []
    tier = re.search(r"^Tier:\s*(\S+)", text, flags=re.M)
    if not tier or tier.group(1).lower() not in TIERS:
        problems.append(f"run.md: needs a line 'Tier: {' | '.join(TIERS)}'")
    if not re.search(r"^Reason:\s*\S", text, flags=re.M):
        problems.append("run.md: needs a line 'Reason: ...' for the tier")
    return problems


def check_problem(text):
    if not criteria_ids(text):
        return ["problem.md: needs '## Acceptance criteria' with numbered items (1. 2. ...)"]
    return []


def check_solutions(text, items):
    names = candidates(text)
    problems = []
    if len(names) < 2:
        problems.append("solutions.md: needs at least two candidates under headings '## A', '## B', ...")
    for name in names:
        claims = section(section(text, f"## {name}") or "", "### Claims") or ""
        found = dict(re.findall(r"^- (\w+):\s*(.*)$", claims, flags=re.M))
        bad = [i for i in items if not starts_with(found.get(i, ""), CLAIMS)]
        if bad:
            problems.append(
                f"solutions.md: candidate {name} has no claim ('meets, because ...' or 'not shown') for {', '.join(bad)}"
            )
    return problems


def check_flags(text, rulings_due):
    if text.strip().lower().startswith("no flags"):
        return []
    parts = re.split(r"^## (Flag \d+)\b.*$", text, flags=re.M)[1:]
    if not parts:
        return ["flags.md: must say 'No flags.' or hold '## Flag n' sections"]
    problems = []
    for heading, body in zip(parts[::2], parts[1::2]):
        ruling = re.search(r"^Ruling:\s*(.*)$", body, flags=re.M)
        if rulings_due and (not ruling or not starts_with(ruling.group(1), RULINGS)):
            problems.append(f"flags.md: {heading} needs the author's 'Ruling: {' | '.join(RULINGS)}'")
    return problems


def check_verdicts(text, names, items):
    problems = []
    rows = records(text, "## Verdicts", ["Item"] + names, problems, "critique.md")
    seen = {r["item"] for r in rows}
    for item in items:
        if item not in seen:
            problems.append(f"critique.md: Verdicts has no row for {item}")
    for r in rows:
        for name in names:
            if not starts_with(r[name.lower()], VERDICTS):
                problems.append(
                    f"critique.md: Verdicts cell {r['item']}/{name} must start with {' | '.join(VERDICTS)}"
                )
    return problems


def check_ledger(text, winner, author_due):
    problems = []
    columns = ["#", "Objection", "Candidate", "Severity", "Smallest fix", "How checked", "Resolution", "Evidence"]
    for r in records(text, "## Ledger", columns, problems, "critique.md"):
        where = f"critique.md: Ledger row {r['#']}"
        severity = r["severity"].lower()
        no_fix = starts_with(r["smallest fix"], ("none",))
        if severity not in SEVERITIES:
            problems.append(f"{where}: Severity must be {' | '.join(SEVERITIES)}")
        elif severity == "fatal" and not no_fix:
            problems.append(f"{where}: fatal means no fix keeps the mechanism; write 'none: why' or make it major")
        elif severity != "fatal" and (no_fix or not r["smallest fix"]):
            problems.append(f"{where}: {severity} needs a smallest fix; with no possible fix it is fatal")
        if not starts_with(r["how checked"], HOW_CHECKED):
            problems.append(f"{where}: How checked must start with {' | '.join(HOW_CHECKED)}")
        if author_due and severity in ("fatal", "major"):
            moot = starts_with(r["resolution"], ("moot",))
            if not starts_with(r["resolution"], RESOLUTIONS):
                problems.append(f"{where}: author's Resolution must start with {' | '.join(RESOLUTIONS)}")
            elif moot and r["candidate"].strip() == winner:
                problems.append(f"{where}: moot is only for candidates that lost; {winner} is the winner")
            if not moot and not starts_with(r["evidence"], EVIDENCE):
                problems.append(f"{where}: author's Evidence must start with {' | '.join(EVIDENCE)}")
    return problems


def check_cruxes(text):
    problems = []
    rows = records(text, "## Cruxes", ["Crux", "Status"], problems, "critique.md")
    if not rows and not problems:
        problems.append("critique.md: Cruxes needs at least one row")
    for r in rows:
        detail = [v for k, v in r.items() if k not in ("crux", "status")]
        if r["status"].lower() not in CRUX_STATUS:
            problems.append(f"critique.md: Cruxes '{r['crux']}': Status must be {' | '.join(CRUX_STATUS)}")
        if not any(detail):
            problems.append(f"critique.md: Cruxes '{r['crux']}': give the result, or what is missing")
    return problems


def check_pick(text, names):
    if not re.search(rf"^Pick:\s*[{''.join(names)}]\b", text, flags=re.M):
        return [f"critique.md: needs a line 'Pick: <one of {', '.join(names)}> + fixes <ledger rows>'"]
    return []


def winner_of(final, names):
    found = re.search(rf"^Winner:\s*([{''.join(names)}])\b", final, flags=re.M)
    return found.group(1) if found else None


def check_final(text, criteria, names):
    problems = []
    if winner_of(text, names) is None:
        problems.append(f"final.md: needs a line 'Winner: <one of {', '.join(names)}> + fixes <ledger rows>'")
    rows = records(text, "## Acceptance check", ["Criterion", "Verdict", "How verified"], problems, "final.md")
    by_id = {r["criterion"].split(".")[0].strip(): r for r in rows}
    for c in criteria:
        row = by_id.get(c)
        if row is None:
            problems.append(f"final.md: Acceptance check has no row for criterion {c}")
        elif not starts_with(row["verdict"], ("pass", "fail")):
            problems.append(f"final.md: criterion {c} verdict must be pass | fail")
        elif not row["how verified"]:
            problems.append(f"final.md: criterion {c} needs how it was verified")
    return problems


def check_brief(files, stage="final"):
    """files: {name: text} for the brief folder. Returns a list of problems; empty means complete."""
    wanted = {"brief": BRIEF_FILES, "critique": CRITIQUE_FILES, "final": FINAL_FILES}[stage]
    problems = [f"{name}: missing" for name in wanted if name not in files]

    problem = files.get("problem.md", "")
    criteria = criteria_ids(problem)
    items = constraint_ids(problem) + criteria
    if "run.md" in files:
        problems += check_run(files["run.md"])
    if "problem.md" in files:
        problems += check_problem(problem)
    if "solutions.md" in files:
        problems += check_solutions(files["solutions.md"], items)
    if stage == "brief":
        return problems

    final = stage == "final"
    names = candidates(files.get("solutions.md", "")) + ["D"]
    if "flags.md" in files:
        problems += check_flags(files["flags.md"], rulings_due=final)
    if "critique.md" in files:
        critique = files["critique.md"]
        problems += check_verdicts(critique, names, items)
        problems += check_ledger(critique, winner_of(files.get("final.md", ""), names), author_due=final)
        problems += check_cruxes(critique)
        problems += check_pick(critique, names)
    if final and "final.md" in files:
        problems += check_final(files["final.md"], criteria, names)
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--stage", choices=("brief", "critique", "final"), default="final")
    args = parser.parse_args()
    files = {p.name: p.read_text(encoding="utf-8") for p in args.folder.glob("*.md")}
    problems = check_brief(files, args.stage)
    for p in problems:
        print(p)
    print(f"{args.stage} check: {'FAILED, ' + str(len(problems)) + ' problem(s)' if problems else 'passed'}")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
