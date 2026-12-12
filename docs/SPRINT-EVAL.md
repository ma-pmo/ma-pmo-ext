# Sprint delivery in the product: evaluation plan

**English | [한국어](SPRINT-EVAL.ko.md)**

Roadmap 13 ([#150](https://github.com/ma-pmo/ma-pmo-ext/issues/150)), step 3. Whether MA-PMO can
tell, on any day of a running sprint, how likely each open task in it is to be done when the
sprint closes, and how many of the sprint's tasks will be done. This document fixes the question,
the method and the criteria **before any model is fitted or any number is computed**. Results are
added below them; the criteria are not changed after the first run.

## Why

MA-PMO has no sprint view. A4 scores tasks against a release or project deadline
([PREDICT-EVAL.md](PREDICT-EVAL.md)), but most teams on Jira plan in sprints, and the question
they ask during one is "what will we finish?".

The public model `ma-pmo/sprint-delivery-baseline` answers part of it on the Public Jira Dataset:
at sprint start, PR-AUC 0.604 against 0.460 for the board's past completion rate, and halfway
through, 0.454 against 0.310. It does not run in the product, uses two features that need change
history, and is split into a start model and a midpoint model. It stays a research reference.

## The question

For a sprint with start S, end E and completion C, and a day T = S + f × (E − S):

- **Rows**: the tasks in the sprint at T, created before T and unresolved at T.
- **Outcome**: done (1) if the task is resolved at C and still in the sprint just before C
  (10 minutes, as Jira moves unfinished issues on completion); otherwise 0 (carried over, or
  taken out during the sprint).
- **Sprint level**: the share of the rows that are done, against the share the scorer expects
  (the mean of its probabilities over the rows).

Measured at f = 0, 0.25, 0.5 and 0.75. Sprints kept: closed, 1 to 42 days long, completed at most
14 days after their end date, with at least 5 tasks at S (the rules of
`ma-pmo/jira-sprint-delivery`). A point f of a sprint is kept if it has at least one row.

## What the product can see

Features are computed from what a tracker returns for the active sprint, by one function used by
the benchmark and by the product (`agents/sprint_features.py`), as in step 1.

| feature | from the tracker |
|---|---|
| `started`, `in_review`, `priority`, `bug`, `feature`, `task`, `age_days`, `since_status_days`, `has_assignee` | the task, as in step 1 |
| `assignee_load` | that assignee's open tasks in the sprint |
| `has_points`, `story_points` | the task's story points (Jira: a configured field) |
| `sprints_before` | closed sprints the task was in before this one (Jira Agile: `closedSprints`) |
| `elapsed_share`, `days_left`, `sprint_length_days` | the sprint's start and end dates, and T |
| `sprint_open`, `sprint_open_points`, `sprint_done_share`, `sprint_started_share` | the sprint's tasks at T: open ones, their points, the share already resolved, the share of open ones started |
| `board_prior_sprints`, `board_prior_completion_rate` | the board's last 10 sprints completed before T, and the mean over them of the share of their tasks resolved by completion |

The board's past rate counts the tasks that list the past sprint at T. Jira keeps a closed sprint
on a task that was carried over, and drops it from a task taken out, so the benchmark reads the
same thing the product can read. It is not the HF dataset's rate (tasks committed at the start),
which needs history.

Left out because they need change history: `status_changes` and `days_in_sprint_before_start`.

## Method (set before the first run)

- **Data.** The Public Jira Dataset (Zenodo record 15719919, CC BY 4.0), the same dump the
  benchmark uses. `ma-pmo benchmark prepare-sprints DUMP --out DIR` extracts the closed sprints
  (ids, board, dates; names and goals are dropped) and, for every issue that was ever in a sprint,
  its history with sprint membership and story-point changes. Nothing is published.
- **One code path.** A `SprintReplayTracker` returns the sprint as a tracker would at T, and
  nothing after; the features come from it. A test checks that changing anything after T changes
  no feature and no row.
- **Split.** Sprints by start date: the earliest 70% train, the latest 30% test.
- **Model.** A random forest with step 1's settings (200 trees, at least 20 tasks per leaf,
  seed 0), fitted once on the training rows of all four points together, with no further
  calibration. Written as plain JSON like `fit-a4`.
- **References**, scored on the same rows:
  - `base_rate`: the training share done at the same f;
  - `board_record`: the board's past rate (the training share at f if the board has none);
  - `started`: the training share done at f among started tasks if the task is started, else
    among the others;
  - `carry_over`: 1 / (1 + `sprints_before`).

  At each f, the best reference is the one with the highest test PR-AUC.
- **Intervals.** 1,000 bootstrap samples resampling sprints, seed 0.

## Criteria (set before the first run)

On the test sprints, at each of f = 0, 0.25, 0.5 and 0.75:

| criterion | target |
|---|---|
| PR-AUC of done | above the best reference, the 95% interval of the difference entirely above 0 |
| ECE (10 equal-width bins) | at most 0.05 |
| sprint level: mean absolute error of the expected done share | below `board_record`'s, the 95% interval of the difference entirely below 0 |
| leakage | none (the test above) |

There is no criterion for acting without a person, because nothing acts on these numbers: they
are shown to people and change no decision, alert or approval.

Also reported, without a target: ROC-AUC, Brier, per collection, the model without
`since_status_days` and `sprints_before` (what Linear can supply), and the HF start model's
published numbers for comparison (different features and rows).

**Decision.** If every criterion holds at every f, the next PRs follow: the Jira connector reads
the active sprint, and the project page shows the expected done count with its interval, each open
task's probability and its three largest reasons, when a model file is set (`MA_PMO_SPRINT_MODEL`,
not shipped, as for A4). If any fails, no screen is built, and the result is reported here as it
is.

