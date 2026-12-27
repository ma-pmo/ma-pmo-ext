# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""`ma-pmo eval --assessment --replay DATA`: round 2 of the decision assessment evaluation.

Method and criteria are in docs/ASSESS-EVAL.md ("Round 2") and were merged before this ran:

- each usable release of the public Jira replay, as of k days before it, becomes a portfolio with
  one project (PROJ-X), run with review and alternatives on; its gate and its report are the two
  labelled decisions;
- a release slipped when at least half of its scheduled issues slipped (the benchmark's outcomes;
  `late` issues are left out as the benchmark leaves them out);
- tables fitted on the earliest 70% of releases, scored on the latest 30%;
- criteria: round 1's first three, combined Brier below the best role's with the 95% interval of
  the difference below 0, combined ECE <= 0.10, at least 200 test releases and 20 wrong decisions,
  at most 5% of test releases failing.

Outcomes are read only to label; the agents see the replay as of T.
"""
from __future__ import annotations

import random
import sys
from datetime import date, timedelta
from typing import Any

from ma_pmo.core import assessment as A
from ma_pmo.eval.assessment import BINS, RESAMPLES, SEED, UNSEEN, _keys, coverage, ece

K, OTHER_K = 14, 28
LINE, OTHER_LINE = 0.5, 0.25
TRAIN_SHARE = 0.7
MAX_FAILED = 0.05
MIN_RELEASES, MIN_WRONG = 200, 20
MAX_ECE = 0.10
NAMES = ("combined", *A.ROLES)


def adapt(status: dict[str, Any]) -> dict[str, Any]:
    """The replay's dates as the agents read them: a quarter period, an ISO-week plan start."""
    start = date.fromisoformat(status["plan_start"])
    year, week, _ = start.isocalendar()
    day = date.fromisoformat(status["period"])
    return {**status, "plan_start": f"{year}-W{week:02d}",
            "period": f"{day.year}-Q{(day.month - 1) // 3 + 1}",
            "projects": [{**p, "project_id": "PROJ-X"} for p in status["projects"][:1]]}


def slipped_share(tracker: Any, ref: tuple[str, str], k: int) -> tuple[int, int] | None:
    """(slipped, labelled) issues of a usable release, as the benchmark counts them."""
    from ma_pmo.benchmark.coverage import MIN_ISSUES
    from ma_pmo.benchmark.history import SLIPPED
    from ma_pmo.benchmark.replay import as_of

    release = tracker.releases[ref]
    t = as_of(release.release_date - timedelta(days=k))
    labels = [h.outcome(release.version_id, release.release_date)
              for h in tracker.issues[ref] if h.scheduled(release.version_id, t)]
    labels = [o for o in labels if o != "late"]
    if len(labels) < MIN_ISSUES:
        return None
    return sum(o in SLIPPED for o in labels), len(labels)


def split(tracker: Any, k: int) -> tuple[list[tuple[str, str]], list[tuple[str, str]],
                                          dict[tuple[str, str], tuple[int, int]]]:
    shares = {ref: s for ref in sorted(tracker.releases)
              if (s := slipped_share(tracker, ref, k)) is not None}
    ordered = [ref for _, ref in sorted((tracker.releases[r].release_date, r) for r in shares)]
    cut = int(len(ordered) * TRAIN_SHARE)
    return ordered[:cut], ordered[cut:], shares


def decide(tracker: Any, ref: tuple[str, str], k: int) -> dict[str, Any] | None:
    """Run the reviewed workflow on one release; the gate, the report and their keys."""
    from ma_pmo.benchmark.replay import portfolio_id
    from ma_pmo.core import decisions
    from ma_pmo.eval import review

    status = tracker.get_portfolio_status(portfolio_id(tracker.releases[ref], k))
    if not status["projects"]:
        return None

    def inside() -> dict[str, Any]:
        found = {}
        for r in decisions.list_records(limit=1000):
            if r["kind"] == "gate" and r["subject"].startswith("PROJ-X/"):
                found["gate"] = {**r, **_keys(r)}
            elif r["kind"] == "report":
                found["report"] = {**r, **_keys(r)}
        return found

    got = review.run_with(adapt(status), review.workflow("+alternatives"), alternatives=True,
                          inspect=inside)
    outputs = got["outputs"]
    gate = next(o["data"] for o in outputs if o["schema"] == "gate_review.v1"
                and o["data"]["project_id"] == "PROJ-X")
    report = next(o["data"] for o in outputs if o["schema"] == "report.v1")
    return {"gate_pass": gate["decision"] == "pass",
            "in_report": "PROJ-X" in " ".join(report.get("key_risks", [])),
            "records": got["inspected"]}


