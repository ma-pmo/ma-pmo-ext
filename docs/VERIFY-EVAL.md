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
