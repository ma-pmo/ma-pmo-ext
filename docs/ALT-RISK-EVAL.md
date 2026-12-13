# Risk of each alternative: evaluation plan

**English | [한국어](ALT-RISK-EVAL.ko.md)**

Roadmap 14 ([#151](https://github.com/ma-pmo/ma-pmo-ext/issues/151)), step 2. When review
alternatives are on, A8 offers a person something else to decide on a challenged gate
([REVIEW.md](REVIEW.md#alternatives)). This step asks whether each alternative can carry the chance
that the project still slips if it is chosen, scored with roadmap 13's model
([PREDICT-EVAL](PREDICT-EVAL.md)). This document fixes the method and the criteria **before
anything is fitted or measured**. Results are added below them; the criteria are not changed
after the first run.

## Why, and what stands in the way

An alternative today says what to do and what it rests on, not what it would change. A person
choosing between "move the deadline to W14" and "add 12 h a week" has to guess which one helps.

Three kinds of alternative exist, and only one has an outcome the data can check:

| alternative | what changes | can the replay check it |
|---|---|---|
| `move_deadline` | the deadline | yes: whether each open issue was done by the later date is in its history |
| `add_capacity` | hours of a skill a week | no: the replay has no record of added people, and the model has no capacity input |
| `conditional_on_mitigation` | nothing until the mitigation happens | no: whether a mitigation was carried out is not in the data |

The model roadmap 13 fitted (`ma-pmo benchmark fit-a4`) cannot score a deadline move either. It
is fitted 14 days before each release only, so `days_left` is 14 in every training row and the
trees never split on it: moving the deadline would not change a single score. So this step needs
a model fitted at several distances from the deadline.

## What an alternative would show

- `move_deadline`: for each open task, the chance it is not done by the new deadline, and the
  project's mean, next to the same at the current deadline.
- `add_capacity`, `conditional_on_mitigation`: **not estimated**, with the reason, and the chance at
  the current deadline as "if nothing changes".
- Without the model file, or for a project whose tasks lack the fields the model reads: not
  estimated, with the reason, as A4 falls back today.

Alternatives stay off by default (`MA_PMO_REVIEW_ALTERNATIVES`), and the model stays behind
`MA_PMO_A4_MODEL`. Nothing about what commits or what is held changes.

## Method (set before the first run)

- **Model.** The forest of roadmap 13 (200 trees, at least 20 issues per leaf, seed 0, the
  contract features), fitted on rows taken at 7, 14, 21, 28 and 42 days before each training
  release, pooled, so that `days_left` varies. Labels as in the benchmark (slipped from the
  release).
- **Split.** The benchmark's: the earliest 70% of releases train, the latest 30% are the test
  (711 releases at 14 days).
- **The alternative's score.** On a test release at T, 14 days before its date D, a deadline moved
  by d days is scored by the same issue's features at T with `days_left` = 14 + d. d is 0, 7, 14
  and 28, so 14 + d stays inside the fitted range (7 to 42).
- **The alternative's outcome.** An issue is *not done by D + d* when it is not resolved by D + d
  plus the benchmark's one day of grace, in any version. At d = 0 the benchmark's own label is
  also reported.
- **Intervals.** 95% bootstrap over test releases (1,000 resamples, seed 7).

## Criteria (set before the first run)

| # | criterion | how |
|---|---|---|
| 1 | nothing lost at the current deadline | at d = 0 with the benchmark's label: PR-AUC ≥ 0.95 and ECE ≤ 0.05, the targets roadmap 13 set |
| 2 | the score responds to the deadline | the mean score over test issues falls at each step d = 0, 7, 14, 28 |
| 3 | it ranks issues for a moved deadline | ROC-AUC ≥ 0.75 for *not done by D + d*, at each d = 7, 14, 28 |
| 4 | it says the right rate for a moved deadline | ECE ≤ 0.10 for *not done by D + d*, at each d = 7, 14, 28 |
| 5 | alternatives stay opt-in | REVIEW-EVAL: the four conditions without alternatives give the same results as before; with them, conflicts surfaced 100% and controls held ≤ 5% |
| 6 | every alternative says something | on the REVIEW-EVAL cases with alternatives on, every alternative has a score or a reason it has none: 100% |

**Decision.** If all six hold, alternatives carry their risk in the decision record, the approval
item and the API, `ma-pmo benchmark fit-a4 --offsets` writes the model, and a file fitted that
way serves A4 as before. If any fails, alternatives stay as they are and the result is reported
here.

## Limits, known before the run

- **The outcome of a later deadline is not what a moved deadline would give.** The teams shipped
  on D. After it, unfinished issues were moved out and often waited, so fewer were done by D + d
  than would have been under a real move. The observed rate is an upper bound on "not done", and
  criterion 4 may fail for that reason rather than the model's. The direction of any error is
  reported.
- Releases are not gated projects, as in [ASSESS-EVAL](ASSESS-EVAL.md) round 2; this measures the
  score, not the gate.
- The demo portfolio's tasks lack the fields the model reads, so on the demo a moved deadline shows
  "not estimated". A replayed release is the example that can show a score.
- Two of the three kinds of alternative get no score. That is the data, not a choice: a number
  for them would have nothing to be checked against.

## Results (2026-12-13)

Reproduce with `ma-pmo benchmark alt-risk bench-data` (a few minutes). The plan and the code
were committed before the run. The first attempt stopped before fitting (the wrong feature list
was imported), with no number computed; it was fixed and run once. One point needed reading:
for the moved deadlines the population is every issue open at T, including those the benchmark
leaves out as resolved late in the same release, since those are the issues a later deadline
could catch. That was written in the code before the run.

Fitted on 1,656 training releases (rows: 71,696 at 7 days, 93,646 at 14, 90,231 at 21, 83,721
at 28, 72,594 at 42). Test: 711 releases; 41,648 benchmark rows at 14 days; 42,731 issues open
at T.

At the current deadline (benchmark label): PR-AUC 0.961 [0.954, 0.968], ROC-AUC 0.849,
Brier 0.105, ECE 0.047.

| deadline moved by | mean score | observed not done | ROC-AUC [95%] | ECE [95%] |
|---|---:|---:|---|---|
| 0 days | 0.780 | 0.811 | 0.831 [0.815, 0.846] | 0.032 [0.024, 0.043] |
| 7 days | 0.760 | 0.779 | 0.828 [0.814, 0.842] | 0.026 [0.020, 0.035] |
| 14 days | 0.748 | 0.757 | 0.828 [0.814, 0.841] | 0.027 [0.022, 0.037] |
| 28 days | 0.736 | 0.724 | 0.827 [0.814, 0.841] | 0.033 [0.026, 0.044] |

| # | criterion | result | pass |
|---|---|---|---|
| 1 | PR-AUC ≥ 0.95, ECE ≤ 0.05 at the current deadline | 0.961, 0.047 | yes |
| 2 | mean score falls at each step | 0.780, 0.760, 0.748, 0.736 | yes |
| 3 | ROC-AUC ≥ 0.75 at d = 7, 14, 28 | 0.828, 0.828, 0.827 | yes |
| 4 | ECE ≤ 0.10 at d = 7, 14, 28 | 0.026, 0.027, 0.033 | yes |
| 5 | alternatives stay opt-in | `ma-pmo eval --review`: every rate of the five conditions as before (only run times differ) | yes |
| 6 | every alternative says something | 32 of 32 alternatives on the review cases: a reason each (without the model: the scorer is off; with it: the demo tasks lack the fields) | yes |

**Decision: adopted, behind both settings.** Alternatives carry their risk in the decision record,
the approval item and the API. A number appears only when alternatives are on
(`MA_PMO_REVIEW_ALTERNATIVES`), the learned scorer is on (`MA_PMO_A4_MODEL`) with a file fitted by
`ma-pmo benchmark fit-a4 --offsets`, and the project's tasks carry the fields the model reads.
Otherwise the alternative says why there is no number.

### What the numbers show

- **The score moves the right way, but by less than what happened.** Moving the deadline 28 days
  lowers the mean score by 0.044; the observed share not done fell by 0.087. The model is
  optimistic at the current deadline (0.780 against 0.811 not done in this population) and
  slightly pessimistic at 28 days (0.736 against 0.724), so ECE stays low at every step while the step
  itself is about half its size. A person comparing alternatives sees a change of a few points.
- **Ranking does not depend on the move.** ROC-AUC is 0.83 at every d: the model sorts the issues
  by how stuck they are (days since the last status change and age carry over half of its
  importance), and a moved deadline shifts all of them by about the same amount. Criterion 3
  shows the score still ranks for a later date; it does not show that it ranks the move itself.
- **Criterion 6 holds without a single number on the demo.** The demo's tasks lack the fields the
  model reads, so every alternative there gives its reason. On replayed releases the number
  appears, for example (14 days before release, mean over the open tasks):

  | release | open | now | moved 14 days | observed not done: on the date, 14 days later |
  |---|---:|---:|---:|---|
  | RedHat WFLY 22.0.0.Alpha1 | 27 | 0.69 | 0.68 | 0.85, 0.78 |
  | RedHat Kogito Tooling 0.8.0 | 23 | 0.71 | 0.70 | 0.87, 0.83 |
  | Apache NLPCRAFT 0.7.2 | 22 | 0.72 | 0.69 | 0.91, 0.82 |

- The limit stated before the run holds in direction: after the release date unfinished issues
  were often moved out and waited, so the observed drop is likely smaller than a real move would
  give, which makes the model's small step look even smaller next to a real one.
