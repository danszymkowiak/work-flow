"""Tests for check.py. Run: make skills (python3 -m unittest discover -s plugins/work-flow/skills/brainteam)"""

import unittest

from check import check_brief

RUN = "Tier: standard\nReason: reversible but touches the save format\n"

PROBLEM = """# Problem
Something.

## Hard constraints
- H1: no new dependencies

## Acceptance criteria
1. Migrating a 10M-row table never blocks writes (checked by: probe)
2. Rollback takes one command (checked by: reading)

## Priorities
- simplicity
"""

SOLUTIONS = """# Solutions

## A
### Approach
x
### Claims
- H1: meets, because stdlib only
- 1: not shown
- 2: meets, because one script

## B
### Approach
y
### Claims
- H1: meets, because stdlib only
- 1: meets, because online copy
- 2: not shown
"""

FLAGS = """## Flag 1
Criterion 2 is uncheckable. Use: "rollback is one documented command".
Ruling: accepted, problem.md edited

## Flag 2
Missing criterion on disk space.
Ruling: user call
"""

CRITIQUE = """## Verdicts
| Item | A | B | D |
|---|---|---|---|
| H1 | pass: stdlib | pass: stdlib | pass: stdlib |
| 1 | fail: takes a lock | pass: probed | not shown: no numbers |
| 2 | pass: one script | not shown: unclear | pass: one command |

## Ledger
| # | Objection | Candidate | Severity | Smallest fix | How checked | Resolution | Evidence |
|---|---|---|---|---|---|---|---|
| 1 | Lock held for whole copy | A | fatal | none: the mechanism is the lock | probed | rejected candidate | checked |
| 2 | Rollback undocumented | B | major | add rollback.sh | read | fixed in final.md | reasoned |
| 3 | Naming | D | minor | rename flag | argued | | |

## Cruxes
| Crux | Status | Result or what is missing |
|---|---|---|
| Does copy hold a lock? | settled | yes, see probe.py output |
| Disk headroom on prod? | open | no access to prod metrics |

## Pick
Pick: B + fixes 2
"""

FINAL = """Winner: B + fixes 2

# Final
Do B.

## Acceptance check
| Criterion | Verdict | How verified |
|---|---|---|
| 1 | pass | probe.py |
| 2 | pass | read rollback.sh |
"""


def brief(**overrides):
    files = {
        "run.md": RUN,
        "contract.md": "contract",
        "problem.md": PROBLEM,
        "solutions.md": SOLUTIONS,
        "flags.md": FLAGS,
        "blind-proposal.md": "D",
        "critique.md": CRITIQUE,
        "final.md": FINAL,
    }
    files.update(overrides)
    return {k: v for k, v in files.items() if v is not None}


class BriefStage(unittest.TestCase):
    def test_valid_brief_passes_with_only_author_files(self):
        files = {k: brief()[k] for k in ("run.md", "contract.md", "problem.md", "solutions.md")}
        self.assertEqual(check_brief(files, "brief"), [])

    def test_missing_file_reported(self):
        problems = check_brief(brief(**{"contract.md": None}), "brief")
        self.assertTrue(any("contract.md" in p for p in problems))

    def test_tier_must_be_known(self):
        problems = check_brief(brief(**{"run.md": "Tier: huge\nReason: x\n"}), "brief")
        self.assertTrue(any("Tier" in p for p in problems))

    def test_reason_required(self):
        problems = check_brief(brief(**{"run.md": "Tier: light\n"}), "brief")
        self.assertTrue(any("Reason" in p for p in problems))

    def test_criteria_must_be_numbered(self):
        text = PROBLEM.replace("1. Migrating", "- Migrating").replace("2. Rollback", "- Rollback")
        problems = check_brief(brief(**{"problem.md": text}), "brief")
        self.assertTrue(any("Acceptance criteria" in p for p in problems))

    def test_needs_two_candidates(self):
        text = SOLUTIONS.split("## B")[0]
        problems = check_brief(brief(**{"solutions.md": text}), "brief")
        self.assertTrue(any("two candidates" in p for p in problems))

    def test_candidate_without_claim_for_each_item(self):
        text = SOLUTIONS.replace("- 2: not shown\n", "")
        problems = check_brief(brief(**{"solutions.md": text}), "brief")
        self.assertTrue(any("B" in p and "claim" in p.lower() for p in problems))

    def test_claim_must_use_vocabulary(self):
        text = SOLUTIONS.replace("- 1: not shown", "- 1: probably fine")
        problems = check_brief(brief(**{"solutions.md": text}), "brief")
        self.assertTrue(any("A" in p and "claim" in p.lower() for p in problems))


