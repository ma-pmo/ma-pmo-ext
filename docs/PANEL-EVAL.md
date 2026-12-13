# Assessment panel: evaluation plan

**English | [한국어](PANEL-EVAL.ko.md)**

Roadmap 14 ([#151](https://github.com/ma-pmo/ma-pmo-ext/issues/151)), step 3. A person approving a
gate sees the parts of a decision in different places: the record in the decision log, the
challenges on the approval card, the alternatives under them. This step puts what is known about
one decision on one panel. This document fixes what the panel holds and the criteria **before the
panel is built or measured**. Results are added below them; the criteria are not changed after
the first run.

## What changed from the roadmap

The roadmap planned the panel around step 1's combined confidence. Step 1 was not adopted after
two rounds ([ASSESS-EVAL](ASSESS-EVAL.md)): the combination never beat the proposer alone. The
calibrated confidence of each single judgment was not adopted either. Round 1 measured it on 70
seeded decisions, and round 2 on replayed releases where A6 fails 88% of gates, so neither says how
right an agent is on a real workspace.

So the panel shows **no confidence of its own**. It shows what can be checked on the record
itself, and the one number that passed its evaluation: the risk of each alternative
([ALT-RISK-EVAL](ALT-RISK-EVAL.md)). The confidence each agent states is left out too: outside A4
it is a constant per agent, and showing it next to a verdict would read as a measure.

## What the panel holds

`GET /decisions/{id}/assessment`, also on the decision log and behind a button on each approval
card:

| part | what it says | where it comes from |
|---|---|---|
| `judgments` | the proposer and its decision; each reviewer with its role, verdict and the constraints it judged | the record's decision makers and consulted |
| `evidence` | each cited item, and whether it was found: a message in the log, a stored lesson; tracker fields and steps are marked *not looked up* | the record's drivers and the reviews' evidence |
| `conflict` | whether any reviewer challenged, and which constraints | the record's consulted |
| `alternatives` | each alternative offered, with its risk now and if chosen, or the reason there is none | the review messages (step 2) |
| `not_checked` | what no reviewer could check | the record's consequences |
| `people` | who approved or rejected, and why | the record's decision makers and outcome |
| `no_confidence` | why there is no combined or calibrated confidence, with a link to ASSESS-EVAL | fixed text |

In reports ([REPORTS.md](REPORTS.md)), a decision waiting because review held it says which
constraints were challenged and which alternatives were offered, with their risk, where it said
only "held by review".

Reading a panel changes nothing.

## Method (set before the first run)

`ma-pmo eval --panel`, on the deterministic path (no LLM), in throwaway workspaces:

- every built-in scenario on the demo data, and
- the review evaluation's labelled cases with review, the commit gate and alternatives on
  (`+alternatives`), as the records evaluation runs them.

Inside each workspace, after the run, the panel of every decision record (any status) is read,
and the report facts of the scope are computed. Table row counts are taken before and after the
panels are read.

## Criteria (set before the first run)

| # | criterion | target |
|---|---|---|
| 1 | records with a panel (read without an error) | 100% |
| 2 | panels whose conflict agrees with the record: a conflict exactly when a reviewer challenged | 100% |
| 3 | the review evaluation, `+alternatives`: conflicts surfaced, controls held | 100%, ≤ 5% (unchanged) |
| 4 | alternatives on a panel with a risk number or a reason | 100% |
| 5 | panels that carry a confidence other than an alternative's risk | 0 |
| 6 | cited messages and lessons on panels that are found | 100% (as in [RECORDS-EVAL](RECORDS-EVAL.md)) |
| 7 | rows changed by reading every panel | 0 |
| 8 | approvals held by a challenge whose report line names the challenged constraints | 100% |

The panel is adopted if all eight pass. It is a view of what is already stored, so the criteria
check that it is complete and says nothing it should not, not that it is right about outcomes.

## Limits, known before the run

- The panel helps a person only as much as the parts on it. It does not say how likely the
  decision is to be right.
- On the demo data the alternatives' risk is a reason, not a number: the demo tasks lack the
  fields the model reads (ALT-RISK-EVAL). Criterion 4 counts a reason as an answer.
- Tracker fields and workflow steps cited as evidence are not looked up, so they are shown as not
  looked up, not as found.

## Results of the first run (2026-12-13)

Reproduce with `ma-pmo eval --panel` (about 20 seconds). The plan above was committed before the
panel was built, and the panel and its evaluation before the run.

| part | records | panels | conflict agrees | alternatives | with a number or reason | other confidence | cited messages and lessons | found | rows changed | held by a challenge | report line names it |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| scenarios | 46 | 46 | 46 | 0 | 0 | 0 | 172 | 172 | 0 | 1 | 1 |
| review cases | 175 | 175 | 175 | 32 | 32 | 0 | 1,157 | 1,157 | 0 | 20 | 20 |

| # | criterion | result | pass |
|---|---|---|---|
| 1 | records with a panel | 100% (221 of 221) | yes |
| 2 | conflict agrees with the record | 100% | yes |
| 3 | review evaluation: conflicts surfaced, controls held | 100%, 0% | yes |
| 4 | alternatives with a risk number or a reason | 100% (32 of 32) | yes |
| 5 | panels with another confidence | 0 | yes |
| 6 | cited messages and lessons found | 100% (1,329 of 1,329) | yes |
| 7 | rows changed by reading every panel | 0 | yes |
| 8 | held approvals whose report line names the challenged constraints | 100% (21 of 21) | yes |

**Decision: adopted.** The panel ships on the decision log, the approval card and the API, and
reports name what review found.

- The scenarios run with alternatives off, so criterion 4 rests on the 32 alternatives of the
  review cases. The learned scorer is off there too, so all 32 answer with a reason, not a number.
- After the run, cited messages on the panel were given the sending agent and schema, as the
  approval card already shows them; the run was repeated and every count is the same.
- Checked by hand on the demo data with alternatives on: the held gate of PROJ-31 shows A6's
  conditional pass, both challenges on "no open high risk", three tracker fields not looked up and
  three messages found, and the alternative with the reason it has no risk number.
