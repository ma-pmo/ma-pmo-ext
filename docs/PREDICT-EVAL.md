# Prediction in the product: evaluation plan

**English | [한국어](PREDICT-EVAL.ko.md)**

Roadmap 13 ([#150](https://github.com/ma-pmo/ma-pmo-ext/issues/150)), step 1. Whether A4 can score
each open task with a learned model, and show the probability that it misses its deadline, instead
of the three-value rule table it uses today. This document fixes the questions, the method and the
criteria **before any model is fitted or any number is computed**. Results are added below them;
the criteria are not changed after the first run.

## Why

The benchmark ([BENCHMARK.md](BENCHMARK.md)) already compares A4's rule signals with a random
forest on the issue-delay literature's features. Fourteen days before release:

| scorer | PR-AUC [95% CI] | ROC-AUC | ECE |
|---|---|---|---|
| A4 rule signals (`a4_signals`) | 0.881 [0.866, 0.894] | 0.670 | 0.223 (0.070 calibrated) |
| forest | 0.964 [0.957, 0.970] | 0.858 | 0.039 |

The forest never runs in the product. It is fitted inside `ma-pmo benchmark run` and thrown away.

## What the product can see

The forest's features come from the full issue history in the Public Jira Dataset. The product
reads trackers through the tracker contract (`get_portfolio_status`). Today the connectors
(Jira, Linear, GitHub) fetch status, creation date, due date, estimate, links and labels. They do
not fetch assignee, priority, issue type or any change history.

| forest feature | from the tracker contract |
|---|---|
| `started`, `days_left`, `age_days`, `blocked_by_open`, `blocks`, `release_open`, `release_open_share`, `has_estimate` | yes |
| `in_review` | yes, from the status name (Jira, Linear); GitHub has none |
| `has_assignee`, `assignee_load`, `priority`, `bug`, `feature`, `task` | after the connectors fetch these fields (one field each, no extra calls) |
| `since_status_days` | Jira only (`statuscategorychangedate`); not Linear or GitHub without history calls |
| `status_changes`, `reschedules` | only from change history (one extra call per issue); **not used** |

So the model that can run in the product is not the benchmark's forest. Measuring the benchmark's
forest and shipping a different one would report a number the product never reaches.

The Hugging Face model `ma-pmo/release-slip-baseline` has the same problem: its v2 features include
history and the organisation's past slip rate. It stays a research reference.

## Method (set before the first run)

- **Model.** A random forest with the benchmark's settings (200 trees, at least 20 issues per
  leaf, seed 0) on the **contract features**: the forest's features without `status_changes`
  and `reschedules`. `since_status_days` is included. Where a tracker cannot supply it, the
  model is not used (see Fallback).
- **One code path.** Features are computed from the project the tracker returns: the same
  function in the benchmark and in A4. In the benchmark that project comes from `ReplayTracker`,
  extended to carry `in_review`, assignee, priority, type and the last status change as of T. A
  test checks that changing anything after T changes no feature, as the benchmark's leakage test
  does.
- **Data and split.** The Public Jira Dataset replay as prepared by `ma-pmo benchmark prepare`,
  as of 14 days before each release. The earliest 70% of releases train, and the latest 30% are
  the test. This is the split the benchmark, the A4 table and the trust evaluation used.
- **Calibration.** None beyond the forest's own probabilities, so the result is comparable with
  the benchmark's forest row. If ECE fails, isotonic calibration on the last 20% of the training
  releases is a later change, measured again on the same test.
- **Fallback.** A task without the required fields, a tracker without them, or no model file:
  A4 keeps the calibrated rule table (`a4_calibration.json`) and records the fallback.
- **The model file.** `ma-pmo benchmark fit-a4` fits the model on the training releases and
  writes it with the training data's fingerprint, the feature list and the scikit-learn version.
  The model file is shipped only if the criteria pass. Loading it needs the `predict` extra
  (scikit-learn); without it A4 falls back.

## Criteria (set before the first run)

On the test releases, 14 days before release. These are the targets Roadmap 13 stated, plus a
comparison with what A4 does today.

| criterion | target |
|---|---|
| PR-AUC, all test issues | at least 0.95 |
| ECE, all test issues | at most 0.05 |
| against A4's calibrated rule table | PR-AUC higher, with the 95% bootstrap interval of the difference (resampling releases) entirely above 0 |
| leakage | none (the test above) |
| risk-controlled alerts | at the threshold chosen by `HITL_RISK_ALPHA` = 0.15 on the last 20% of the training releases, the mean error rate per test release of the alerts committed without a person is at most 0.15 |

The last criterion uses release-level errors, because wrong alerts cluster by release (book note
13: all 37 wrong alerts among the 112 most confident came from one release).

Also reported, without a target: the same at 28 days, ROC-AUC, Brier, PR-AUC on started issues
and per organisation, the forest without `since_status_days` (what Linear and GitHub users get),
and how many alerts would be committed without a person.

**Decision.** If all five hold, the next PRs follow: the connectors fetch the new fields, A4 scores
with the model, and the screens show the probability and its three largest reasons (Roadmap 13,
step 2). If any fails, the model stays behind a setting that is off by default, A4 keeps the rule
table, and the result is reported here as it is.

## Results

Reproduce with `ma-pmo benchmark predict bench-data --out predict.json` (about 2 minutes).
14 days before release: trained on 1,656 releases (93,646 issues), tested on the latest 711
releases (41,648 issues). No labelled issue lacked features.

| scorer | PR-AUC [95% CI] | ROC-AUC | Brier | ECE |
|---|---|---|---|---|
| **forest on tracker features** | **0.961** [0.954, 0.968] | 0.849 | 0.105 | **0.043** |
| same, without `since_status_days` (Linear, GitHub) | 0.959 [0.951, 0.966] | 0.838 | 0.109 | 0.045 |
| A4's calibrated table (today) | 0.883 [0.868, 0.895] | 0.675 | 0.133 | 0.070 |

Leaving out the change history costs little: the benchmark's forest with it had 0.964.

| criterion | result |
|---|---|
| PR-AUC at least 0.95 | pass: 0.961 |
| ECE at most 0.05 | pass: 0.043 |
| above A4's calibrated table | pass: +0.079, interval [+0.070, +0.087] |
| leakage | pass: `test_tracker_features_ignore_everything_after_t`; features equal the benchmark's history features where both exist |
| committed alerts, error per release at most 0.15 | **fail**: no threshold found, so no alert would be committed without a person |

**Decision: not adopted as A4's default.** One criterion failed, so the model stays behind a
setting that is off by default and A4 keeps its calibrated table, as fixed above.

Why the last criterion failed. Among the calibration releases' highest scores the errors are
few: 0 of the top 50, 2 of the top 100, 85 of the top 1,000 (8.5%). But
`core/risk_control.threshold` tests one confidence value at a time, from the highest down, and
stops at the first that fails. With A4's table there are three values with thousands of issues
each. With a continuous score the first value holds one issue, whose upper bound (no errors in
one, δ = 0.1) is 0.9, so the search stops at once. The method, not the model, gave no threshold.
The errors also cluster: 70 of the 85 errors in the top 1,000 come from one Apache release,
as in book note 13.

Also measured, without a target:

- 28 days before release: forest 0.929 [0.904, 0.946], ECE 0.036; A4's table 0.833.
- Issues already started (9,868): forest 0.862, A4's table 0.621.
- Informative releases (some issues slip, some do not): forest 0.890.
- Per organisation (at least 200 test issues): RedHat 0.966, Apache 0.971, Qt 0.932,
  Hyperledger 0.913, IntelDAOS 0.880, MongoDB 0.829, MariaDB 0.779. Jira's own tracker: 0.025
  against 0.034 for the table, on 236 issues of which almost none slipped.
- Largest feature importances: days since the last status change 0.33, age 0.24, open issues in
  the release 0.13, their share 0.10, started 0.06, assignee load 0.05.

**Next.** A second round needs a threshold method for continuous scores, fixed before it runs:
candidate thresholds on a coarse grid, each step large enough to be tested, and errors counted
per release (book note 13, as `release-slip-triage` does). It will be a new section with its own
criteria. The results above stay as they are.

## Round 2: a review threshold for continuous scores (set before it runs)

Round 1's fifth criterion failed because the threshold search stops at the first single-issue
score. Round 2 changes only how the threshold is chosen. The model, the features, the data, the
split and the other four results stay as in round 1; the run recomputes them with the same seed
and reports them again.

### Method

Release-level Learn then Test (Angelopoulos et al. 2021), as `ma-pmo/release-slip-triage` uses
it, for A4's alerts (an alert says a task will slip; it is wrong if the task made it):

1. Split the training releases by date: the earliest 80% fit a forest, the latest 20% calibrate
   (as in round 1).
2. **Candidates without labels.** The candidate thresholds are the scores at which 5%, 10%, …,
   100% of the fit split's issues would be alerted, read from the fitted forest's scores on the
   fit split. No calibration label is used to choose them.
3. **Release as the unit.** For a candidate τ, the risk is the error rate among alerts with
   score ≥ τ, averaged over the calibration releases that have at least one such alert.
4. **Test every candidate.** Each candidate's null "risk > α" is tested with Hoeffding's bound
   over the n releases with an alert, p = exp(−2 n (α − risk)²), at level δ / 20 (Bonferroni over
   the 20 candidates). The lowest candidate that passes is kept. α = 0.15 and δ = 0.1, the values
   round 1 used.
5. If none passes, no alert is committed without a person (as in round 1).

### Criteria

On the test releases, 14 days before release:

| criterion | target |
|---|---|
| a threshold is found | yes, and at least one test alert is committed without a person |
| committed alerts, mean error rate per test release | at most 0.15 |
| round 1's first four criteria | still pass (same model, same seed) |

Also reported, without a target: the share of test issues committed without a person and the
error rate per release, each with a 95% bootstrap interval over releases; the chosen candidate;
the same at 28 days; and round 1's method on A4's calibrated table, for comparison.

**Decision.** If all hold, the model is adopted as A4's scorer where a tracker supplies the
fields, with this threshold method for `HITL_RISK_ALPHA`, in the following PRs (connectors fetch
the fields, A4 scores with the model, screens show the probability and its reasons). The
guarantee assumes releases are exchangeable; the test period is later than calibration, so it is
checked on test rather than assumed. If a criterion fails, the result is reported here and A4
keeps its calibrated table.

### Round 2 results

Same run as round 1 (`ma-pmo benchmark predict`); round 1's numbers came out identical.

| criterion | result |
|---|---|
| a threshold is found, at least one alert committed | **fail**: no candidate passed, nothing committed |
| committed alerts, error per test release at most 0.15 | **fail** (nothing committed) |
| round 1's first four criteria | pass |

**Decision: not adopted as A4's default.** A4 keeps its calibrated table.

Why. The model's alerts are mostly right at every candidate, measured per calibration release:

| alerted share of fit split | releases with an alert | mean error per release | Hoeffding p (needed ≤ 0.005) |
|---|---|---|---|
| 15% | 51 | 0.047 | 0.34 |
| 30% | 168 | 0.062 | **0.073** (lowest) |
| 50% | 291 | 0.095 | 0.17 |
| 70% | 329 | 0.116 | 0.47 |
| 85% | 332 | 0.145 | 0.99 |

The error rates are well under α = 0.15, but 332 calibration releases are too few for
Hoeffding's bound to show it at δ / 20 = 0.005. The release-level guarantee needs more releases
than the benchmark's calibration period has (book note 13 found the same: 330 releases could not
guarantee anything stricter than α = 0.2). This is a limit of the data size, not of the model.

