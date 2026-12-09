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

Not run yet.
