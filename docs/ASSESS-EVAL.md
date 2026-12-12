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