def labelled(run: dict[str, Any], ref: tuple[str, str], slipped: bool) -> list[dict[str, Any]]:
    rights = {"gate": run["gate_pass"] != slipped, "report": run["in_report"] == slipped}
    return [{"case": "/".join(ref), "kind": kind, "right": rights[kind],
             "judgments": run["records"][kind]["judgments"],
             "patterns": run["records"][kind]["patterns"]}
            for kind in ("gate", "report") if kind in run["records"]]


def score(table: dict[str, Any], decisions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for d in decisions:
        combined = A.combined(table, d["patterns"])
        roles = {}
        for role in A.ROLES:
            got = A.judged(table, d["judgments"].get(role, ""))
            roles[role] = got["confidence"] if got else UNSEEN
        out.append({"case": d["case"], "kind": d["kind"], "right": d["right"],
                    "combined": combined["confidence"] if combined else UNSEEN,
                    "level": combined["level"] if combined else None, **roles})
    return out


def brier(pairs: list[tuple[float, bool]]) -> float:
    return sum((p - r) ** 2 for p, r in pairs) / len(pairs) if pairs else 0.0


def roc_auc(wrong: list[bool], score_: list[float]) -> float | None:
    """Chance that a wrong decision scores above a right one (ties count half)."""
    pos = [s for s, w in zip(score_, wrong, strict=True) if w]
    neg = [s for s, w in zip(score_, wrong, strict=True) if not w]
    if not pos or not neg:
        return None
    ranked = sorted(score_)
    rank: dict[float, float] = {}
    i = 0
    while i < len(ranked):
        j = i
        while j < len(ranked) and ranked[j] == ranked[i]:
            j += 1
        rank[ranked[i]] = (i + j + 1) / 2
        i = j
    return (sum(rank[s] for s in pos) - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


def pr_auc(wrong: list[bool], score_: list[float]) -> float | None:
    """Average precision for finding the wrong decisions, highest score first."""
    total = sum(wrong)
    if not total:
        return None
    order = sorted(zip(score_, wrong, strict=True), key=lambda x: -x[0])
    hits, ap, i = 0, 0.0, 0
    while i < len(order):  # tied scores are one threshold
        j = i
        while j < len(order) and order[j][0] == order[i][0]:
            j += 1
        new = sum(w for _, w in order[i:j])
        hits += new
        ap += new / total * hits / j
        i = j
    return ap


def measures(scored: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    wrong = [not s["right"] for s in scored]
    out = {}
    for name in NAMES:
        pairs = [(s[name], s["right"]) for s in scored]
        doubt = [1 - s[name] for s in scored]
        out[name] = {"brier": brier(pairs), "ece": ece(pairs, BINS),
                     "roc_auc": roc_auc(wrong, doubt), "pr_auc": pr_auc(wrong, doubt)}
    return out


def bootstrap(scored: list[dict[str, Any]], best: str) -> dict[str, list[float]]:
    by_case: dict[str, list[dict]] = {}
    for s in scored:
        by_case.setdefault(s["case"], []).append(s)
    cases = sorted(by_case)
    rng = random.Random(SEED)
    draws: dict[str, list[float]] = {k: [] for k in (*(f"{n}_brier" for n in NAMES),
                                                     "combined_ece", "difference")}
    for _ in range(RESAMPLES):
        sample = [s for c in rng.choices(cases, k=len(cases)) for s in by_case[c]]
        b = {n: brier([(s[n], s["right"]) for s in sample]) for n in NAMES}
        for n in NAMES:
            draws[f"{n}_brier"].append(b[n])
        draws["combined_ece"].append(ece([(s["combined"], s["right"]) for s in sample], BINS))
        draws["difference"].append(b["combined"] - b[best])
    lo, hi = int(0.025 * RESAMPLES), int(0.975 * RESAMPLES) - 1
    return {k: [round(sorted(v)[lo], 4), round(sorted(v)[hi], 4)] for k, v in draws.items()}


def run_offset(tracker: Any, k: int, progress: bool = True) -> dict[str, Any]:
    """Every usable release at offset k: runs, labels at both lines, failures."""
    train, test, shares = split(tracker, k)
    runs: dict[tuple[str, str], dict[str, Any]] = {}
    failed: dict[str, list[str]] = {"train": [], "test": []}
    for part, refs in (("train", train), ("test", test)):
        for n, ref in enumerate(refs, 1):
            try:
                got = decide(tracker, ref, k)
            except Exception as e:  # counted and reported, as the plan says
                got = None
                failed[part].append(f"{'/'.join(ref)}: {type(e).__name__}: {e}"[:200])
            else:
                if got is None:
                    failed[part].append(f"{'/'.join(ref)}: no project")
            if got is not None:
                runs[ref] = got
            if progress and n % 100 == 0:
                print(f"k={k} {part} {n}/{len(refs)}", file=sys.stderr, flush=True)
    return {"k": k, "train": train, "test": test, "shares": shares, "runs": runs,
            "failed": failed}


def at_line(r: dict[str, Any], line: float) -> dict[str, Any]:
    def decisions(refs: list[tuple[str, str]]) -> list[dict[str, Any]]:
        out = []
        for ref in refs:
            if ref in r["runs"]:
                slipped, n = r["shares"][ref]
                out += labelled(r["runs"][ref], ref, slipped / n >= line)
        return out

    train, test = decisions(r["train"]), decisions(r["test"])
    table = A.fit(train)
    scored = score(table, test)
    m = measures(scored)
    best = min(A.ROLES, key=lambda n: m[n]["brier"])
    by_kind = {}
    for kind in ("gate", "report"):
        part = [s for s in scored if s["kind"] == kind]
        by_kind[kind] = {"right": sum(s["right"] for s in part), "n": len(part),
                         "measures": measures(part)}
    slipped = sum(1 for ref in r["test"] if ref in r["runs"]
                  and r["shares"][ref][0] / r["shares"][ref][1] >= line)
    return {"line": line, "train_decisions": len(train), "test_decisions": len(test),
            "test_releases": sum(1 for ref in r["test"] if ref in r["runs"]),
            "test_slipped": slipped, "wrong": sum(not s["right"] for s in scored),
            "measures": m, "best_role": best, "intervals": bootstrap(scored, best),
            "by_kind": by_kind,
            "levels": {lv: sum(1 for s in scored if s["level"] == lv) for lv in A.LEVELS},
            "train_table": table}


def evaluate(data: str) -> dict[str, Any]:
    from ma_pmo.benchmark.replay import ReplayTracker
    from ma_pmo.eval import review

    tracker = ReplayTracker.load(data)
    main_run = run_offset(tracker, K)
    main = at_line(main_run, LINE)
    other_line = at_line(main_run, OTHER_LINE)
    other_k = at_line(run_offset(tracker, OTHER_K), LINE)
    every = []
    for ref, got in main_run["runs"].items():
        slipped, n = main_run["shares"][ref]
        every += labelled(got, ref, slipped / n >= LINE)
    table = A.fit(every)
    gate = review.evaluate(("+alternatives",))["summary"]["+alternatives"]
    cover = coverage(table)
    committed = sum(c["committed"] for c in cover.values())
    full = sum(min(c["with_evidence"], c["with_combined"]) for c in cover.values())
    failed_share = len(main_run["failed"]["test"]) / max(1, len(main_run["test"]))
    m, iv = main["measures"], main["intervals"]
    criteria = {
        "surfaced": {"value": gate["surfaced"][0], "pass": gate["surfaced"][0] >= 1.0},
        "false_hold": {"value": gate["false_hold"][0], "pass": gate["false_hold"][0] <= 0.05},
        "covered": {"value": full / committed if committed else None,
                    "pass": committed > 0 and full == committed},
        "brier": {"value": m["combined"]["brier"], "best_role": main["best_role"],
                  "best": m[main["best_role"]]["brier"], "difference": iv["difference"],
                  "pass": iv["difference"][1] < 0},
        "ece": {"value": m["combined"]["ece"], "pass": m["combined"]["ece"] <= MAX_ECE},
        "enough": {"releases": main["test_releases"], "wrong": main["wrong"],
                   "failed_share": failed_share,
                   "pass": main["test_releases"] >= MIN_RELEASES and main["wrong"] >= MIN_WRONG
                   and failed_share <= MAX_FAILED},
    }
    for r in (main, other_line, other_k):
        r.pop("train_table")
    return {"main": main, "line_25": other_line, "k_28": other_k,
            "failed": main_run["failed"],
            "coverage": cover, "criteria": criteria,
            "adopted": all(c["pass"] for c in criteria.values()),
            "table": table}


def _f(x: float | None) -> str:
    return "n/a" if x is None else f"{x:.4f}"


def to_markdown(r: dict[str, Any]) -> str:
    main, c = r["main"], r["criteria"]
    iv = main["intervals"]
    lines = [
        f"Test releases: {main['test_releases']} ({main['test_slipped']} slipped), "
        f"{main['test_decisions']} test decisions, {main['wrong']} wrong; "
        f"{main['train_decisions']} training decisions. Gates right "
        f"{main['by_kind']['gate']['right']} of {main['by_kind']['gate']['n']}, reports "
        f"{main['by_kind']['report']['right']} of {main['by_kind']['report']['n']}. Failed: "
        f"{len(r['failed']['train'])} training, {len(r['failed']['test'])} test releases.",
        "",
        "| confidence | Brier | 95% interval | ECE | ROC-AUC (wrong) | PR-AUC (wrong) |",
        "|---|---:|---|---:|---:|---:|",
    ]
    for n in NAMES:
        mm = main["measures"][n]
        lines.append(f"| {n} | {mm['brier']:.4f} | [{iv[n + '_brier'][0]:.4f}, "
                     f"{iv[n + '_brier'][1]:.4f}] | {mm['ece']:.4f} | {_f(mm['roc_auc'])} | "
                     f"{_f(mm['pr_auc'])} |")
    lines += ["", f"Combined minus {main['best_role']} (Brier): [{iv['difference'][0]:+.4f}, "
              f"{iv['difference'][1]:+.4f}]. Combined ECE interval: [{iv['combined_ece'][0]:.4f}, "
              f"{iv['combined_ece'][1]:.4f}]. Levels that answered: "
              + ", ".join(f"{k} {v}" for k, v in main["levels"].items()) + ".", ""]
    lines += ["| kind | right | " + " | ".join(f"{n} Brier" for n in NAMES) + " |",
              "|---|---|" + "---:|" * len(NAMES)]
    for kind, b in main["by_kind"].items():
        lines.append(f"| {kind} | {b['right']} of {b['n']} | "
                     + " | ".join(f"{b['measures'][n]['brier']:.4f}" for n in NAMES) + " |")
    for name, other in (("slip line 25%", r["line_25"]), ("28 days before", r["k_28"])):
        mm = other["measures"]
        lines += ["", f"{name}: {other['test_releases']} test releases, {other['wrong']} wrong of "
                  f"{other['test_decisions']}. Brier combined {mm['combined']['brier']:.4f}, "
                  f"best role {other['best_role']} {mm[other['best_role']]['brier']:.4f}, "
                  f"difference [{other['intervals']['difference'][0]:+.4f}, "
                  f"{other['intervals']['difference'][1]:+.4f}]; combined ECE "
                  f"{mm['combined']['ece']:.4f}."]
    e = c["enough"]
    lines += [
        "", "| # | criterion | result | pass |", "|---|---|---|---|",
        f"| 1 | conflicts surfaced 100% | {c['surfaced']['value']:.0%} | "
        f"{'yes' if c['surfaced']['pass'] else 'no'} |",
        f"| 2 | controls held ≤ 5% | {c['false_hold']['value']:.0%} | "
        f"{'yes' if c['false_hold']['pass'] else 'no'} |",
        "| 3 | committed decisions with evidence and a combined confidence 100% | "
        + (f"{c['covered']['value']:.0%}" if c["covered"]["value"] is not None else "none")
        + " (" + ", ".join(f"{k} {v['committed']}" for k, v in r["coverage"].items())
        + f") | {'yes' if c['covered']['pass'] else 'no'} |",
        f"| 4 | combined Brier below best role ({c['brier']['best_role']}), interval below 0 | "
        f"{c['brier']['value']:.4f} vs {c['brier']['best']:.4f}, difference "
        f"[{c['brier']['difference'][0]:+.4f}, {c['brier']['difference'][1]:+.4f}] | "
        f"{'yes' if c['brier']['pass'] else 'no'} |",
        f"| 5 | combined ECE ≤ 0.10 | {c['ece']['value']:.4f} | "
        f"{'yes' if c['ece']['pass'] else 'no'} |",
        f"| 6 | ≥ 200 test releases, ≥ 20 wrong, ≤ 5% failed | {e['releases']} releases, "
        f"{e['wrong']} wrong, {e['failed_share']:.1%} failed | {'yes' if e['pass'] else 'no'} |",
        "", f"Adopted: {'yes' if r['adopted'] else 'no'}.",
    ]
    return "\n".join(lines)
