# Recovering from a failed step: evaluation plan

**English | [한국어](RECOVERY-EVAL.ko.md)**

Roadmap 15 ([#152](https://github.com/ma-pmo/ma-pmo-ext/issues/152)), step 3. Today, when an
agent raises inside a step, the step is marked failed, the run fails, and whatever the step wrote
before it raised stays: its messages are on the board, their approvals wait in the queue, and its
risk, report, KPI and allocation rows count as if the step had finished. A failed run cannot be
resumed. This document fixes the retry and undo rules and the criteria **before anything is built
or measured**. Results are added below the criteria, and the criteria do not change after the
first run.

## Rules (fixed before the first run)

**Retry.** A step that fails with a transient error runs again, up to `MA_PMO_STEP_RETRIES` more
times (default 2), waiting `MA_PMO_STEP_RETRY_WAIT_S` seconds (default 0.5) doubled each time.
Transient errors are timeouts, connection and other operating-system errors, and
`runs.Transient`, which a connector raises for "try again later". Any other error is taken to be
permanent: running the same code on the same input again would fail the same way, so it is not
retried.

**Undo.** Every attempt that fails is undone before the next attempt and before the run fails.
Each writer inside a step notes what it wrote in the step's journal, and undo works through it:

| What the attempt wrote | Undo |
|---|---|
| messages | kept in the append-only log but marked undone: they leave the board, the run's output and its report, and a retry can write the same position again |
| approvals on those messages | withdrawn, so nobody approves half a step |
| KPI events, risks, reports | deleted |
| a portfolio's allocations (A3 replaces them) | the allocations from before the attempt put back |

Each failed attempt leaves a decision record of kind `recovery`: the step, the error, whether it
was transient, what was undone, and what followed (retried, or the run failed). LLM calls are not
undone: they were made and paid for, and the cost report keeps them.

**Resume.** A failed run can be resumed once the cause is fixed (`ma-pmo resume RUN` and the
existing resume route). Finished steps are reused, and the failed step runs again. Pending
approvals of earlier steps do not block it unless the run pauses on approvals.

## Method (fixed before the first run)

`ma-pmo eval --recovery` runs without an LLM and with no wait between retries. Every case runs in a
new throwaway workspace, and the clean run of the same scenario runs in one too.

The cases are new: for every built-in scenario, the first and the last step of its workflow, each
with five faults planted in the step's agent.

| Fault | What the agent does |
|---|---|
| `transient_once_after` | does its work, then raises a transient error, on the first attempt only |
| `transient_once_before` | raises a transient error before doing anything, on the first attempt only |
| `transient_always` | does its work, then raises a transient error, on every attempt |
| `permanent_after` | does its work, then raises `ValueError` |
| `permanent_before` | raises `ValueError` before doing anything |

For the three that end in a failed run, the fault is then removed and the run resumed.

A **clean run** of each scenario is the reference: its output fingerprint (see
[CONSISTENCY-EVAL](CONSISTENCY-EVAL.md)), and its count of risk, report and KPI rows and of
allocations.

A failed attempt is **fully undone** when none of its messages is on the board, in the run's
output or pending approval, and the workspace's risk, report and KPI rows and allocations are what
they would be had the attempt not run.

## Criteria (fixed before the first run)

| # | Criterion | Target |
|---|---|---|
| 1 | `transient_once_*` cases that succeed with the clean run's output and row counts | 100% |
| 2 | failed attempts that are fully undone | 100% |
| 3 | permanent faults retried | 0 |
| 4 | `transient_always` cases that fail after exactly 1 + retries attempts | 100% |
| 5 | failed runs that, resumed without the fault, succeed with the clean run's output and row counts | 100% |
| 6 | failed attempts with a recovery record that names everything undone | 100% |
| 7 | clean runs with one attempt per step and no recovery record | 100% |

All seven pass: adopted. A criterion that fails is reported with the cause; a fix is reported as a
new run, next to the first, against the same criteria.

## Limits known before the run

- An attempt that wrote to an outside system (a tracker, a chat channel) cannot be undone here.
  The built-in agents write only to the workspace, and notifications go out after a run, not
  inside a step.
- A process that dies inside a step leaves an interrupted run, not a failed attempt; nothing is
  undone then, as before.
- Steps that finished before the failing one stay, with their approvals pending.
- The faults are planted around the agent, not inside a connector; the cases show that the rules
  work, not how often real connectors fail.
