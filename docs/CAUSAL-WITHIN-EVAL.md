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
