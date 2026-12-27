# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Governance gate evaluation — the deterministic core of A6.

Checks project facts (schedule, WBS, dependencies, SPI, progress) against gate criteria.
No LLM required. Each criterion is critical or not: a critical failure -> fail,
a non-critical failure -> conditional.
"""
from __future__ import annotations

from dataclasses import dataclass

from ma_pmo.agents import common
from ma_pmo.agents.cpm import compute_cpm
from ma_pmo.agents.risk_signals import compute_signals
from ma_pmo.core.i18n import tr

# Supported stage gates
GATES = ["G1-initiation", "G2-planning", "G3-execution", "G4-closure"]

# Legacy Korean gate IDs (v0.0.x) -> current IDs
_GATE_ALIASES = {
    "G1-착수": "G1-initiation",
    "G2-계획완료": "G2-planning",
    "G3-실행중간": "G3-execution",
    "G4-종료": "G4-closure",
}


def normalize_gate(gate: str) -> str:
    """Accept current IDs, legacy Korean IDs, or a bare prefix such as "G2"."""
    if gate in GATES:
        return gate
    if gate in _GATE_ALIASES:
        return _GATE_ALIASES[gate]
    prefix = gate.split("-")[0].upper()
    for g in GATES:
        if g.startswith(prefix + "-"):
            return g
    return gate


@dataclass
class Criterion:
    name: str
    passed: bool
    critical: bool
    note: str = ""
    fields: tuple[str, ...] = ()  # the tracker fields it reads: what the decision cites


def _has_cycle(tasks: list[dict]) -> bool:
    order = compute_cpm(tasks)
    # compute_cpm appends remaining nodes on cycles, so detect via the topological
    # invariant: a predecessor placed after its successor means a cycle.
    pos = {t.task_id: i for i, t in enumerate(order.tasks)}
    for t in order.tasks:
        for d in t.deps:
            if d in pos and pos[d] > pos[t.task_id]:
                return True
    return False


def _criteria(project: dict, gate: str) -> list[Criterion]:
    tasks = project.get("tasks", [])
    gate = normalize_gate(gate)
    if gate == "G1-initiation":
        return [
            Criterion(
                tr("Start date set", "착수일 설정",
                   "已设定开始日期",
                   "開始日が設定されている"), bool(project.get("planned_start")), True,
                fields=("planned_start",)
            ),
            Criterion(tr("Deadline set", "마감일 설정",
                         "已设定截止日期",
                         "期限が設定されている"), bool(project.get("deadline")), True,
                      fields=("deadline",)),
            Criterion(tr("Tasks defined", "태스크 정의됨",
                         "已定义任务", "タスクが定義されている"), len(tasks) > 0, True,
                      fields=("tasks",)),
        ]
    if gate == "G2-planning":
        all_wbs = all(t.get("wbs") for t in tasks) and bool(tasks)
        slack = None
        pf, dl = project.get("planned_finish"), project.get("deadline")
        if pf and dl:
            from datetime import datetime

            try:
                slack = (
                    datetime.strptime(dl, "%Y-%m-%d").date()
                    - datetime.strptime(pf, "%Y-%m-%d").date()
                ).days
            except ValueError:
                slack = None
        return [
            Criterion(tr("WBS assigned to all tasks", "모든 태스크 WBS 부여",
                         "所有任务都已分配 WBS",
                         "すべてのタスクにWBSが割り当てられている"), all_wbs, True,
                      fields=("tasks",)),
            Criterion(
                tr("No dependency cycles (DAG)", "의존성 순환 없음(DAG)",
                   "没有循环依赖（DAG）", "依存関係に循環がない（DAG）"),
                not _has_cycle(tasks),
                True,
                fields=("tasks",),
            ),
            Criterion(
                tr("Critical path computable", "임계경로 산출 가능",
                   "可以计算关键路径", "クリティカルパスを算出できる"), len(tasks) > 0, True,
                fields=("tasks",)
            ),
            Criterion(
                tr("Schedule slack ≥ 0", "일정 여유 ≥ 0",
                   "进度浮动时间 ≥ 0", "スケジュールの余裕 ≥ 0"),
                slack is not None and slack >= 0,
                False,
                note=(
                    tr(f"slack {slack}d", f"여유 {slack}일", f"浮动 {slack} 天", f"余裕{slack}日")
                    if slack is not None
                    else tr("not computed", "미산정", "未计算", "未算出")
                ),
                fields=("planned_finish", "deadline"),
            ),
        ]
    if gate == "G3-execution":
        spi = common.spi(project)
        sig = compute_signals(project)
        return [
            Criterion(
                "SPI ≥ 0.8", spi is not None and spi >= 0.8, True, note=f"SPI={spi}",
                fields=("planned_start", "planned_finish", "tasks"),
            ),
            Criterion(
                tr("No blocked tasks", "차단 태스크 없음",
                   "没有受阻任务", "ブロックされたタスクがない"),
                not sig.blocked_tasks,
                False,
                note=(
                    tr(f"blocked {sig.blocked_tasks}", f"차단 {sig.blocked_tasks}",
                       f"受阻 {sig.blocked_tasks}", f"ブロック {sig.blocked_tasks}")
                    if sig.blocked_tasks
                    else ""
                ),
                fields=("tasks",),
            ),
        ]
    if gate == "G4-closure":
        return [
            Criterion(
                tr("Overall progress 100%", "전체 진척 100%", "总体进度 100%", "全体の進捗100%"),
                project.get("percent_complete", 0.0) >= 100.0,
                True,
                note=f"{project.get('percent_complete', 0.0)}%",
                fields=("percent_complete", "tasks"),
            )
        ]
    raise ValueError(f"unknown gate: {gate}")


def evaluate_gate(project: dict, gate: str) -> tuple[str, list[Criterion], list[str]]:
    """Gate review -> (decision, checklist, conditions)."""
    criteria = _criteria(project, gate)
    critical_fail = [c for c in criteria if c.critical and not c.passed]
    minor_fail = [c for c in criteria if not c.critical and not c.passed]

    if critical_fail:
        decision = "fail"
    elif minor_fail:
        decision = "conditional"
    else:
        decision = "pass"

    conditions = [
        tr(f"{c.name} required ({c.note})", f"{c.name} 충족 필요 ({c.note})",
           f"需要满足：{c.name}（{c.note}）", f"{c.name}を満たすこと（{c.note}）").strip()
        for c in minor_fail
    ]
    return decision, criteria, conditions
