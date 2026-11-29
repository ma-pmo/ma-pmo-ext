# Overview: what needs a PMO first

**English | [한국어](OVERVIEW.ko.md)**

The dashboard opens on **Overview** (`/`, `GET /overview?scope=`). It answers a PMO's first
questions: which projects need attention, what is waiting on people, and why each project looks
the way it does. The KPI and agent console that used to open first is under **Insights → KPI
& agents** (`/kpi`).

## The menu

| group | pages |
|---|---|
| Work | Overview, Projects, RAID log, Approvals, Inbox, Decision log, Reports |
| Insights | KPI & agents, Evaluation |
| Admin | Scenarios, Workflows, Costs, Policy, Guardrail log, Roles, Integrations |

Agent and platform settings are under Admin, so the daily pages come first. Every page keeps its
address.

## Needs your attention

Each item links to the page where it is handled:

| item | from |
|---|---|
| late or past tolerance | projects forecast past their deadline, and tolerance breaches (`reports/facts.py`) |
| high risks | the latest open risk A4 rated high or critical |
| approvals waiting | the approval queue: how many, how many for more than 2 days, the oldest |
| missed commitments | commitments in `violated` (roadmap 9) |
| unstaffed work | unstaffed hours and overloads from A3's latest allocation |

## The health score

Each project gets a score from 0 to 100. It is computed from recorded facts by a fixed rule,
not by a model, and the page shows every part: its value, points, weight and source.

| part | weight | points |
|---|---:|---|
| schedule | 40% | SPI 1.0 or more: 100, 0.9: 75, 0.8: 50, below: 25, not computed: 50. At most 40 once the forecast finish is past the deadline |
| risk | 30% | the latest open risk: none 100, low 90, medium 60, high 30, critical 0 |
| resources | 15% | 100 minus the share of the remaining work left unstaffed |
| decisions | 15% | 100, minus 15 per approval waiting and 25 per missed commitment, at least 0 |

80 and above is healthy, 60 to 79 needs watching, and below 60 is at risk. The rule is in
`ma_pmo/core/overview.py`, and its weights and points are returned with every response
(`method`).

**What the score is not.** The weights and points are a starting point chosen for clarity.
They have not been fitted to outcomes or evaluated against them. Use the parts to see what
drives a project's score, rather than comparing two scores to the last point. Keeping a history
of the score and fitting the weights on real outcomes are later work.

## Projects

**Projects** (`/projects`, `GET /projects`) lists the portfolio's projects, lowest health first.
Opening one (`/projects?id=PROJ-31`, `GET /projects/{id}`) shows:

- its health score with every part, the open risk, approvals waiting and missed commitments;
- **milestones**:
  - planned start and finish and the deadline, from the tracker;
  - the forecast finish at the current pace (SPI), marked when it is past the deadline;
  - the latest review of each gate, with its conditions;
- **tasks**: done, remaining days, what each waits for, and its **float**. Float is how many
  days an open task can slip before the project finishes later. It comes from the critical path
  method over the remaining work, at 8 hours a day per task. Tasks with no float are on the
  critical path;
- **what if a task is late** (`GET /projects/{id}/what-if?task=&days=`): the project slips by
  the delay minus the task's float, counted from the forecast finish. The answer says how far
  past (or still before) the deadline that puts it. It is arithmetic on the plan, not a
  forecast from data. A finished task cannot be late (422).

The remaining-work schedule is used for float only. Its own finish date assumes one person
works 8 hours a day on each task, so the forecast finish at the current pace stays the one
finish date the dashboard shows.

## RAID log

**RAID log** (`/raid`, `GET /raid`) keeps risks, assumptions, issues and dependencies in one
place, from two sources:

| source | items |
|---|---|
| found by the agents, read fresh each time | the latest open risk A4 rated per project, tasks waiting for an unfinished task, missed commitments, tolerance breaches |
| written by people (`POST /raid`) | any of the four kinds, usually the assumptions and dependencies the agents cannot see |

An item found by the agents is stored (table `raid_item`, migration `0022_raid_items`) only
once someone acts on it:

- **Assign an action** (`POST /raid/{key}/actions`): an action is a commitment
  ([REVIEW.md](REVIEW.md#commitments), kind `action`). The owner owes it to whoever assigned it
  by a due date (default: 14 days after the as-of date), it shows in the owner's Inbox, and the
  due-date sweep escalates it when it is missed: first to the owner, then to the Accountable
  person.
- **Close** (`POST /raid/{key}/close`) with a resolution.

An item found earlier whose signal is gone stays in the log, marked "no longer found by the
agents", until someone closes it. This is the flow the dashboard follows from start to end: the
agents observe, a person decides what to do, the action is tracked and escalated, and the
reports read what happened.
