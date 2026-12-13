# Consistency on a rerun: evaluation plan

**English | [한국어](CONSISTENCY-EVAL.ko.md)**

Roadmap 15 ([#152](https://github.com/ma-pmo/ma-pmo-ext/issues/152)), step 2. Would a run come out
the same if it ran again on the same input? On the deterministic path (no LLM) it must; with an
LLM the difference is measured, not judged. This document fixes how runs are fingerprinted and
compared, and the criteria, **before anything is built or measured**. Results are added below
them; the criteria are not changed after the first run.

## Scope

A run does not keep its input: the tracker is read live, and reports compare with the report
before them, so workspace history is part of the input. Recording every tracker call so that any
past run can be replayed is a larger change and is not this step. This step does two things:

1. **Fingerprints.** Each scenario run (built-in or saved workflow) records an input fingerprint
   when it starts and an output fingerprint when it finishes. The verification report
   ([VERIFY-EVAL](VERIFY-EVAL.md)) gets a `consistency` part: earlier runs of the same workflow in
   the workspace with the same input fingerprint, and whether their output was the same.
2. **An evaluation** that reruns runs and compares them.

Orchestrated goals (`POST /orchestrate`) are not fingerprinted in this step.

## The fingerprints (fixed before the first run)

Both are SHA-256 digests of canonical JSON (sorted keys).

**Input**: the workflow spec as the run saved it; the policy version in force; the lessons
stored (id and text); the portfolio status the workspace's tracker returns for the run's scope;
and the workspace history agents can read: the ids of stored reports for the scope, and the
message ids of pending approvals.

**Output**: the run's messages and the commit gate's outcome. Each message is reduced to sender,
receiver, intent, schema, task ref, confidence, whether it needs a person, payload and evidence.
In those, values that only name something are replaced:

- a message id of this run by a digest of that message (computed with its own references
  blanked), so the order in which parallel steps wrote does not matter;
- any other message id, a 32-hex or UUID string, and an id with the prefix `RPT-`, `DEC-`, `COM-`
  or `run-` by `<id>`;
- a date-time string (ISO, with a time) by `<time>`.

The messages are then sorted, and the commit outcome is listed per message digest (status,
challenges and alternatives as digests, what nobody checked). Nothing else is removed.

A run is **deterministic** when it made no LLM call (no row in the LLM call log for it).

## The consistency part of the report

Earlier runs in the workspace with the same workflow and the same input fingerprint, newest
first, each with whether its output fingerprint is the same. A deterministic pair with a different
output needs attention. A pair where either run called an LLM is listed with the difference and
does not need attention.

## Method (set before the first run)

`ma-pmo eval --consistency`, without an LLM:

- **Fresh twice.** Every built-in scenario, and every review case (with review, the commit gate
  and alternatives on), runs twice, each time in a new throwaway workspace. The two runs are
  compared.
- **Same workspace twice.** Every built-in scenario runs twice in one throwaway workspace. Pairs
  whose input fingerprints are equal are compared; pairs whose input differs are counted.
- **Input changes.** After a built-in scenario runs, one of four changes is made and the input
  fingerprint is taken again for the same workflow and scope: a task's progress changed in the
  tracker data; the policy changed (a new version); a lesson added; the workflow given another
  step order. Each once per scenario.
- **Output changes.** After a built-in scenario runs, one message's payload gets a field changed
  and the output fingerprint is taken again.
- **The report.** For each same-workspace pair with equal input, the second run's verification
  report is read; then, in a copy, the first run's output fingerprint is changed and the report
  is read again.

With an LLM key configured, `--llm` also runs the fresh-twice part on the LLM path and reports the
share of pairs that differ, with no target.

## Criteria (set before the first run)

| # | criterion | target |
|---|---|---|
| 1 | fresh-twice pairs with equal input fingerprints | 100% |
| 2 | fresh-twice pairs whose outputs differ (deterministic) | 0 |
| 3 | same-workspace pairs with equal input whose outputs differ | 0 |
| 4 | input changes that change the input fingerprint | 100% |
| 5 | output changes that change the output fingerprint | 100% |
| 6 | reports that flag a changed earlier output, and flag nothing before it | 100% |
| 7 | runs with both fingerprints recorded | 100% |

Adopted if all seven pass. If a criterion fails, the cause is reported. A fix is a new run,
reported next to the first, against the same criteria.

## Limits, known before the run

- Equal input fingerprints mean equal data as far as the fingerprint looks. An input the agents
  read that the fingerprint does not include would show up as a same-workspace pair whose output
  differs (criterion 3).
- The tracker is read once more at the start of each run to take the fingerprint. For a real
  tracker that is one more request per run.
- Without an LLM key the LLM path is not measured at all.

## Results (2026-12-13)

Reproduce with `ma-pmo eval --consistency`. The plan above was committed before anything was
built, and the fingerprints and the evaluation before the first run.

### First run: not adopted, because of the evaluation code

Criterion 1 failed: 36.4% of fresh-twice pairs had equal input fingerprints. All 35 pairs that
differed were review cases. A review case starts its run with `runs.track`, not as a scenario run,
and the evaluation took its input fingerprint **after** the run, so the fingerprint held the
run's own pending approvals and report, whose ids are random. The plan takes the input when the
run starts. Every other criterion held.

The fix is in the evaluation only: a review case's input fingerprint is now taken when its run
starts, as a scenario run takes it. The product code did not change.

### Second run: adopted

| # | criterion | result | pass |
|---|---|---|---|
| 1 | fresh-twice pairs with equal input | 100% (55 of 55) | yes |
| 2 | fresh-twice deterministic pairs whose outputs differ | 0 of 55 | yes |
| 3 | same-workspace pairs, equal input, outputs differ | 0 of 2 | yes |
| 4 | input changes that change the input fingerprint | 100% (80 of 80) | yes |
| 5 | output changes that change the output fingerprint | 100% (20 of 20) | yes |
| 6 | reports clean before and flagging after | 100% (2 of 2) | yes |
| 7 | scenario runs with both fingerprints | 100% (40 of 40) | yes |

**Decision: adopted.** Scenario runs record both fingerprints, and the verification report has a
consistency part.

- Criteria 3 and 6 rest on 2 pairs. In one workspace, 18 of 20 scenarios start their second run
  from a different history, because the first run left a report or a pending approval. On the
  demo data the two that rerun on equal input are `estimation_review` and `new_project_intake`.
  So a real workspace will rarely find an earlier run with the same input, and the part will
  mostly say so.
- No LLM was configured, so all 55 pairs are deterministic and the LLM path is not measured.
- A review case's agents read a stand-in tracker, while the input fingerprint reads the
  workspace's tracker. The fingerprint therefore does not cover a tracker an agent holds on its
  own (a plugin's, for example).
