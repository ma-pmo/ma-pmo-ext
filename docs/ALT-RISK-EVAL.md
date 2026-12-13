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
