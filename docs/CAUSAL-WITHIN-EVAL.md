# Causal effects within a release: evaluation plan

**English | [한국어](CAUSAL-WITHIN-EVAL.ko.md)**

Roadmap 17 ([#154](https://github.com/ma-pmo/ma-pmo-ext/issues/154)), step 1. The first causal
evaluation ([CAUSAL-EVAL](CAUSAL-EVAL.md)) supported no effect. Its placebo failed for every
treatment (+1.6 to +4.3 points): releases with many unstarted or unassigned issues slip as a
whole, and the comparison picked that up. This design compares issues **only with other issues of
the same release**, so whatever a release shares is taken out. This document fixes the design and
the criteria **before any estimate is computed**. The code comes with it. The estimates are step 2,
in a later change, and the criteria do not change after them.

```bash
ma-pmo benchmark causal-within bench-data --out causal-within.json
```

## Questions (unchanged)

On the public Jira benchmark ([BENCHMARK.md](BENCHMARK.md)), every issue scheduled for a release,
as the tracker stood 14 days before the release date (T), with its benchmark label (slipped or
not), and the same three treatments at T:

| treatment | defined as | what a PMO would do about it |
|---|---|---|
| blocked | another open issue blocks it | clear the blocker |
| not started | still in a not-started status | start it |
| unassigned | no assignee | assign it |

The effect is in percentage points of the chance of slipping.

## Design (fixed before any estimate)

- **Estimator.** A linear probability model with **release fixed effects**: slipped (0 or 1) on
  the treatment and the issue covariates, with one intercept per release. It is fitted by
  subtracting each release's mean from every variable and running least squares on what is
  left, so only differences between issues of one release inform the estimate.
- **Covariates.** The issue-level part of the first adjustment set: `priority`, issue type (`bug`,
  `feature`, `task`), `age_days`, `blocks` and `has_estimate`. The release-level covariates
  (`release_open`, `release_open_share`) and the organisation are constant within a release,
  so the fixed effects already hold them. The same features stay out as before, because the
  treatment can cause them.
- **Uncertainty.** A 95% interval from standard errors clustered by release (CR1 small-sample
  correction).
- **What it estimates.** A weighted average of the within-release effects, with more weight on
  releases where the treatment is split more evenly. Releases where every issue has the
  treatment, or none does, add nothing. This is not the same estimand as the first evaluation's
  average effect, and the report says so.
- **For comparison.** The naive difference, and the first evaluation's AIPW estimate.

## Criteria (fixed before any estimate)

The same five checks, rewritten for this design. A treatment's effect is **supported** only if all
of them hold:

| check | passes when |
|---|---|
| overlap | at least 90% of issues are in releases that have both treated and untreated issues, with the treated share between 5% and 95% |
| balance | within releases, every covariate's standardized mean difference between treated and untreated issues is below 0.1 in absolute value |
| placebo | with the treatment shuffled within each release, the estimate's 95% interval contains 0 and the estimate is under 1 point in absolute value |
| stability | leaving out one organisation at a time, every estimate has the same sign as the full one |
| precision | the 95% interval excludes 0 |

For balance, each covariate has its release mean subtracted first. The difference of the treated
and untreated means of what is left is divided by the pooled standard deviation of the raw
covariate. Only issues in the releases that count for overlap are used.

**Decision.** Only supported effects may go on to step 3, where A4's alerts would say what would
help, with the estimate and its interval. Effects that are not supported are reported, labelled as
such, and not used. If none is supported, that is the result. Passing the checks does not prove a
cause: effort, skill and how the issue was chosen for the release still differ between issues of
one release.

## Limits known before any estimate

- The within-release placebo now mostly checks the estimator. Release-level confounding is taken
  out by design, so shuffling within a release should give about 0 whatever the truth is. It does
  not test confounding between issues of one release. That confounding remains possible: in a
  release, the issues nobody has started may be the ones nobody thinks matter.
- A linear model can give probabilities outside 0 and 1 for single issues. Only the average
  difference is used.
- Blocked issues were 1,236 of 135,294 in the first evaluation. Few releases may have both
  blocked and unblocked issues, and overlap may fail again.

## Results (2026-12-14)

Reproduce with `ma-pmo benchmark causal-within DATA`. The design, the criteria and the code were
merged before this ran ([#175](https://github.com/ma-pmo/ma-pmo-ext/pull/175)); this is the only
run.

135,294 issues in 2,367 releases of 15 organisations, 14 days before release. Effects are in
percentage points of the chance of slipping.

| treatment | issues treated | naive | first evaluation (AIPW) | within release (FE) | 95% interval | overlap | worst balance (SMD) | placebo | stability | supported |
|---|---:|---:|---:|---:|---|---:|---|---:|---|---|
| blocked | 1,236 | −5.0 | +5.1 | −2.0 | −4.8 to +0.8 (fail) | 4.1% (fail) | `bug` 0.251 (fail) | +1.8 (fail) | pass | **no** |
| not started | 112,940 | +25.1 | +18.0 | +19.9 | +18.7 to +21.2 | 69.7% (fail) | `age_days` 0.127 (fail) | +0.1 | pass | **no** |
| unassigned | 40,873 | +8.3 | +6.9 | +7.4 | +6.6 to +8.3 | 72.6% (fail) | `age_days` 0.052 | +0.6 (fail) | pass | **no** |

**Decision.** No effect is supported. Step 3 (A4's alerts saying what would help, and roadmap 16's
scenarios using the effects) is not built on these estimates, and nothing reaches the product.

What the numbers mean:

- **Comparing within a release did what it was meant to do for the placebo.** For not started
  it fell from +4.3 to +0.1, and for unassigned from +1.6 to +0.6. The unassigned placebo is
  small, but its interval (+0.1 to +1.0) does not contain 0, so it fails as the criteria say.
- **Overlap is now the main obstacle.** About 30% of issues are in releases where almost every
  issue, or almost none, is unstarted or unassigned (outside 5% to 95%). Those releases tell
  nothing about the difference within a release. The estimate rests on the rest, and the
  criteria ask for 90%.
- **Not started also fails balance.** Within a release, unstarted issues are younger than started
  ones (SMD 0.127). The regression adjusts for age, but the criteria ask for balance before
  adjustment.
- **The estimates barely move from the first evaluation** (+19.9 against +18.0, +7.4 against
  +6.9), and are stable when any one organisation is left out. A release-level confounder of the
  size the first placebo suggested would have moved them more. This is consistent with a real
  within-release association, but by the criteria fixed in advance it is not a supported effect.
- **Blocked issues remain too rare:** only 103 releases have both blocked and unblocked issues in
  the 5% to 95% range, and the estimate's interval contains 0.

The question is closed for now with no supported effect. A next attempt would need a different
source of variation (for example, the same issue before and after it was assigned, from the change
history), with its design and criteria set again before it runs.
