# Decision assessment: evaluation plan

**English | [한국어](ASSESS-EVAL.ko.md)**

Roadmap 14 ([#151](https://github.com/ma-pmo/ma-pmo-ext/issues/151)), step 1. Whether MA-PMO can
show, for one decision, who judged it, on what evidence, whether they disagree, and how sure the
judgments taken together make it, with a confidence that matches how often such decisions are
right. This document fixes the method and the criteria **before anything is fitted or measured**.
Results are added below them; the criteria are not changed after the first run.

## Why

A decision record ([REVIEW.md](REVIEW.md)) already lists the proposer, the reviewers and their
verdicts, and the evidence. Two things are missing:

- **Confidence that means something.** Every agent states a confidence, but outside A4 it is a
  constant (A6 and the reviewers say 0.95, A3 0.9). A6's 0.95 on a gate that passes despite an open
  high risk says nothing about that gate.
- **One answer.** The person reading a record has to combine a pass, a challenge and a
  verification themselves.

## What an assessment holds

`GET /decisions/{id}/assessment`:

| part | content |
|---|---|
| `judgments` | the proposer and every reviewer verdict on the record: agent, role (proposer, builder, dedicated), constraint, verdict, the confidence the agent stated, and its **calibrated** confidence that the decision is right, with an interval and the number of decisions behind it |
| `evidence` | what the decision and each verdict cite, with whether it resolves (as in [RECORDS-EVAL](RECORDS-EVAL.md)) |
| `conflict` | whether any verdict challenges the decision, and which constraints |
| `combined` | the calibrated confidence that the decision is right given all verdicts together, with an interval, the number of decisions behind it and which level of the table answered |

It reads the record and its messages. It changes nothing: what commits, what is held and what a
person is asked stay as the commit gate decides.

## Method (set before the first run)

- **Labelled decisions.** The 35 cases of the [review evaluation](REVIEW-EVAL.md), run as there
  with review and alternatives on, in a throwaway workspace on the deterministic path. Each gives
  two labelled decisions on PROJ-X:
  - the **gate** is right unless it passes while one of the case's gate constraints is in conflict
    (the case's label, checked against the agents' outputs as REVIEW-EVAL does);
  - the **report** is right when PROJ-X is among its key risks if A4 rates it medium or worse,
    and right otherwise.
  So 70 decisions.
- **One verdict per reviewer.** A reviewer posts a verdict per constraint. Its judgment of the
  decision is CHALLENGE if any of its verdicts on it challenges, and VERIFIED otherwise.
  Alternatives it offers are not verdicts.
- **Agent calibration.** For each judgment kind, the share of labelled decisions that were right
  among those with that judgment, Laplace smoothed ((right + 1) / (n + 2)). A judgment kind is
  (decision kind, agent, role, verdict) for reviewers and (decision kind, agent, decision) for the
  proposer (for a gate, pass or fail; for a report, one value).
- **Combined confidence: a pattern table, not a product of odds.** The reviewers apply the same
  PMO rules, so their verdicts are not independent, and multiplying their odds would count the
  same evidence twice. The combined confidence is the smoothed share right among labelled
  decisions with the same **pattern**: the decision kind, the proposer's decision, and the set of
  (role, verdict) pairs on the record. With fewer than 5 such decisions it falls back to (kind,
  challenged or not), then to the kind, then to all decisions. This is how A4's confidence table
  works ([PREDICT-EVAL](PREDICT-EVAL.md)).
- **Interval.** 95% Wilson interval of the share, at the level that answered.
- **Held out.** Measured leave one case out: a case's two decisions are scored by tables built
  from the other 34 cases.
- **Product table.** The shipped table is fitted on all 70 decisions by
  `ma-pmo eval --assessment --fit FILE`. Decisions of a kind it does not cover (risk alerts,
  allocations, people's own decisions) get calibrated judgments only where a kind matches, and no
  combined confidence otherwise, with the reason.

## Criteria (set before the first run)

| # | criterion | how |
|---|---|---|
| 1 | conflicts still reach a person: 100% | REVIEW-EVAL, full condition, after the change |
| 2 | controls held ≤ 5% | the same |
| 3 | every committed decision has evidence and a combined confidence: 100% | the decision records of the RECORDS-EVAL runs (scenarios and review cases) |
| 4 | combined ECE ≤ the ECE of the best single role | held out, over the 70 labelled decisions, 10 equal-width bins. Each role (proposer, builder, dedicated reviewer) judges every labelled decision (on a gate A6 proposes and reviews as builder and A8 reviews; on a report A5 proposes and reviews as builder and A8 reviews); a role's confidence is its calibrated judgment, and the best role is the one with the lowest ECE |

All four must hold for the assessment to ship in the API and on the decision screen (step 3).
Results are reported with 95% bootstrap intervals over cases (2,000 resamples, seed 7).

## Limits, known before the run

- The cases are built and the labels follow from the same PMO rules the reviewers apply. The
  reviewers will separate right from wrong almost perfectly here, by construction. The run shows
  that the assessment combines verdicts without overconfidence and reports them faithfully; it
  does not show how often real reviewers are right. People's decisions on held decisions, once a
  workspace has enough of them, are the real outcome to calibrate against, and are a later step.
- 70 decisions is small. The intervals will be wide and ECE over 10 bins is coarse.

## Results of the first run (2026-12-13)

Reproduce with `ma-pmo eval --assessment`. 70 labelled decisions, 50 right: gates 15 of 35
(the 20 wrong ones pass despite a conflict), reports 35 of 35 (A5 fixes every report gap under
review).

| confidence | held-out ECE | 95% interval |
|---|---:|---|
| combined | 0.0436 | [0.0415, 0.0459] |
| proposer | 0.0283 | [0.0197, 0.1145] |
| builder | 0.0410 | [0.0400, 0.0422] |
| dedicated | 0.0410 | [0.0400, 0.0422] |

Combined minus proposer: [−0.0732, +0.0237]. The combined confidence was answered by the full
pattern for 67 decisions and by the "challenged or not" level for 3.

| # | criterion | result | pass |
|---|---|---|---|
| 1 | conflicts surfaced 100% | 100% | yes |
| 2 | controls held ≤ 5% | 0% | yes |
| 3 | committed decisions with evidence and a combined confidence 100% | 100% (28 on the scenarios, 82 on the review cases) | yes |
| 4 | combined ECE ≤ best role (proposer) | 0.0436 vs 0.0283 | **no** |

**Decision: not adopted.** Criterion 4 fails, so the assessment does not ship in the API or on the
decision screen. The code that computes it (`core/assessment.py`) and the evaluation
(`eval/assessment.py`) stay, so the run can be repeated; no table is bundled and no route serves it.

### What the numbers show

The fitted cells (right of n):

| judgment | gate | report |
|---|---|---|
| proposer passes | 12 of 32 | |
| proposer fails | 3 of 3 | |
| builder or dedicated reviewer challenges | 0 of 20 | |
| builder or dedicated reviewer verifies | 15 of 15 | 35 of 35 |

- **The proposer wins on ECE by separating nothing.** A6 passes 32 gates and 12 of them are right,
  so every passing gate gets about 0.38. That number is calibrated, and it is the same for a
  passing gate with an open high risk and for one without. ECE measures only whether stated
  confidence matches the rate; it does not reward telling right from wrong.
- **The combined confidence separates perfectly here and pays for it in smoothing.** It gives
  about 0.04 to a challenged gate and 0.93 to 0.97 to the others, all right in direction. But
  (right + 1) / (n + 2) on cells of 3 to 35 decisions keeps it off 0 and 1 while every outcome in
  them is 0 or 1, which costs about 0.04 of ECE. The reviewers alone pay the same (0.041).
- The difference is inside its interval ([−0.073, +0.024]), but the criterion was set on the
  point estimates and is applied as written.

### What would be needed next

Criterion 4 as written cannot tell an informative confidence from an uninformative one. A second
round would need, decided before it runs, a criterion that also rewards discrimination (Brier
score, or PR-AUC alongside ECE) and **new labelled decisions**: rerunning these 70 with a different
criterion or smoothing would be tuning on the evaluation cases. People's decisions on held
decisions in a real workspace are the obvious source.

## Round 2: outcomes from real releases (set before it runs)

Round 1 had two problems that a rerun of its 70 decisions cannot fix. Its labels followed from the
same rules the reviewers apply, so the reviewers could not be wrong. And its criterion 4 compared
ECE alone, which rewards a confidence that separates nothing. Round 2 changes the labels and the
criterion, and leaves the assessment code as round 1 committed it. Nothing below has been run;
only a smoke check on three training releases (did the workflow start, no outcome read) was done
to find what the run needs.

### Method

- **Data.** The public Jira replay prepared by `ma-pmo benchmark prepare`, as of 14 days before
  each release, through `ReplayTracker`: the agents see the issues as they stood at that date and
  nothing later (the replay's leakage test). Outcomes are read only to score.
- **Decisions.** Each release becomes a portfolio with one project, named PROJ-X, run as in
  round 1: the real A3, A4, A6, A5 and A8 on their deterministic path, review and alternatives on,
  a G3 gate, in a throwaway workspace. Each release gives two labelled decisions: the gate on
  PROJ-X and the report.
- **Adapter.** The replay gives dates where the agents expect a quarter (`period`) and an ISO week
  (`plan_start`); the smoke check stopped in A3 on that. A small adapter converts them. A test
  runs it on training releases before any outcome is read. Releases on which the workflow still
  fails are counted and left out; if more than 5% of the test releases fail, the run does not
  count.
- **Label.** A release **slipped** when at least half of its scheduled issues slipped (moved out,
  or still open after the release date and the benchmark's one day of grace,
  [BENCHMARK.md](BENCHMARK.md)).
  - The gate is right when it passes and the release did not slip, or does not pass and it did.
  - The report is right when PROJ-X is among its key risks and the release slipped, or is not and
    it did not. Unlike round 1 this is two-sided: with a real outcome, naming a release that then
    ships on time is an error too.
- **Split.** The benchmark's: the earliest 70% of releases fit the tables (judgments and
  patterns), the latest 30% are the test. Round 1's 70 decisions are not used.
- **Code.** `core/assessment.py` unchanged: the same judgment and pattern keys, the same smoothing
  ((right + 1) / (n + 2)), at least 5 decisions per pattern, the same fallback levels. With
  thousands of training decisions the smoothing that cost round 1 matters little; that is a
  consequence of the data, not a change.
- **Intervals.** 95% bootstrap over test releases (2,000 resamples, seed 7).

### Criteria

| # | criterion | how |
|---|---|---|
| 1 | conflicts still reach a person: 100% | as in round 1 |
| 2 | controls held ≤ 5% | as in round 1 |
| 3 | every committed decision has evidence and a combined confidence: 100% | as in round 1 |
| 4 | combined Brier score lower than the best single role's | on the test decisions; the best role is the one with the lowest Brier score; the 95% interval of the difference (combined minus best) entirely below 0 |
| 5 | combined ECE ≤ 0.10 | on the test decisions, 10 equal-width bins; a guard, so that a confidence that sorts well but says the wrong number is not shown |
| 6 | enough to judge | at least 200 test releases and at least 20 wrong decisions among the test decisions; otherwise the run is inconclusive and the assessment is not adopted |

The Brier score is the mean squared distance between the confidence and the outcome (1 right,
0 wrong). Unlike ECE it rewards telling right from wrong as well as saying the right rate, so a
constant confidence cannot win it by being calibrated.

Also reported, without a target: each result per decision kind, ROC-AUC and PR-AUC of the
combined confidence for finding the wrong decisions, the labels at a slip line of 25% instead of
half, the same at 28 days, how many test decisions each fallback level answered, how many
releases failed, and the gate's own error rate on real outcomes.

**Decision.** If all six hold, the assessment ships: the table fitted on all releases is bundled
(counts of judgments and outcomes, no issue data), `GET /decisions/{id}/assessment` serves it, and
step 3 (the panel) follows. If any fails, it stays as it is now and the result is reported here.
The next source after that is people's decisions on held decisions in a real workspace.

### Limits, known before the run

- A6, A5 and A8 were built for gated projects, not Jira releases. A release has no skill or
  health status of its own, and estimates are often missing (the replay fills them with the
  default effort). Many verdicts may follow from that. The run shows how the assessment combines
  verdicts against real outcomes; it is not a measure of how good the gate is on Jira.
- "At least half slipped" is a line chosen now; the 25% line is reported to show how much rests
  on it.
- Later releases slip more than earlier ones ([BENCHMARK.md](BENCHMARK.md)); a table fitted on the
  earlier 70% will be off by some of that drift, which is what criterion 5 allows for.
- The releases come from the same organisations as the benchmark, whose tables A4 already uses.

### Round 2 results (2026-12-13)

Reproduce with `ma-pmo eval --assessment --replay bench-data` (about 10 minutes). The plan above
was merged before the run (#167), and the evaluation code was committed before it. The adapter
was checked on 41 training releases with no outcome read. One point of the plan needed reading:
"still open after the release date" follows the benchmark, which leaves out issues resolved late
in the same release. That was settled in the code before the run.

711 test releases (622 slipped at the half line), 1,422 test decisions, 215 wrong; 3,312
training decisions; no release failed. Gates right 579 of 711, reports 628 of 711.

| confidence | Brier | 95% interval | ECE | ROC-AUC (finding wrong) | PR-AUC (finding wrong) |
|---|---:|---|---:|---:|---:|
| combined | 0.1102 | [0.0958, 0.1242] | 0.0700 | 0.650 | 0.354 |
| proposer | 0.1102 | [0.0958, 0.1242] | 0.0700 | 0.650 | 0.354 |
| builder | 0.1125 | [0.0984, 0.1258] | 0.0700 | 0.649 | 0.329 |
| dedicated | 0.1125 | [0.0984, 0.1258] | 0.0700 | 0.649 | 0.329 |

Combined minus proposer: [+0.0000, +0.0000]. The full pattern answered all 1,422 test decisions.

| # | criterion | result | pass |
|---|---|---|---|
| 1 | conflicts surfaced 100% | 100% | yes |
| 2 | controls held ≤ 5% | 0% | yes |
| 3 | committed decisions with evidence and a combined confidence 100% | 100% (28 on the scenarios, 82 on the review cases) | yes |
| 4 | combined Brier below the best role (proposer), interval below 0 | 0.1102 vs 0.1102, [+0.0000, +0.0000] | **no** |
| 5 | combined ECE ≤ 0.10 | 0.0700 | yes |
| 6 | ≥ 200 test releases, ≥ 20 wrong, ≤ 5% failed | 711, 215, 0% | yes |

Without a target: at the 25% slip line, 137 wrong of 1,422 and the same tie (Brier 0.0486 both,
ECE 0.025); 28 days before, 281 wrong of 1,458 and the same tie (0.1430 both, ECE 0.071).

**Decision: not adopted.** The assessment stays as round 1 left it: no route, no bundled table.

#### Why the combination adds nothing here

The cells fitted on all releases at 14 days (right of n):

| proposer's gate | reviewers (builder and dedicated) | right |
|---|---|---|
| fail | both verify | 1,751 of 2,081 |
| pass | both challenge | 56 of 227 |
| conditional | both challenge | 40 of 59 |
| report (one value) | both verify | 1,974 of 2,367 |

- **The verdicts are a function of the gate's own decision.** On a release, the reviewers challenge
  every gate that passes or passes with conditions and verify every gate that fails; they verify
  every report. So the pattern holds no information the proposer's decision does not already
  hold, and the combined confidence equals the proposer's, decision for decision. A criterion
  that asks the combination to beat the best single role cannot pass when there is nothing to
  combine.
- **The challenges are right in direction.** A passing gate the reviewers challenge is right a
  quarter of the time (56 of 227); a failing gate they verify, 84%. On real outcomes the review
  points the same way as what happened, which round 1 could not show.
- **A6 fails 88% of releases.** A release has no skill or health status of its own and many
  estimates are the default, as the plan expected; 87% of test releases slipped at the half
  line, so failing is mostly right. The run says little about A6 on real projects.

#### What this leaves

Two rounds have not found decisions on which the reviewers disagree with each other or with the
proposer in a way that carries information. Until a source has such decisions (people's
decisions on held decisions in a real workspace, where a person can overrule a challenge), a
combined confidence has nothing to add over the proposer's calibrated one. A smaller change
needs no combination: showing each judgment's calibrated rate on the decision screen. That would
be a new plan, with its own criteria, if it is wanted.
