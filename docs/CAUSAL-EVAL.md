# Causal risk evaluation

**English | [한국어](CAUSAL-EVAL.ko.md)**

A4 knows which signals go together with a slip: a task that is blocked, not started or
unassigned two weeks before its release slips more often. A project manager needs to know
something else: if the blocker is cleared, the task started or the task assigned, how much
less likely is the slip? This document fixes the questions, the method and the criteria
**before any estimate is computed**. The estimates and the code follow in a later change:

```bash
ma-pmo benchmark causal bench-data --out causal.json
```

## Questions

On the public Jira benchmark ([BENCHMARK.md](BENCHMARK.md)), for every issue scheduled for a
release, as the tracker stood 14 days before the release date (`T`), three questions:

| treatment at T | defined as | what a PMO would do about it |
|---|---|---|
| blocked | `blocked_by_open` > 0: another open issue blocks it | clear the blocker |
| not started | `started` = 0: still in a not-started status | start it |
| unassigned | `has_assignee` = 0 | assign it |

For each, the estimand is the **average effect on the probability of slipping**, in percentage
points: the slip rate if every issue had the treatment minus the rate if none had it. An issue
slips if it is not resolved by its release date (the benchmark's labels, `run.py`).

`reschedules` is not a treatment. An issue is usually moved because it is already late, so
it is part of the outcome more than a cause.

## Method

- **Adjustment set.** The covariates are things fixed before the treatment, or not caused by
  it:
  - `priority`;
  - issue type (`bug`, `feature`, `task`);
  - `age_days`;
  - `blocks` (how many issues it blocks);
  - `has_estimate`;
  - the release's open issues (`release_open`, `release_open_share`);
  - the organisation, one-hot.

  Excluded, because the treatment can cause them:
  - status-derived features (`in_review`, `since_status_days`, `status_changes`);
  - the other treatments;
  - `assignee_load`;
  - `days_left`, which is the same for every issue at T.
- **Estimator.** Augmented inverse probability weighting (AIPW), with 5-fold cross-fitting.
  Both the propensity and the outcome model are scikit-learn's histogram gradient boosting with
  default settings and seed 0. Propensities are clipped to [0.01, 0.99].
- **Overlap.** Issues whose propensity falls outside [0.05, 0.95] are left out of the estimate;
  how many is reported.
- **Uncertainty.** A 95% interval from the influence function, with standard errors clustered by
  release (issues of the same release are not independent).
- **For comparison.** The naive difference in slip rates between treated and untreated issues,
  with no adjustment.

## Criteria (set before any estimate)

A treatment's effect counts as **supported** only if all of these hold:

| check | passes when |
|---|---|
| overlap | at least 90% of issues have a propensity within [0.05, 0.95] |
| balance | after weighting, every covariate's standardized mean difference is below 0.1 in absolute value |
| placebo | with the treatment shuffled within each release, the estimate's 95% interval contains 0 and the estimate is under 1 percentage point in absolute value |
| stability | leaving out one organisation at a time, every estimate has the same sign as the full one |
| precision | the 95% interval excludes 0 |

**Decision.** Only supported effects can be shown to people (step 3 of the plan: A4's alerts
saying what would help, with the estimate and its interval). Effects that are not supported are
reported, labelled as such, and not used. Passing these checks does not prove a cause. Effort,
skill and team history are not in the data, and they can confound all three treatments. A
supported effect is an estimate that survived the checks, and is reported as that.

Nothing in the method or the criteria changes after the first estimate. If something has to,
the change, its reason and the result under both versions are reported.

## Results

135,294 issues in 2,367 releases of 15 organisations, 14 days before release. 79.8% of them
slipped. Effects are in percentage points of the chance of slipping.

| treatment | issues treated | naive difference | AIPW estimate | 95% interval | overlap | worst balance (SMD) | placebo | stability | supported |
|---|---:|---:|---:|---|---:|---|---:|---|---|
| blocked | 1,236 | −5.0 | +5.1 | −0.6 to +10.9 (fail) | 1.3% (fail) | `release_open` 0.396 (fail) | +1.9 (fail) | fail | **no** |
| not started | 112,940 | +25.1 | +18.0 | +15.5 to +20.4 | 89.7% (fail) | 0.053 | +4.3 (fail) | pass | **no** |
| unassigned | 40,873 | +8.3 | +6.9 | +5.5 to +8.3 | 94.6% | 0.040 | +1.6 (fail) | pass | **no** |

**Decision.** No effect is supported, so step 3 (A4's alerts saying what would help) is not
built on these estimates.

What the numbers mean:

- **The placebo fails for all three, and this is the main finding.**
  - The placebo shuffles a treatment within each release. That keeps each release's share of
    treated issues and removes any link to the individual issue, so its effect should be 0.
  - It comes out at +1.6 to +4.3 points. Releases with many unstarted or unassigned issues
    slip more as a whole, and the adjustment set (the release's open issues among it) does not
    capture what makes those releases different.
  - The real estimates carry the same release-level confounding. They are likely too high by
    about as much as the placebo shows.
- **Blocked issues are too rare and too different to estimate.** Only 1,236 issues were
  blocked by an open issue at T. For almost all of them the model could predict the block, so
  1.3% of issues fall in the overlap region. The estimate's sign also changes when some
  organisations are left out.
- **Not started fails overlap narrowly** (89.7% against 90%), and its placebo is the largest
  (+4.3).
- **Unassigned passes overlap, balance, stability and precision.** It fails only the placebo.
  Its estimate (+6.9, interval +5.5 to +8.3) is larger than the placebo (+1.6), but the
  criteria do not allow subtracting one from the other.
- **The naive differences mislead.** For blocked issues the naive difference has the opposite
  sign (−5.0) to the adjusted estimate, and for not-started issues it is 7 points larger.

What would make a next attempt worth it: a design that compares issues within the same
release (release fixed effects, or matching within releases), which is what the placebo points
at. Its method and criteria would have to be set again before it runs.

Step 3's what-if for a task's delay through the dependency graph (critical-path arithmetic,
not an estimate from data) does not depend on these results and can still be built.