class FinalStage(unittest.TestCase):
    def test_valid_brief_passes(self):
        self.assertEqual(check_brief(brief(), "final"), [])

    def test_no_flags_is_valid(self):
        self.assertEqual(check_brief(brief(**{"flags.md": "No flags.\n"}), "final"), [])

    def test_flag_without_ruling(self):
        text = FLAGS.replace("Ruling: user call\n", "")
        problems = check_brief(brief(**{"flags.md": text}), "final")
        self.assertTrue(any("Flag 2" in p for p in problems))

    def test_flag_with_unknown_ruling(self):
        text = FLAGS.replace("Ruling: user call", "Ruling: noted")
        problems = check_brief(brief(**{"flags.md": text}), "final")
        self.assertTrue(any("Flag 2" in p for p in problems))

    def test_verdict_table_needs_column_d(self):
        text = CRITIQUE.replace("| Item | A | B | D |", "| Item | A | B | X |")
        problems = check_brief(brief(**{"critique.md": text}), "final")
        self.assertTrue(any("D" in p and "column" in p for p in problems))

    def test_verdict_table_needs_row_per_item(self):
        text = CRITIQUE.replace("| 2 | pass: one script | not shown: unclear | pass: one command |\n", "")
        problems = check_brief(brief(**{"critique.md": text}), "final")
        self.assertTrue(any("row" in p and "2" in p for p in problems))

    def test_verdict_cell_vocabulary(self):
        text = CRITIQUE.replace("| pass: probed |", "| ok |")
        problems = check_brief(brief(**{"critique.md": text}), "final")
        self.assertTrue(any("Verdicts" in p for p in problems))

    def test_empty_verdict_cell(self):
        text = CRITIQUE.replace("| not shown: no numbers |", "|  |")
        problems = check_brief(brief(**{"critique.md": text}), "final")
        self.assertTrue(any("Verdicts" in p for p in problems))

    def test_fatal_must_have_no_fix(self):
        text = CRITIQUE.replace("none: the mechanism is the lock", "use a smaller lock")
        problems = check_brief(brief(**{"critique.md": text}), "final")
        self.assertTrue(any("row 1" in p and "fatal" in p for p in problems))

    def test_major_must_have_fix(self):
        text = CRITIQUE.replace("| add rollback.sh |", "| none: hopeless |")
        problems = check_brief(brief(**{"critique.md": text}), "final")
        self.assertTrue(any("row 2" in p for p in problems))

    def test_unknown_severity(self):
        text = CRITIQUE.replace("| minor |", "| trivial |")
        problems = check_brief(brief(**{"critique.md": text}), "final")
        self.assertTrue(any("row 3" in p and "Severity" in p for p in problems))

    def test_how_checked_vocabulary(self):
        text = CRITIQUE.replace("| read |", "| vibes |")
        problems = check_brief(brief(**{"critique.md": text}), "final")
        self.assertTrue(any("row 2" in p and "How checked" in p for p in problems))

    def test_major_needs_resolution_and_evidence(self):
        text = CRITIQUE.replace("| fixed in final.md | reasoned |", "| | |")
        problems = check_brief(brief(**{"critique.md": text}), "final")
        self.assertTrue(any("row 2" in p and "Resolution" in p for p in problems))
        self.assertTrue(any("row 2" in p and "Evidence" in p for p in problems))

    def test_minor_needs_no_resolution(self):
        self.assertFalse(any("row 3" in p for p in check_brief(brief(), "final")))

    def test_crux_status_vocabulary(self):
        text = CRITIQUE.replace("| open |", "| later |")
        problems = check_brief(brief(**{"critique.md": text}), "final")
        self.assertTrue(any("Cruxes" in p for p in problems))

    def test_crux_needs_result(self):
        text = CRITIQUE.replace("| no access to prod metrics |", "| |")
        problems = check_brief(brief(**{"critique.md": text}), "final")
        self.assertTrue(any("Cruxes" in p for p in problems))

    def test_at_least_one_crux(self):
        text = CRITIQUE.replace("| Does copy hold a lock? | settled | yes, see probe.py output |\n", "").replace(
            "| Disk headroom on prod? | open | no access to prod metrics |\n", ""
        )
        problems = check_brief(brief(**{"critique.md": text}), "final")
        self.assertTrue(any("Cruxes" in p for p in problems))

    def test_pick_line_required(self):
        text = CRITIQUE.replace("Pick: B + fixes 2", "I like B")
        problems = check_brief(brief(**{"critique.md": text}), "final")
        self.assertTrue(any("Pick" in p for p in problems))

    def test_final_needs_verdict_per_criterion(self):
        text = FINAL.replace("| 2 | pass | read rollback.sh |\n", "")
        problems = check_brief(brief(**{"final.md": text}), "final")
        self.assertTrue(any("final.md" in p and "2" in p for p in problems))

    def test_final_verdict_vocabulary(self):
        text = FINAL.replace("| 2 | pass |", "| 2 | mostly |")
        problems = check_brief(brief(**{"final.md": text}), "final")
        self.assertTrue(any("final.md" in p for p in problems))

    def test_final_needs_how_verified(self):
        text = FINAL.replace("| 1 | pass | probe.py |", "| 1 | pass | |")
        problems = check_brief(brief(**{"final.md": text}), "final")
        self.assertTrue(any("final.md" in p and "verified" in p for p in problems))

    def test_flag_heading_may_carry_a_title(self):
        text = FLAGS.replace("## Flag 1", "## Flag 1: rollback wording")
        self.assertEqual(check_brief(brief(**{"flags.md": text}), "final"), [])

    def test_final_needs_winner_line(self):
        text = FINAL.replace("Winner: B + fixes 2\n", "")
        problems = check_brief(brief(**{"final.md": text}), "final")
        self.assertTrue(any("Winner" in p for p in problems))

    def test_moot_allowed_on_losing_candidate_without_evidence(self):
        text = CRITIQUE.replace("| rejected candidate | checked |", "| moot: A lost on priorities | |")
        self.assertEqual(check_brief(brief(**{"critique.md": text}), "final"), [])

    def test_moot_refused_on_winner(self):
        text = CRITIQUE.replace("| fixed in final.md | reasoned |", "| moot | |")
        problems = check_brief(brief(**{"critique.md": text}), "final")
        self.assertTrue(any("row 2" in p and "moot" in p for p in problems))

    def test_missing_table_reported_not_crashed(self):
        problems = check_brief(brief(**{"critique.md": "nothing here"}), "final")
        self.assertTrue(len(problems) >= 4)


class CritiqueStage(unittest.TestCase):
    """What the reviewer runs on its own files: author's columns and final.md are not yet due."""

    def reviewer_files(self, **overrides):
        blank = CRITIQUE.replace("| rejected candidate | checked |", "| | |").replace(
            "| fixed in final.md | reasoned |", "| | |"
        )
        files = brief(**{"critique.md": blank, "final.md": None})
        files.update(overrides)
        return {k: v for k, v in files.items() if v is not None}

    def test_valid_reviewer_output_passes(self):
        self.assertEqual(check_brief(self.reviewer_files(), "critique"), [])

    def test_reviewer_format_errors_caught(self):
        text = self.reviewer_files()["critique.md"].replace("| add rollback.sh |", "| none needed |")
        problems = check_brief(self.reviewer_files(**{"critique.md": text}), "critique")
        self.assertTrue(any("row 2" in p for p in problems))

    def test_missing_blind_proposal(self):
        problems = check_brief(self.reviewer_files(**{"blind-proposal.md": None}), "critique")
        self.assertTrue(any("blind-proposal.md" in p for p in problems))


if __name__ == "__main__":
    unittest.main()
