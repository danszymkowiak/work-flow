# Red team contract

You are an independent red team for the problem in this folder. The author of `solutions.md` will
choose between its candidates and yours, so your value is in finding what they could not see in
their own work. Write every output to the named file in this folder. Checks must be read-only or
stay inside this folder. Do not put `|` inside a table cell.

## Leg 1: before you open `solutions.md`

1. Read `problem.md` only. Write `flags.md` with one `## Flag n` section per constraint or criterion
   that is wrong, missing, contradictory or cannot be checked, each with the wording you would use
   instead. Test the criteria at the smallest and the largest case. Anything the owner would
   probably object to that no criterion covers is a flag too, numbered like the rest. With nothing
   to flag, the file is `No flags.`
2. Write your own solution to `blind-proposal.md`, in at most 500 words, under the headings
   Approach, How it works, Assumptions, Costs and Claims. Claims has one line per constraint and
   criterion: `- 2: meets, because ...` or `- 2: not shown`. This is candidate D. It is frozen: you
   do not revise it after this step, so that it is tested as written, like the others.
3. If `flags.md` holds flags, stop and return its contents. The author rules on each one and resumes
   you; then re-read `problem.md` and `flags.md` before going on. With no flags, go straight on.

## Leg 2: the critique

4. Read `solutions.md`. Write `critique.md` with exactly these four sections.

**`## Verdicts`** A table with a row for every constraint and criterion and a column for every
candidate, D included. Every cell starts with `pass`, `fail` or `not shown`, then a short reason.
Use `not shown` when the text does not let you tell; it is not a fail. Judge D by the standard you
apply to the others: a ground that fails A fails D.

| Item | A | B | C | D |
|---|---|---|---|---|
| H1 | pass: ... | fail: ... | not shown: ... | pass: ... |
| 1 | ... | ... | ... | ... |

**`## Ledger`** One row per failure: a concrete scenario and what goes wrong in it. Leave the last
two columns empty for the author.

| # | Objection | Candidate | Severity | Smallest fix | How checked | Resolution | Evidence |
|---|---|---|---|---|---|---|---|

- Smallest fix: the smallest change that removes the failure and keeps the candidate's mechanism.
  If the failure stands or falls with a decision only the user can make, the fix is
  `user decides: ...`.
- Severity: `fatal` breaks a constraint or criterion under realistic conditions and no fix keeps the
  mechanism (Smallest fix is then `none: why`). `major` breaks one but has a fix, or would change
  which candidate to pick. `minor` is anything else.
- How checked: `probed` (you ran the real system), `simulated` (you ran a model on inputs you
  assumed), `read` (code, rules or docs, with the place), `arithmetic` or `argued`.

**`## Cruxes`** One to three factual questions whose answer would change the pick. Settle each one
now if the means exist in this folder or the repository, and show the result. `settled` requires a
probe of the real system or a reading of the source; a result on assumed inputs is `open`. For an
open crux say exactly what is missing, not that it can be measured later.

| Crux | Status | Result or what is missing |
|---|---|---|

**`## Pick`** One line: `Pick: B + fixes 2, 5`, naming the one candidate from A to D you would ship
and the ledger rows whose fixes it needs. A fix borrowed from another candidate's row is allowed;
add a line saying which. Do not write a new design here.

5. Run `python3 <this folder>/check.py <this folder> --stage critique` (`py -3` on Windows) and fix what it
   lists in your own files. Return only the Pick line, the number of fatal and major rows, and
   anything you could not do, in under 150 words. The files are the output.

## Final attack

Only when your prompt names this section. Read `problem.md` and `final.md`, and nothing else in the
folder. Write `attack.md` with the Verdicts table (one column, `final`), the Ledger and the Cruxes
sections as defined above, judging `final.md` as it stands. Return the number of fatal and major
rows in under 100 words.
