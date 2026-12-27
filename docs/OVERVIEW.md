# The dashboard: what needs a PMO first

**English | [한국어](OVERVIEW.ko.md)**

The dashboard has five screens. It opens on **Today**, which answers a PMO's first question:
what has to be decided now?

| screen | what it is for | pages behind it |
|---|---|---|
| **Today** (`/`) | the decisions waiting for you, and what you wait for from others | Inbox, Approvals one by one, health scores and views by role |
| **Projects** (`/projects`) | every project's schedule, risks and people | RAID log, Resource load |
| **Agents** (`/agents`) | what each agent said last, giving them a job, stopping them | Scenarios, KPI & agents |
| **Records** (`/records`) | decisions and reports, newest first | Decision log, Reports |
| **Settings** (`/settings`) | roles, policy, costs, connections | Organisation, Roles, Policy, Guardrail log, Costs, Integrations, Workflows, Evaluation |

Every page of earlier versions keeps its address.

## Today

Agents run again and again, so the queue fills with the same few questions. Today groups what is
waiting **by project** (`GET /cases?scope=`, `ma_pmo/core/cases.py`): one card per project, the
least healthy first, with the question in plain words and whether the agents disagree. In the demo
data 113 requests become 2 decisions. Next to them are the commitments other people owe, with a
**Remind** button that tells the person through the notifiers you have set up
(`commitment.reminder`, [INTEGRATIONS.md](INTEGRATIONS.md#events)).

## One decision

A card opens the case (`/case?project=PROJ-31`):

- **what the agents found**: schedule, staffing, risk and missed commitments, each with the agent
  it comes from and its source. These are recorded facts, not a model's judgement;
- **where they disagree**: the agents for and against letting a gate through, with conditions and
  objections;
- **your decision**: go ahead or stop and replan, which answers every question of the case at
  once, or decide them one by one. You can add a follow-up with an owner and a due date.

The approval rules are the same as in the queue ([REVIEW.md](REVIEW.md), [GUARDRAILS.md](GUARDRAILS.md)):
only the Accountable person decides, a reason is needed to reject or to approve what a reviewer
challenged, nobody approves their own request, agents never approve, and where two people must
approve, the first approval is kept and the question stays until someone else approves.

You answer the **newest** request of each question. The earlier ones that asked the same are closed
with it and recorded as `superseded`, with the number of the approval that settled them
(`close_repeats` in `POST /approvals/{id}`). An earlier request stays open when there was more at
stake in it than in the one you decided (a tolerance exception, a reopened decision, a critical
risk, or a challenge you gave no reason for), or when a paused run is waiting for its own answer.

## Views by role

**Health scores and role views** on Today opens the overview (`GET /overview?scope=`). Four
buttons pick whose view it shows, and `/?view=executive|pmo|pm|admin` links to one. Every view reads
endpoints that already exist; none adds data of its own.

| view | shows |
|---|---|
| Executive | decisions waiting (approvals, high risks, missed commitments), projects forecast past their deadline, AI cost this month against the budget |
| PMO | the full overview below: what needs attention and every project's health |
| Project manager | one project (picked and remembered): health, milestones, its open RAID items and their actions |
| Administrator | version, sign-in mode, the stop switch, tracing and calendar; guardrail checks that took effect and those only observed; AI cost; integrations active; approvals waiting |

## Needs your attention

The PMO view lists these. Each item links to the page where it is handled:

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
  the open risk shows A4's chance that the work behind it slips, with its 95% interval and
  reasons (also in the project list and on RAID risks; see
  [PREDICT-EVAL](PREDICT-EVAL.md#what-the-screens-show-roadmap-13-step-2));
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

### Cost

The project page also shows **cost as earned value in hours** (roadmap 13, step 4;
`cost` in `GET /projects/{id}`, `agents/evm.py`). It uses the hours logged in the tracker (Jira:
time spent) against the planned effort:

| figure | rule |
|---|---|
| BAC | the total planned effort |
| EV | completion-weighted effort, as for SPI |
| AC | hours logged on the tasks |
| CPI | EV / AC |
| EAC | BAC / CPI: the rest at the efficiency so far |
| EAC if the rest goes as planned | AC + (BAC − EV) |
| VAC | BAC − EAC; below 0 is over budget |
| TCPI | (BAC − EV) / (BAC − AC): the efficiency the rest needs to stay within BAC; none once AC passes BAC |

CPI and the rest are computed only when **every started task has logged hours**. Otherwise AC
would miss work that was done and CPI would come out too high, so the page lists the started
tasks without hours instead. Tasks not started need none. These are arithmetic, not a forecast
from data: predicting cost overruns waits for a public dataset with costs (roadmap 13). The
health score does not use cost yet. Hours, not money: MA-PMO has no rates.

The demo data logs hours on most tasks: PROJ-14 runs at CPI 0.84 (EAC 356 h against 300),
PROJ-22 at 1.07, and PROJ-31 is not computed because T-3102 started without logged hours.

## Resource load

**Resource load** (`/resources`, `GET /resources/load?scope=`) is a heatmap of each person's
load by week over A3's 12-week horizon. A cell adds up:

| part | from |
|---|---|
| this portfolio | A3's stored allocation for the portfolio's projects |
| other portfolios | allocations stored for any other project |
| calendar | busy hours from the person's calendar (`MA_PMO_CALENDAR_DIR`), when one is set |

and divides by the person's weekly capacity. Bands: over (> 100%), full (90-100%), busy
(50-89%), light (1-49%), free (0%). Pick a cell to see which projects fill it. A3 fills only
free hours, so this portfolio alone never passes 100%; over 100% means another portfolio or
the calendar took hours after A3 last planned. **Plan the staffing again** (`POST /allocate`) moves this
portfolio's work around them. Work A3 could not give to anyone is listed apart, with the
reason (nobody has the skill, or not enough hours in 12 weeks).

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
