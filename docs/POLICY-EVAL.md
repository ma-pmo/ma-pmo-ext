# Policy update evaluation

**English | [한국어](POLICY-EVAL.ko.md)**

Whether MA-PMO's operating policy should change as outcomes come in, and how. Three ways of
running the same policy are compared on the public Jira benchmark: keep it fixed, change it after
every month's results, or change it only when a candidate passes a check set in advance.
Reproduce with:

```bash
ma-pmo benchmark policy bench-data --out policy.json
```

## Why

A4 decides which risk alerts go to a person. That decision is a policy with two parts:

- **the confidence table**: for each kind of evidence on a task (blocked, stalled, moving), the
  chance that it slips ([BENCHMARK.md](BENCHMARK.md#calibrating-a4-roadmap-11));
- **the review threshold** τ: alerts at or above it are committed without a person. τ is chosen so
  that at most α of the committed alerts are wrong, with probability 1 − δ
  ([risk control](BENCHMARK.md#a-review-threshold-with-a-guarantee)).

The table was fitted once on the earliest releases. Later releases slip more often, so the table
drifts. Organisations usually react to that in one of two ways: they never touch the rule, or
they adjust it to whatever happened last. This evaluation measures both against a third way: a
candidate rule is proposed, checked on outcomes it was not fitted on, and adopted only if it
passes.

This is not reinforcement learning. The policy does not explore, and its decisions do not change
which outcomes are seen. It is the offline, constrained part of the problem: a constraint (wrong
alerts committed without a person at most α), an objective (fewer reviews for people), and a rule
for when to change the policy.

## Method (set before the first run)

- **Data.** The public Jira benchmark replay (`ma-pmo benchmark prepare`), 14 days before each
  release. The earliest 70% of releases are the training period, the latest 30% the test, as in
  the other benchmark evaluations. Every test issue is treated as an alert.
- **Known outcomes.** An issue's outcome is known once its release date plus the benchmark's
  one-day grace has passed.
- **Checkpoints.** The first day of every calendar month from the first test as-of date to the
  last. At a checkpoint an arm may change its policy, using only outcomes known before that day.
  A test issue is decided by the policy in force at its as-of date (the latest checkpoint on or
  before it).
- **α = 0.15, δ = 0.1.** The constraint: of the alerts committed without a person, at most 15%
  wrong (the issue did not slip).

| arm | name in the book | at each checkpoint |
|---|---|---|
| **A. Fixed** | fixed policy | nothing. The table and τ fitted on the training period stay. |
| **B. React** | unstructured feedback | the table becomes the slip rate per evidence kind among outcomes that became known in the last 90 days, and τ is fitted on those same outcomes. A kind with fewer than 30 such outcomes keeps its rate. Adopted at once, no check. |
| **C. Governed** | policy update with a check | a candidate is fitted on every outcome known before the last 90 days (table and τ). The last 90 days are its check. It is adopted only if (1) its Brier score on the check is lower than the current policy's, with the 95% bootstrap interval of the difference (resampling releases) entirely below 0, and (2) among the check's alerts at or above its τ, at most α are wrong. With fewer than 300 outcomes in the check, nothing changes. Every decision is logged with its numbers. |

- **No leakage.** A test checks that no arm's policy at a checkpoint used an outcome known on or
  after that checkpoint, and that no test issue is decided by a policy from a checkpoint after its
  as-of date.

## Criteria (set before the first run)

On the test issues. The governed arm (C) is adopted as MA-PMO's way of updating the policy if all
hold:

| criterion | target |
|---|---|
| C1 constraint | of the alerts C commits without a person, at most 15% wrong |
| C2 constraint, month by month | months in which C goes over 15% (counting months with at least 50 committed alerts): no more than A |
| C3 quality | Brier score of C minus A: 95% bootstrap interval (resampling releases) entirely below 0 |
| C4 people's workload | share of alerts C sends to a person: at most A's |
| leakage | none, for every arm |

Second hypothesis, with its own target: **B goes over 15% in more months than C.** Reacting to
the last results without a check is expected to break the constraint more often.

Also reported, without a target: ECE overall and per organisation (organisations with at least
100 test issues), how many times each arm changed its policy, the log of C's decisions, and every
arm's results 28 days before release.

**Decision.** If C1 to C4 and leakage hold, a runtime version follows in a separate change:
MA-PMO proposes a new confidence table and threshold from the outcomes it has recorded, shows the
check, and an approver adopts it, as with the model recommendations
([COSTS.md](COSTS.md#should-this-step-use-the-fast-model-replay-it)). If they do not hold, the
fixed table stays and the result is reported as it is.

**What was known before this run.** The same benchmark was used for A4's table, the dynamic trust
evaluation ([TRUST-EVAL.md](TRUST-EVAL.md)) and the causal evaluation. Those showed that later
releases slip more than the training ones, and that updating per organisation with little prior
(5 issues) made per-organisation calibration worse. Both point in the directions tested here, so
a pass on this data is weaker evidence than a pass on new data would be.
