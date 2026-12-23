---
id: TASK-50
title: 'inbox skill: walk the owner through the open inbox one question at a time'
status: To Do
assignee: []
created_date: '2026-12-13 09:11'
updated_date: '2026-12-13 12:13'
labels: []
milestone: m-6
dependencies:
  - TASK-49
  - TASK-58
ordinal: 55000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
A user-invoked /work-flow:inbox that takes the open inbox's questions one at a time: for each, a short context block (the blocked task, what was done, relevant files or research), the implications of each option and a recommendation, then one AskUserQuestion call; records the answer on the inbox with the command endlesstask names (TASK-49), and marks the inbox Done once all are answered so waiting tasks become ready. Done by hand in the test bed, where it worked well. Owner's request. Source: personal-finances test-bed feedback, 2026-12-13.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 plugins/work-flow/skills/inbox/SKILL.md exists with disable-model-invocation: true; tests/integration/test_skills.py checks it
- [x] #2 Same check: SKILL.md asks exactly one question per AskUserQuestion call, each after context, implications and a recommendation
- [x] #3 Same check: it records each answer on the inbox and marks the inbox Done when every question is answered
- [ ] #4 Trial: on examples/sample_repo with an inbox of two questions, the skill asks two separate questions and leaves the inbox Done with both answers recorded
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Done and committed: #1-#3. Choices: answers in any form count (the skill writes 'Answer to TASK-<n>: ...'); Later is offered on every question and the skill applies endlesstask's Answer: later itself (owner task content asked of the user, deps repointed, answered once as 'later, waits on TASK-<owner>'); endlesstask step 2 and its own Answer: later now treat an already-deferred task as cleared when the owner task is Done; dependents with no question are asked about before the inbox closes. Open: #4, the trial with AskUserQuestion; inbox question whether running it on TASK-58 counts.
<!-- SECTION:NOTES:END -->