Side finding, about the product today. Round 1's method on A4's calibrated table (the threshold
`HITL_RISK_ALPHA` = 0.15 sets now) commits 31,887 of the test alerts, with a pooled error rate of
0.107 but a mean error **per release** of 0.162, above 0.15. The issue-level guarantee holds
across issues and fails per release, because errors cluster. `HITL_RISK_ALPHA` is off by
default; its documentation should say the bound is per issue, not per release.

**What can follow without new criteria:** the model can be offered behind a setting that is off
by default, with every alert still going to a person, as round 1's decision said. Showing its
probability on the screens, or committing alerts without a person, needs a new round with its
own criteria fixed first (for example a larger calibration period or α = 0.2).

## Using the model

Following the decision above, the model is offered behind a setting that is off by default.

```bash
ma-pmo benchmark fit-a4 bench-data --out a4_model.json   # the evaluated model, about 2 minutes
export MA_PMO_A4_MODEL=a4_model.json
```

With `--offsets` the model is fitted on rows 7 to 42 days before each release, so that review
alternatives that move a deadline get a chance of slipping ([ALT-RISK-EVAL](ALT-RISK-EVAL.md)).
Its quality at 14 days is the same (PR-AUC 0.961, ECE 0.047); the file is about 65 MB.

- The file is plain JSON (the trees' splits and leaf probabilities, about 14 MB), with what it was
  fitted on in `meta`. Loading it needs neither pickle nor scikit-learn. On 2,000 test issues its
  scores differ from scikit-learn's by at most 6 × 10⁻⁷.
- A4 uses it for a project when every task carries the fields the model reads. The Jira connector
  now fetches them in the same request. Linear and GitHub do not, so A4 keeps its calibrated
  table there, as it does when the file cannot be read; the fallback is traced.
- Jira gives the date the status *category* last changed, not every status change, so
  `since_status_days` there can be longer than in the benchmark. Its effect on accuracy has not
  been measured on real Jira sites.
- An alert the model scores reports the model's probability as its confidence and **always goes
  to a person** (`human_gate_required`), whatever the confidence and whatever
  `HITL_RISK_ALPHA` says.
- The file is not shipped with MA-PMO: fit it from the benchmark (`ma-pmo benchmark prepare`).

Example, a real replayed release 14 days before its date (Spring 5.1 RC2, 26 open issues, three
stalled): the model gives the stalled tasks 0.70. Half of the release's issues were moved out.

## What the screens show (roadmap 13, step 2)

Every risk A4 stores now carries its assessment (column `risk.assessment`, migration
`0023_risk_assessment`). The overview, the project list and page, and the RAID log show it.

- **Chance of slipping**: the confidence A4 already reported, from whichever scorer was used.
- **Interval**:
  - With the calibrated table, it is the mean of the 95% intervals of the kinds of task the
    alert rests on (blocked, stalled, moving), from `fixtures/a4_calibration.json`.
  - With the model, `fit-a4` now writes `meta.reliability`. For each tenth of the score, it
    records how many test issues fell there, the share that slipped, and that share's 95%
    Wilson interval. The screen shows the mean of those shares, and of their intervals, over the
    tasks the alert rests on.
  - An older model file has no such table, so no interval is shown for it.
- **Why**:
  - With the table, how many tasks of each kind the alert rests on, and that kind's slip rate.
  - With the model, the three features that moved the score most, averaged over the same
    tasks, with their mean values. Each feature's share comes from following every tree's path
    and adding up how much each split on that feature changed the slip rate (Saabas's
    decomposition). The root rate plus these shares is the score exactly; a test checks this.
    The shares say what the model used, not what caused the slip.

The model's test-split reliability (`fit-a4` on the benchmark data, 41,648 test issues):

| score | issues | slipped | 95% interval |
|---|---|---|---|
| 0.1–0.2 | 338 | 16.9% | 13.2–21.2% |
| 0.2–0.3 | 1,187 | 32.5% | 29.9–35.2% |
| 0.3–0.4 | 1,623 | 38.1% | 35.7–40.5% |
| 0.4–0.5 | 1,900 | 44.9% | 42.7–47.1% |
| 0.5–0.6 | 2,271 | 60.4% | 58.3–62.4% |
| 0.6–0.7 | 3,087 | 72.1% | 70.5–73.7% |
| 0.7–0.8 | 4,899 | 81.8% | 80.7–82.8% |
| 0.8–0.9 | 10,725 | 91.3% | 90.8–91.8% |
| 0.9–1.0 | 15,618 | 97.5% | 97.2–97.7% |

No test issue scored below 0.1.

The same Spring 5.1 RC2 release as above, 14 days out: the alert rests on 21 stalled tasks.
- **Model**: 0.70. Test issues with the same scores slipped 75% of the time (74–76%).
- **Reasons**:
  - 26 open issues in the release lowered the score by 9 points.
  - Not started raised it by 2 points.
  - A mean age of 178 days lowered it by 2 points.
- **Table**: 0.82 (81.6–82.2%), from 21 stalled tasks.

The demo tracker has no fields for the model, so the public demo shows the table's assessment.
