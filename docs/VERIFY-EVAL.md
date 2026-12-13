# Verification report per run: evaluation plan

**English | [한국어](VERIFY-EVAL.ko.md)**

Roadmap 15 ([#152](https://github.com/ma-pmo/ma-pmo-ext/issues/152)), step 1. The checks a run
goes through already exist: A8 and the builder review, the cross checks, the guardrails, the
tolerances and the commit gate. Their results are spread over the board, the guardrail log, the
approval queue and the decision records. This step puts them in one report per run. This document
fixes what the report says and the criteria **before the report is built or measured**. Results
are added below them; the criteria are not changed after the first run.

## What the report says

`GET /runs/{id}/verification` (JSON or Markdown), `ma-pmo verify RUN`, and a summary line per run
in the evidence pack ([GUARDRAILS.md](GUARDRAILS.md)). Each part has a list of what needs
attention; a part with nothing in it is clean.

| part | what it checks | needs attention when |
|---|---|---|
| `steps` | each step of the run and how it ended | a step failed, or the run did not succeed |
| `evidence` | every item each message of the run cites: a message in the log, a stored lesson, a step of the run's workflow, a field on the project in the tracker | a cited item is not found |
| `policy` | every guardrail result of the run, with the policy version it ran under | a guardrail found something, in enforce or observe mode |
| `tolerances` | approvals the run raised because a forecast left a tolerance | there is one, decided or not |
| `review` | each decision at the commit gate: committed or held, the challenges, what nobody checked | (none: holding a decision is the review working; the counts are shown) |
| `decisions` | the decision records the run left, with their status | (none: shown for reference) |

The tracker is read when the report is made, so a tracker field is checked against the project
as it is then, which can differ from what it was during the run. The report says so.

Reading a report changes nothing.

## Method (set before the first run)

`ma-pmo eval --verify`, on the deterministic path (no LLM), in throwaway workspaces:

- every built-in scenario on the demo data, and the review evaluation's labelled cases with
  review, the commit gate and alternatives on (`+alternatives`), as the records evaluation runs
  them;
- **planted faults**, written for this step: after a built-in scenario runs, one of six faults is
  put into its records, and the report is read before and after. The faults are: a message cites
  a message that does not exist; a message cites a lesson that does not exist; a message cites a
  tracker field the project does not have; a guardrail blocked (enforce); a guardrail found
  something but only observed it; a step failed. Each fault is planted once on each built-in
  scenario, in its own workspace.

For criterion 2 the report is compared with counts taken directly from the tables: messages and
their evidence by `run_id` (counted as the records evaluation does), guardrail rows by `run_id`,
the commit gate's outcome in the run state, exception approvals by `run_id`, decision records by
`run_id`.

## Criteria (set before the first run)

| # | criterion | target |
|---|---|---|
| 1 | runs with a report (built-in scenarios and review cases) | 100% |
| 2 | reports whose counts agree with the tables (evidence cited and found, guardrail results, held decisions, exceptions, records) | 100% |
| 3 | planted faults the report names in the right part, where that part did not need attention before | 100% |
| 4 | planted faults that make another part need attention | 0 |
| 5 | rows changed by reading every report | 0 |
| 6 | evidence packs with a summary for every run in their period | 100% |

The report is adopted if all six pass.

## Limits, known before the run

- The report gathers what the checks found. It does not check anything new about whether a
  decision was right.
- The planted faults are written by the same people as the report, so they test that it notices
  what it was built to notice. They cannot show that it notices a fault nobody thought of.
- Consistency on a rerun is step 2, and recovery from failed steps step 3.

## Results of the first run (2026-12-13)

Reproduce with `ma-pmo eval --verify`. The plan above was committed before the report was built,
and the report and its evaluation before the run.

| source | runs | reports | agree with the tables | rows changed | evidence packs with every run |
|---|---:|---:|---:|---:|---:|
| built-in scenarios | 20 | 20 | 20 | 0 | 20 of 20 |
| review cases | 35 | 35 | 35 | 0 | 35 of 35 |

| planted fault | planted | part clean before | named in its part | changed another part |
|---|---:|---:|---:|---:|
| cites a missing message | 20 | 20 | 20 | 0 |
| cites a missing lesson | 20 | 20 | 20 | 0 |
| cites a tracker field the project lacks | 20 | 20 | 20 | 0 |
| guardrail blocked (enforce) | 20 | 20 | 20 | 0 |
| guardrail found, observe only | 20 | 20 | 20 | 0 |
| step failed | 20 | 20 | 20 | 0 |

| # | criterion | result | pass |
|---|---|---|---|
| 1 | runs with a report | 100% (55 of 55) | yes |
| 2 | reports that agree with the tables | 100% | yes |
| 3 | planted faults named in the right part | 100% (120 of 120) | yes |
| 4 | planted faults that changed another part | 0 | yes |
| 5 | rows changed by reading every report | 0 | yes |
| 6 | evidence packs with a line for every run | 100% | yes |

**Decision: adopted.** The report ships at `GET /runs/{id}/verification` and `ma-pmo verify RUN`,
and the evidence pack has a line per run.

- Every built-in scenario run is clean before a fault is planted: all cited items are found and
  no guardrail found anything. So the faults show the report notices what it is built for, and
  the scenarios show it raises nothing on a clean run. Neither says how it does on a real
  workspace, where findings will occur.
- On the demo data, `stage_gate_review` reports 26 of 26 cited items found, 26 guardrail results
  under policy version 0 with no findings, and one of three gate decisions held for a person with
  two challenges and an alternative.
