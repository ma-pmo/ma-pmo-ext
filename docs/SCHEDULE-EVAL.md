# Probabilistic schedule: evaluation plan

**English | [한국어](SCHEDULE-EVAL.ko.md)**

Roadmap 16 ([#153](https://github.com/ma-pmo/ma-pmo-ext/issues/153)), step 1. Today the projects
page gives one forecast date (SPI) and a deterministic what-if. A PMO also wants to know how much
of the work will be done by the deadline, and how likely all of it is, as ranges. This document
fixes the model, the method and the criteria **before anything is built or measured**. Results are
added below the criteria, and the criteria do not change after the first run.

## What is forecast, and why not a finish date

The issue asks how many releases finish within their P80 and P50 dates. Before writing this
plan, the measure was checked on the **training split only** (the earliest 70% of releases; the
test split was not looked at). Of 1,679 training releases, only 31% ever finished all the work
scheduled at T, and for those the median finish was three years after the release. Jira teams
ship on a date and move the rest out. So "the date the scope is done" is mostly "never", and a
forecast of it would look right almost every time for no good reason.

The user chose a burn-up forecast instead: **how many of the open tasks will be done by the
deadline**, as P50 and P80, and **the chance that all of them will be**. P80 is the count reached
in 80% of the simulated runs. The same targets apply to it.

## Model (fixed before the first run)

**State of a task at T.** Done; in review (its status mentions review, resolved or verif, as in
`risk_features.py`); started (progress above 0); otherwise not started.

**Release profiles.** For each training release, and for each state, the share of its open tasks
never resolved, and the days from T to resolution of the others, kept as 21 points (the minimum,
the 5%, 10%, ..., 95% quantiles and the maximum). Resolution is the first time after T that the
issue is resolved, read from the resolution's own history as the benchmark does. Pooled profiles
per state, over every training task, fill in where a release has no task in a state. Profiles
are fitted at 14 and at 28 days before release. The product uses the set nearest to the days
left.

**Simulation.** 10,000 runs, seed 0. In each run one training release is drawn at random from
all collections, and every open task takes its days from that release's profile for its state:
a uniform draw decides whether it is never resolved, and otherwise gives its days by linear
interpolation between the 21 points. Drawing one release for all tasks of a run keeps the fact
that tasks of one team are slow or fast together. A task cannot finish before the tasks that
block it inside the same project at T: its finish is the later of its own days and theirs. The
result is the count done by the deadline, the chance all are done, and the P50 and P80 dates by
which all are done (or none, when that is not reached in 50% or 80% of the runs).

**In the product.** `ma-pmo benchmark fit-schedule DATA --out schedule-model.json` writes the
profiles from the training releases, as plain JSON. `MA_PMO_SCHEDULE_MODEL` points at it, and the
project page shows the forecast next to the SPI forecast and the what-if. Without the file
nothing changes. Nothing acts on the forecast: it is shown to people only.

## Method (fixed before the first run)

- **Data.** The Public Jira Dataset as prepared by `ma-pmo benchmark prepare`: usable releases
  (at least 20 tasks scheduled at T), as of 14 days before release.
- **Split.** The earliest 70% of releases by release date are the training set, as in the
  benchmark; the latest 30% are the test. Profiles come from the training set only.
- **Outcome.** The number of the release's tasks open at T that are resolved one day after the
  release date (the benchmark's outcome day), whatever their fix version by then.
- **Within P80, within P50.** Counts are whole numbers, so ties are split: with X the simulated
  count and a the actual one, PIT = P(X < a) + P(X = a) / 2. A release is within P80 when
  PIT ≥ 0.2 (it did at least as well as the P80 count), and within P50 when PIT ≥ 0.5.
- **One code path.** The benchmark reads each release through `ReplayTracker` and calls the same
  simulation function the project page calls.

## Criteria (fixed before the first run)

On the test releases, 14 days before release:

| # | Criterion | Target |
|---|---|---|
| 1 | releases within P80 | 75–85% |
| 2 | releases within P50 | 40–60% |

Both pass: adopted, and the project page shows the forecast when a model file is set. A criterion
that fails is reported with its cause; a fix is reported as a new run, next to the first, against
the same criteria.

Reported without a target: the same at 28 days, per collection, the chance that all tasks are
done against how often they were, and the time a forecast takes.

## Limits known before the run

- The profiles come from open-source Jira projects. A workspace's own history should replace them
  once it has enough; that is not in this step.
- Effort, assignees and resource load are not used. Step 3 brings in resource load.
- Within a run, tasks of the same state in a project are independent draws from the same
  release; a release with one very slow task is not reproduced as such.
- The dates the product shows are counted in calendar days, as the Jira history is.

The data is CC BY 4.0 (Montgomery, Lüders, Maalej, MSR 2022; see [BENCHMARK](BENCHMARK.md)). The
model file holds only quantiles derived from it, and is never committed to this repository.

## Results (2026-12-13)

Reproduce with `ma-pmo benchmark schedule DATA`. The plan above was committed before anything was
built, and the model and the evaluation before the first run.

### First run: not adopted

| k | train | test | within P80 | within P50 | mean chance all done | all done | s per forecast |
|---|---:|---:|---:|---:|---:|---:|---:|
| **14** | 1,679 | 720 | **76.7%** | **37.6%** | 1.4% | 1.5% | 0.62 |
| 28 | 1,710 | 734 | 75.6% | 40.5% | 1.8% | 1.2% | 0.81 |

| # | criterion | result | target | pass |
|---|---|---|---|---|
| 1 | releases within P80 | 76.7% | 75–85% | yes |
| 2 | releases within P50 | 37.6% | 40–60% | **no** |

The forecast is a little optimistic: 62% of test releases did fewer tasks by the deadline than the
P50 count. By collection the spread is wide (k = 14: Qt 60% within P80, MongoDB 96%). The chance
that all tasks are done is small and right on average (1.4% forecast, 1.5% observed).

The user chose to look for the cause inside the training releases only, fix it there, write the
fix down here before running again, and run the test once more.

### Looking for the cause in the training releases

Only training releases were used. Profiles were fitted on the first 80% of them (1,343) and the
last 20% (336) were forecast at k = 14 with 2,000 runs. The candidates and the rule to pick one
were fixed before this ran: A as in the first run; B, profiles from only the N latest fitting
releases, N = 200, 400 or 800; C, only releases with a similar number of open tasks (half to
twice). The one with the smallest |P80 share - 80%| + |P50 share - 50%| is picked.

| candidate | within P80 | within P50 |
|---|---:|---:|
| A, every release (first run) | 72.9% | 34.8% |
| **B, latest 200** | **79.5%** | **46.4%** |
| B, latest 400 | 78.6% | 44.6% |
| B, latest 800 | 78.0% | 42.6% |
| C, similar size | 70.8% | 35.7% |

The training releases show the same optimism as the test, so the cause is not the test set. The
later the profiles, the better: tasks were resolved more slowly in later years than in earlier
ones, and profiles from 2005 to 2015 make a 2018 release look faster than it was. Size does not
explain it.

**Fix, fixed before the second run:** profiles come from the 200 latest training releases at each
k (`RECENT = 200`), for the evaluation and for the model file. Nothing else changes: same test
releases, same 10,000 runs, same criteria.

### Second run: not adopted

| k | train (profiled) | test | within P80 | within P50 | mean chance all done | all done | s per forecast |
|---|---:|---:|---:|---:|---:|---:|---:|
| **14** | 1,679 (200) | 720 | **86.8%** | **52.6%** | 0.2% | 1.5% | 0.81 |
| 28 | 1,710 (200) | 734 | 85.6% | 58.3% | 0.6% | 1.2% | 0.73 |

| # | criterion | result | target | pass |
|---|---|---|---|---|
| 1 | releases within P80 | 86.8% | 75–85% | **no** |
| 2 | releases within P50 | 52.6% | 40–60% | yes |

The fix moved the middle into place and pushed the lower end too far: the P80 count is now too
cautious (86.8% of releases did at least that well), and the chance that all tasks are done is
now too low (0.2% forecast, 1.5% observed). On the inner validation the same profiles gave 79.5%,
so part of the gap is the test years being different again. Neither run meets both criteria, so
the forecast is **not adopted**. The test set has now been used twice; a third fix tried on it
would no longer be a fair test.

**Decision.** The user chose to take the forecast out of the product and keep the tools. The
project page card, `MA_PMO_SCHEDULE_MODEL` and `ma-pmo benchmark fit-schedule` are removed before
merging. `ma-pmo benchmark schedule DATA` and the simulation (`agents/schedule_mc.py`) stay, so
steps 2 and 3 can build on them and be measured the same way, on releases that were not used here.