## Results (first run, 2026-12-13)

Reproduce with `ma-pmo benchmark prepare-sprints DUMP --out sprint-data` (about 4 minutes) and
`ma-pmo benchmark sprint sprint-data --out sprint.json` (about 10 minutes). 9,625 closed sprints
were extracted; 5,117 meet the rules. Trained on 3,581 sprints starting until 2020-05-29
(335,019 rows over the four points), tested on the latest 1,536 (168,853 rows).

| f | test rows | done | model PR-AUC [95% CI] | best reference | model minus it [95% CI] | ECE |
|---|---|---|---|---|---|---|
| 0 | 42,361 | 37.1% | 0.612 [0.600, 0.625] | `board_record` 0.443 | +0.169 [+0.156, +0.182] | 0.025 |
| 0.25 | 44,889 | 31.7% | 0.573 [0.557, 0.588] | `board_record` 0.388 | +0.185 [+0.173, +0.196] | 0.029 |
| 0.5 | 43,001 | 26.0% | 0.515 [0.500, 0.532] | `board_record` 0.335 | +0.180 [+0.168, +0.193] | 0.022 |
| 0.75 | 38,602 | 17.3% | 0.380 [0.362, 0.399] | `board_record` 0.240 | +0.141 [+0.126, +0.153] | 0.022 |

Sprint level, mean absolute error of the expected done share:

| f | model | `board_record` | difference [95% CI] |
|---|---|---|---|
| 0 | 0.151 | 0.217 | −0.066 [−0.073, −0.059] |
| 0.25 | 0.141 | 0.237 | −0.096 [−0.104, −0.088] |
| 0.5 | 0.133 | 0.271 | −0.139 [−0.148, −0.130] |
| 0.75 | 0.129 | 0.342 | −0.213 [−0.222, −0.203] |

| criterion | result |
|---|---|
| PR-AUC above the best reference, at every f | pass |
| ECE at most 0.05, at every f | pass (0.022 to 0.029) |
| sprint-level error below `board_record`'s, at every f | pass |
| leakage | pass: `test_nothing_after_t_changes_the_sprint_or_its_features` |

**Decision: adopted.** Every criterion holds at every f, so the product PRs follow as fixed above.

Also measured, without a target:

- Without `since_status_days` and `sprints_before` (what Linear can supply), PR-AUC is 0.595,
  0.549, 0.494 and 0.360: about 0.02 lower at every f.
- ROC-AUC is 0.73 to 0.74 at every f. PR-AUC falls as the sprint goes on because fewer of the
  open tasks still get done (37% at the start, 17% at three quarters).
- `board_record` is badly calibrated (ECE 0.15 to 0.34). It is a board's past rate over all
  its tasks, not a probability for the tasks still open, and the gap grows as fewer of those
  get done.
- Per collection at the start, PR-AUC ranges from 0.36 (Jira, 194 rows) to 0.69 (MongoDB,
  15,928 rows). MongoDB and RedHat hold 83% of the test rows, so the overall numbers mostly
  describe them.
- The HF start model published 0.604 against `board_record` 0.460 on its own rows and features.
  The model here gets 0.612 at f = 0 without the two history features, on slightly different
  rows and a different board rate.

## Using the model

Following the decision above, the forecast is on the project page when a model file is set.

```bash
ma-pmo benchmark prepare-sprints ThePublicJiraDataset.zip --out sprint-data   # about 4 minutes
ma-pmo benchmark fit-sprint sprint-data --out sprint_model.json               # about 5 minutes
export MA_PMO_SPRINT_MODEL=sprint_model.json
```

- The file is plain JSON like A4's (about 70 MB), with the training data, the test split's
  reliability per tenth of the score, and the sprint-level error quantiles in `meta`. It is not
  shipped with MA-PMO.
- Only Jira reads sprints (`JiraTracker.get_active_sprint`, through the Agile API; see
  [INTEGRATIONS.md](INTEGRATIONS.md#jira-cloud)). Other trackers and the demo show no card.
  `GET /projects/{id}/sprint` says why there is none (`no_model`, `tracker`, `no_sprint`).
- The card shows the expected done count (done tasks plus the sum of the open tasks' chances)
  and an interval: the 2.5% and 97.5% quantiles of actual minus expected done share on the test
  sprints, at the measured point nearest to how far the sprint has run. Per open task: its
  chance, how often test tasks with scores in the same tenth were done, and the three features
  that moved its score most (Saabas's decomposition, as for A4).
- The interval is wide: on test sprints at half time, the actual done share was between 32
  points below and 36 points above the expected one in 95% of sprints.
- Two definitions differ slightly from the benchmark. Jira's resolution date is the last one, so
  an issue resolved before a past sprint closed and reopened later counts as not done in the
  board's past rate. And the status-category change date stands in for the last status change,
  as for A4.
- Nothing acts on the forecast.

Example: a test sprint replayed through a local server answering like Jira, with its dates
shifted so that half time is today (Qt sprint 336, June 2020, 13 tasks, 5 done). The card
expects 7.2 of 13 done, interval 5.0 to 10.1. The eight open tasks score 0.19 to 0.53; none of
them was done when the sprint closed, so 5 were done, at the low end of the interval.
