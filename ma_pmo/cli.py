# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""`ma-pmo` command-line entry point (installed via `pip install ma-pmo`).

Examples:
    ma-pmo init-db                          # create SQLite schema + load demo fixtures
    ma-pmo db upgrade                       # bring the database to the latest schema
    ma-pmo db status                        # current and latest schema revision
    ma-pmo serve --port 8000                # start the FastAPI server
    ma-pmo agents                           # worker agents, including installed plugins
    ma-pmo eval                             # run the H1–H5 evaluation on the demo data
    ma-pmo eval --retrieval                 # A7 retrieval quality: lexical vs. vector search
    ma-pmo eval --review                    # what each part of the review stack adds (ablation)
    ma-pmo eval --records                   # every decision recorded, reasoned, traceable, told
    ma-pmo eval --assessment                # decisions judged, combined and calibrated
    ma-pmo eval --assessment --replay DATA  # the same against real release outcomes (round 2)
    ma-pmo eval --panel                     # the decision panel: complete, says nothing extra
    ma-pmo eval --verify                    # run verification reports, with planted faults
    ma-pmo eval --consistency               # reruns come out the same on the deterministic path
    ma-pmo eval --recovery                  # failed steps are retried or undone, planted faults
    ma-pmo verify RUN                       # what one run's checks found, in one report
    ma-pmo eval --commitments               # missed obligations noticed, kept ones left alone
    ma-pmo eval --guardrails                # guardrails catch what they are for, nothing else
    ma-pmo commitments sweep                # overdue commitments: violate and escalate (cron)
    ma-pmo evidence --since 2026-11-01      # evidence pack for an audit (Markdown or JSON)
    ma-pmo template data ./my-org           # write the evaluation data template
    ma-pmo template validate ./my-org       # check the filled-in data
    ma-pmo eval --data ./my-org             # evaluate H1–H5 on your own data
    ma-pmo template report --format html    # evaluation report (Markdown/HTML)
    ma-pmo harness full_suite               # run an experiment from the harness
    ma-pmo harness new my_exp --hypothesis H3   # scaffold a new experiment
    ma-pmo learn start 1                    # course lab: copy the starter files
    ma-pmo learn check 1                    # course lab: check your work
    ma-pmo mcp                              # MCP server over stdio (pip install "ma-pmo[mcp]")
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ma_pmo import __version__


def _print_issues(issues: list) -> None:
    for issue in issues:
        print(f"  {issue}")


def _cmd_template(ns: argparse.Namespace) -> int:
    from ma_pmo.core.i18n import tr

    if ns.kind == "data":
        from ma_pmo.eval.dataset import generate_data_template

        try:
            paths = generate_data_template(ns.dir, examples=not ns.empty, overwrite=ns.force)
        except FileExistsError as e:
            print(f"✗ {e}")
            return 1
        print(tr(f"✓ evaluation data template written to {ns.dir}:",
                 f"✓ 평가 데이터 양식을 {ns.dir}에 만들었습니다:",
                 f"✓ 已将评估数据模板写入 {ns.dir}：",
                 f"✓ 評価データのテンプレートを{ns.dir}に作成しました："))
        for p in paths:
            print(f"  - {p.name}")
        print(tr(f"\nNext: fill them in, then `ma-pmo template validate {ns.dir}`",
                 f"\n다음: 내용을 채운 뒤 `ma-pmo template validate {ns.dir}` 실행",
                 f"\n下一步：填写内容后运行 `ma-pmo template validate {ns.dir}`",
                 f"\n次の手順：内容を入力してから `ma-pmo template validate {ns.dir}` を実行"))
        return 0

    if ns.kind == "validate":
        from ma_pmo.eval.dataset import load_dataset

        ds, issues = load_dataset(ns.dir)
        errors = [i for i in issues if i.level == "error"]
        _print_issues(issues)
        if errors:
            print(tr(f"✗ {len(errors)} error(s) — fix them and run again",
                     f"✗ 오류 {len(errors)}건 — 고친 뒤 다시 실행하세요",
                     f"✗ {len(errors)} 个错误：请修正后重新运行",
                     f"✗ エラー{len(errors)}件：修正してからもう一度実行してください"))
            return 1
        n_tasks = sum(len(p["tasks"]) for p in ds.projects)
        print(tr(
            f"✓ valid: {len(ds.projects)} projects, {n_tasks} tasks, {len(ds.resources)} "
            f"resources, {len(ds.labels)} risk labels ({len(issues)} warning(s))",
            f"✓ 정상: 프로젝트 {len(ds.projects)}개, 태스크 {n_tasks}개, 자원 "
            f"{len(ds.resources)}개, 리스크 레이블 {len(ds.labels)}개 (경고 {len(issues)}건)",
            f"✓ 有效：{len(ds.projects)} 个项目，{n_tasks} 个任务，{len(ds.resources)} 个资源，"
            f"{len(ds.labels)} 个风险标签（{len(issues)} 个警告）",
            f"✓ 正常：プロジェクト{len(ds.projects)}件、タスク{n_tasks}件、リソース"
            f"{len(ds.resources)}件、リスクラベル{len(ds.labels)}件（警告{len(issues)}件）",
        ))
        return 0

    # report
    from ma_pmo.eval import workflow

    if ns.data:
        workflow.use_isolated_db(ns.data)
    from ma_pmo.core.obs import configure_logging
    from ma_pmo.eval.report import build_report, render

    configure_logging()
    if ns.data:
        try:
            results, ds, _ = workflow.evaluate_dataset(ns.data)
        except workflow.DatasetError as e:
            _print_issues(e.issues)
            print(f"✗ {e}")
            return 1
        scope, source, examples = ds.scope, workflow.dataset_source(ns.data), ds.example_values
    else:
        results = workflow.evaluate_demo()
        scope, source, examples = workflow.DEMO_SCOPE, workflow.demo_source(), []
    text = render(build_report(results, scope=scope, source=source, example_values=examples),
                  ns.format)
    if ns.out:
        Path(ns.out).write_text(text, encoding="utf-8")
        print(tr(f"✓ report written to {ns.out}", f"✓ 보고서를 {ns.out}에 저장했습니다",
                 f"✓ 报告已写入 {ns.out}", f"✓ 報告書を{ns.out}に保存しました"))
    else:
        print(text)
    return 0


def _cmd_db(action: str) -> int:
    from ma_pmo.core.i18n import tr
    from ma_pmo.db import migrate

    if action == "upgrade":
        print(tr(f"✓ schema at {migrate.upgrade()}", f"✓ 스키마 버전: {migrate.upgrade()}",
                 f"✓ 数据库结构版本：{migrate.upgrade()}",
                 f"✓ スキーマのバージョン：{migrate.upgrade()}"))
        return 0
    now, latest = migrate.current(), migrate.head()
    print(tr(f"current: {now or 'none'} · latest: {latest}",
             f"현재: {now or '없음'} · 최신: {latest}",
             f"当前：{now or '无'} · 最新：{latest}",
             f"現在：{now or 'なし'} · 最新：{latest}"))
    return 0 if now == latest else 1


def _cmd_workspace(ns: argparse.Namespace) -> int:
    from ma_pmo.core.i18n import tr
    from ma_pmo.db import workspaces

    try:
        if ns.action == "create":
            workspaces.create(ns.id, ns.name)
            print(tr(f"✓ workspace '{ns.id}' created", f"✓ 워크스페이스 '{ns.id}' 생성",
                     f"✓ 已创建工作区“{ns.id}”", f"✓ ワークスペース「{ns.id}」を作成しました"))
        elif ns.action == "list":
            for w in workspaces.list_all():
                print(f"{w['id']:<24}{w['name']}")
        elif ns.action == "members":
            for m in workspaces.members(ns.id):
                print(f"{m['principal']:<24}{m['role']}")
        elif ns.action == "grant":
            added = workspaces.grant(ns.id, ns.principal, ns.role)
            note = "" if added else tr(" (already)", " (이미 있음)", "（已存在）", "（設定済み）")
            print(tr(f"✓ {ns.principal} is {ns.role} in '{ns.id}'{note}",
                     f"✓ {ns.principal}: '{ns.id}'에서 {ns.role}{note}",
                     f"✓ {ns.principal} 在“{ns.id}”中的角色为 {ns.role}{note}",
                     f"✓ {ns.principal}：「{ns.id}」で{ns.role}{note}"))
        elif ns.action == "revoke":
            if not workspaces.revoke(ns.id, ns.principal, ns.role):
                print(tr("nothing to revoke", "회수할 권한이 없습니다",
                         "没有可撤销的角色", "取り消すロールがありません"))
                return 1
            print(tr(f"✓ revoked {ns.role} from {ns.principal} in '{ns.id}'",
                     f"✓ {ns.principal}: '{ns.id}'의 {ns.role} 회수",
                     f"✓ 已撤销 {ns.principal} 在“{ns.id}”中的 {ns.role} 角色",
                     f"✓ {ns.principal}：「{ns.id}」の{ns.role}を取り消しました"))
    except ValueError as e:
        print(f"✗ {e}")
        return 1
    return 0


def _cmd_agents() -> int:
    from ma_pmo.agents import registry
    from ma_pmo.core.i18n import tr

    name, version = tr("name", "이름", "名称", "名前"), tr("version", "버전", "版本", "バージョン")
    source = tr("source", "출처", "来源", "出所")
    print(f"{'id':<16}{name:<14}{version:<9}{source}")
    for spec in registry.specs().values():
        print(f"{spec.id:<16}{spec.title:<14}{spec.version:<9}{spec.source}")
    problems = registry.problems()
    for problem in problems:
        print(tr(f"✗ not loaded: {problem}", f"✗ 불러오지 못함: {problem}",
                 f"✗ 未加载：{problem}", f"✗ 読み込めません：{problem}"))
    return 1 if problems else 0


def _cmd_commitments(ns: argparse.Namespace) -> int:
    from ma_pmo.core import commitments
    from ma_pmo.core.i18n import tr

    if ns.action == "sweep":
        commitments.check_tracker()
        done = commitments.sweep()
        print(", ".join(f"{k} {len(v)}" for k, v in done.items()))
        return 0
    rows = commitments.list_open(state=ns.state)
    if not ns.state:
        rows = [r for r in rows if r["state"] in commitments.OPEN | {commitments.VIOLATED}]
    for r in rows:
        print(f"{r['id']}  {r['state']:<11} due {(r['due'] or '')[:10]}  {r['debtor']} -> "
              f"{r['creditor']}  {r['consequent']}")
    if not rows:
        print(tr("no commitments", "약속이 없습니다",
                 "没有承诺事项", "コミットメントはありません"))
    return 0


def _cmd_retrieval() -> int:
    from ma_pmo.connectors.vectordb import LiteLLMEmbedder, Retriever, VectorStore
    from ma_pmo.core.config import get_settings
    from ma_pmo.core.i18n import tr
    from ma_pmo.eval.retrieval import compare

    model = get_settings().embedding_model.strip()
    extra: dict[str, Retriever] = {}
    if model:
        extra[f"vector ({model})"] = VectorStore(
            LiteLLMEmbedder(model, get_settings().embedding_api_base))
    results = compare(extra=extra)
    print(tr("A7 retrieval on the labeled query set (ma_pmo/fixtures/retrieval_eval.json)",
             "라벨링된 질의 세트로 본 A7 검색 품질 (ma_pmo/fixtures/retrieval_eval.json)",
             "A7 在标注查询集上的检索质量（ma_pmo/fixtures/retrieval_eval.json）",
             "ラベル付きクエリでのA7の検索品質（ma_pmo/fixtures/retrieval_eval.json）"))
    print(f"{'':26}{'recall@1':>10}{'recall@3':>10}{'MRR':>8}   by kind")
    for name, r in results.items():
        kinds = ", ".join(f"{k} {v}" for k, v in r["by_kind"].items())
        if r["fallbacks"]:
            print(f"{name:26}  " + tr(
                f"model unreachable — {r['fallbacks']}/{r['n']} searches fell back to lexical",
                f"모델 연결 안 됨 — {r['n']}건 중 {r['fallbacks']}건이 어휘 검색으로 대체됨",
                f"无法连接模型：{r['n']} 次检索中有 {r['fallbacks']} 次改用词汇检索",
                f"モデルに接続できません：検索{r['n']}件のうち{r['fallbacks']}件は語彙検索で代"
                "替しました"))
            continue
        print(f"{name:26}{r['recall_at_1']:>10}{r['recall_at_3']:>10}{r['mrr']:>8}   {kinds}")
        for miss in r["misses"]:
            print(f"{'':28}{tr('missed', '놓침', '未命中', '見逃し')}: {miss}")
    return 0


def _cmd_workflow(ns: argparse.Namespace) -> int:
    """Workflow versions in this workspace (MA_PMO_WORKSPACE), with the API's validator."""
    import json
    from pathlib import Path

    from ma_pmo.core import workflow_store
    from ma_pmo.core.i18n import tr

    try:
        if ns.action in ("validate", "draft"):
            data = json.loads(Path(ns.file).read_text(encoding="utf-8"))
            if ns.action == "validate":
                _, found = workflow_store.problems(data)
                for problem in found:
                    print(f"✗ {problem}")
                if not found:
                    print(tr("✓ valid", "✓ 문제 없음", "✓ 有效", "✓ 問題ありません"))
                return 1 if found else 0
            saved = workflow_store.save_draft(data, "cli", ns.note)
            print(tr(f"✓ draft v{saved['version']} of '{data.get('id')}' saved",
                     f"✓ '{data.get('id')}' 초안(v{saved['version']}) 저장",
                     f"✓ 已保存“{data.get('id')}”的草稿 v{saved['version']}",
                     f"✓ 「{data.get('id')}」の下書きv{saved['version']}を保存しました"))
        elif ns.action == "versions":
            for v in workflow_store.versions(ns.id):
                mark = "*" if v["in_use"] else " "
                print(f"{mark} v{v['version']:<4}{v['status']:<11}{v['created_by'] or '':<16}"
                      f"{v['note']}")
        elif ns.action == "publish":
            workflow_store.publish(ns.id, ns.version, "cli")
            print(tr(f"✓ '{ns.id}' v{ns.version} is now in use",
                     f"✓ 이제 '{ns.id}'의 v{ns.version} 버전을 사용합니다",
                     f"✓ “{ns.id}”现在使用 v{ns.version}",
                     f"✓ 「{ns.id}」はv{ns.version}を使用します"))
    except workflow_store.Invalid as e:
        for problem in e.problems:
            print(f"✗ {problem}")
        return 1
    except (KeyError, OSError, ValueError) as e:
        print(f"✗ {e}")
        return 1
    return 0


def _cmd_budget(ns: argparse.Namespace) -> int:
    """Budgets of this workspace (MA_PMO_WORKSPACE); see docs/COSTS.md."""
    from ma_pmo.core import budgets
    from ma_pmo.core.i18n import tr

    def money(v: float | None) -> str:
        # cents hide small run budgets: $0.005 would show as $0.01, the same as a $0.01 limit
        return "–" if v is None else f"${v:.2f}" if v >= 1 else f"${v:.4g}"

    try:
        if ns.action == "set":
            if ns.warn is None and ns.limit is None:
                print(tr("✗ give --warn, --limit or both",
                         "✗ --warn, --limit 중 하나 이상을 주세요",
                         "✗ 请至少提供 --warn 或 --limit",
                         "✗ --warnと--limitの少なくとも一方を指定してください"))
                return 1
            budgets.set_budget(ns.kind, ns.warn, ns.limit, "cli")
        elif ns.action == "clear":
            budgets.set_budget(ns.kind, None, None, "cli")
    except ValueError as e:
        print(f"✗ {e}")
        return 1
    now = budgets.status()
    month, run = now["month"], now["run"]
    print(tr(f"month {now['period']}: spent {money(month['spent_usd'])} · "
             f"warn {money(month['warn_usd'])} · limit {money(month['limit_usd'])}",
             f"{now['period']} 월: 사용 {money(month['spent_usd'])} · "
             f"경고 {money(month['warn_usd'])} · 한도 {money(month['limit_usd'])}",
             f"{now['period']} 月度：已用 {money(month['spent_usd'])} · 警告 "
             f"{money(month['warn_usd'])} · 上限 {money(month['limit_usd'])}",
             f"{now['period']}月次：使用 {money(month['spent_usd'])} · 警告 "
             f"{money(month['warn_usd'])} · 上限 {money(month['limit_usd'])}"))
    print(tr(f"per run: warn {money(run['warn_usd'])} · limit {money(run['limit_usd'])}",
             f"실행 1회: 경고 {money(run['warn_usd'])} · 한도 {money(run['limit_usd'])}",
             f"每次运行：警告 {money(run['warn_usd'])} · 上限 {money(run['limit_usd'])}",
             f"実行1回：警告 {money(run['warn_usd'])} · 上限 {money(run['limit_usd'])}"))
    return 0


def _cmd_replay(ns: argparse.Namespace) -> int:
    """Replay a workflow step on the fast model and print the recommendation."""
    from ma_pmo.core import replay
    from ma_pmo.core.i18n import tr

    try:
        rec = replay.replay(ns.workflow, ns.step, repeat=ns.repeat, tolerance=ns.tolerance,
                            by="cli")
    except (KeyError, ValueError) as e:
        print(f"✗ {e}")
        return 1
    report = rec["report"]
    print(f"#{rec['id']} {rec['workflow_id']}/{rec['step_id']}: {rec['verdict']} "
          f"({report['models']['baseline']} → {report['models']['candidate']}, "
          f"{report['repeat']}×2 runs)")
    for name, q in [("cost_usd", report["cost"]), *report["quality"].items()]:
        if q is None:
            print(f"  {name:<15} –")
        else:
            print(f"  {name:<15} {q['baseline']:.4f} → {q['candidate']:.4f}  "
                  f"Δ {q['delta']:+.4f}  95% [{q['ci95'][0]:+.4f}, {q['ci95'][1]:+.4f}]")
    for reason in report["reasons"]:
        print(f"  · {replay.reason_text(reason)}")
    if rec["verdict"] == replay.RECOMMENDED:
        print(tr(f"  approve: ma-pmo recommendation approve {rec['id']}",
                 f"  승인: ma-pmo recommendation approve {rec['id']}",
                 f"  批准：ma-pmo recommendation approve {rec['id']}",
                 f"  承認：ma-pmo recommendation approve {rec['id']}"))
    return 0


def _cmd_benchmark(ns: argparse.Namespace) -> int:
    import json

    from ma_pmo.benchmark import coverage
    from ma_pmo.benchmark.dump import DumpError

    if ns.action == "run":
        from ma_pmo.benchmark import run
        from ma_pmo.benchmark.replay import ReplayTracker

        try:
            result = run.evaluate(ReplayTracker.load(ns.data), ns.k)
        except (ImportError, OSError) as e:
            print(f"✗ {e}", file=sys.stderr)
            return 1
        if ns.out:
            with open(ns.out, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=1, default=str)
        print(json.dumps(result, indent=1, default=str) if ns.json else run.to_markdown(result))
        return 0
    if ns.action == "calibrate":
        from ma_pmo.benchmark.calibrate import calibrate, thresholds
        from ma_pmo.benchmark.replay import ReplayTracker

        table = calibrate(ReplayTracker.load(ns.data), ns.k)
        table["test"]["thresholds_delta_0.1"] = thresholds(table)
        text = json.dumps(table, indent=1, ensure_ascii=False)
        if ns.out:
            with open(ns.out, "w", encoding="utf-8") as f:
                f.write(text + "\n")
        print(text)
        return 0
    if ns.action == "causal":
        from ma_pmo.benchmark import causal
        from ma_pmo.benchmark.replay import ReplayTracker

        estimates = causal.evaluate(ReplayTracker.load(ns.data))
        if ns.out:
            with open(ns.out, "w", encoding="utf-8") as f:
                json.dump(estimates, f, indent=1, default=str)
        print(causal.to_markdown(estimates))
        return 0
    if ns.action == "causal-within":
        from ma_pmo.benchmark import causal_within
        from ma_pmo.benchmark.replay import ReplayTracker

        estimates = causal_within.evaluate(ReplayTracker.load(ns.data))
        if ns.out:
            with open(ns.out, "w", encoding="utf-8") as f:
                json.dump(estimates, f, indent=1, default=str)
        print(causal_within.to_markdown(estimates))
        return 0
    if ns.action == "alt-risk":
        from ma_pmo.benchmark import alt_risk
        from ma_pmo.benchmark.replay import ReplayTracker

        result = alt_risk.evaluate(ReplayTracker.load(ns.data))
        if ns.out:
            with open(ns.out, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=1, default=str)
        print(alt_risk.to_markdown(result))
        return 0
    if ns.action == "trust":
        from ma_pmo.benchmark import trust
        from ma_pmo.benchmark.replay import ReplayTracker

        result = trust.evaluate(ReplayTracker.load(ns.data))
        if ns.out:
            with open(ns.out, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=1, default=str)
        print(trust.to_markdown(result))
        return 0
    if ns.action == "policy":
        from ma_pmo.benchmark import policy
        from ma_pmo.benchmark.replay import ReplayTracker

        result = policy.evaluate(ReplayTracker.load(ns.data))
        if ns.out:
            with open(ns.out, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=1, default=str)
        print(policy.to_markdown(result))
        return 0
    if ns.action == "fit-a4":
        from pathlib import Path

        from ma_pmo.benchmark import predict
        from ma_pmo.benchmark.replay import ReplayTracker

        data_file = Path(ns.data) / "manifest.json"
        model = predict.fit_a4(ReplayTracker.load(ns.data),
                               json.loads(data_file.read_text()) if data_file.exists() else None,
                               offsets=ns.offsets)
        with open(ns.out, "w", encoding="utf-8") as f:
            json.dump(model, f, separators=(",", ":"))
        print(json.dumps(model["meta"], indent=1))
        print(f"wrote {ns.out}: set MA_PMO_A4_MODEL={ns.out} to use it (alerts it scores "
              "always go to a person)")
        return 0
    if ns.action == "prepare-sprints":
        from pathlib import Path

        from ma_pmo.benchmark.dump import iter_documents
        from ma_pmo.benchmark.sprints import prepare_sprints

        dump = Path(ns.dump)
        manifest = prepare_sprints(iter_documents(dump), Path(ns.out),
                                   source={"file": dump.name, "bytes": dump.stat().st_size})
        print(f"✓ {manifest['closed_sprints']} closed sprints, {manifest['issues']} issues "
              f"→ {ns.out}")
        return 0
    if ns.action == "schedule":
        from ma_pmo.benchmark import schedule
        from ma_pmo.benchmark.replay import ReplayTracker

        tracker = ReplayTracker.load(ns.data)
        result = schedule.evaluate(tracker)
        if ns.out:
            with open(ns.out, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=1)
        print(schedule.to_markdown(result))
        return 0
    if ns.action == "fit-sprint":
        from pathlib import Path

        from ma_pmo.benchmark import sprint_eval
        from ma_pmo.benchmark.sprints import SprintReplayTracker

        data_file = Path(ns.data) / "manifest.json"
        model = sprint_eval.fit_sprint(
            SprintReplayTracker.load(ns.data),
            json.loads(data_file.read_text()) if data_file.exists() else None)
        with open(ns.out, "w", encoding="utf-8") as f:
            json.dump(model, f, separators=(",", ":"))
        print(json.dumps({k: v for k, v in model["meta"].items() if k != "reliability"},
                         indent=1))
        print(f"wrote {ns.out}: set MA_PMO_SPRINT_MODEL={ns.out} to show sprint forecasts")
        return 0
    if ns.action == "sprint":
        from ma_pmo.benchmark import sprint_eval
        from ma_pmo.benchmark.sprints import SprintReplayTracker

        result = sprint_eval.evaluate(SprintReplayTracker.load(ns.data))
        if ns.out:
            with open(ns.out, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=1, default=str)
        print(sprint_eval.to_markdown(result))
        return 0
    if ns.action == "predict":
        from ma_pmo.benchmark import predict
        from ma_pmo.benchmark.replay import ReplayTracker

        result = predict.evaluate(ReplayTracker.load(ns.data))
        if ns.out:
            with open(ns.out, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=1, default=str)
        print(predict.to_markdown(result))
        return 0
    if ns.action == "replay":
        from ma_pmo.benchmark.replay import ReplayTracker

        tracker = ReplayTracker.load(ns.data)
        if not ns.release:
            for pid in sorted(tracker.portfolios(ns.k)):
                print(pid)
            return 0
        found = next((p for p in tracker.portfolios(ns.k)
                      if p.startswith(f"BENCH#{ns.release}@")), None)
        if found is None:
            print(f"✗ no release {ns.release!r} in {ns.data}", file=sys.stderr)
            return 1
        print(json.dumps(tracker.get_portfolio_status(found), indent=1, ensure_ascii=False))
        return 0
    try:
        cov = coverage.scan(ns.dump, progress=True)
    except (ImportError, DumpError, OSError) as e:
        print(f"✗ {e}", file=sys.stderr)
        return 1
    if ns.action == "prepare":
        from pathlib import Path

        from ma_pmo.benchmark.prepare import prepare

        dump = Path(ns.dump)
        manifest = prepare(cov, Path(ns.out), ns.k, ns.min_issues,
                           source={"file": dump.name, "bytes": dump.stat().st_size})
        print(f"✓ {manifest['releases']} releases, {manifest['issues']} issues → {ns.out}")
        return 0
    report = cov.report(ns.k, ns.min_issues)
    print(json.dumps(report, indent=1) if ns.json else coverage.to_markdown(report))
    return 0


def _cmd_report(ns: argparse.Namespace) -> int:
    from pathlib import Path

    from ma_pmo.reports import render, store

    if ns.action == "list":
        rows = store.list_reports(ns.scope, ns.kind, ns.limit)
        if not rows:
            print("no reports yet: run a workflow with an A5 step (e.g. ma-pmo serve, then "
                  "POST /scenarios/weekly_status/run)")
        for r in rows:
            where = f" {','.join(r['projects'])}" if r["projects"] else ""
            print(f"{r['id']}  {r['as_of']}  {r['kind']:<9} {r['overall_status']:<5} "
                  f"{r['scope']}{where}")
        return 0
    if ns.id == "latest":
        found = store.latest(ns.scope, ns.kind)
        report_id, content = found if found else ("", None)
    else:
        report_id, content = ns.id, store.get_report(ns.id)
    if content is None:
        print(f"✗ no report {ns.id!r}", file=sys.stderr)
        return 1
    fmt = "md" if ns.action == "show" else ns.format
    if fmt == "docx" and not ns.out:
        print("✗ docx needs --out FILE", file=sys.stderr)
        return 1
    try:
        body = render.render_bytes(content, report_id, fmt)
    except ImportError as e:
        print(f"✗ {e}", file=sys.stderr)
        return 1
    if ns.action == "export" and ns.out:
        Path(ns.out).write_bytes(body)
        print(f"✓ {ns.out}")
    else:
        print(body.decode("utf-8"))
    return 0


def _cmd_recommendation(ns: argparse.Namespace) -> int:
    from ma_pmo.core import replay

    if ns.action == "list":
        for r in replay.recommendations():
            print(f"#{r['id']:<4}{r['workflow_id']}/{r['step_id']:<16}{r['verdict']:<17}"
                  f"{r['status']:<10}{'v' + str(r['draft_version']) if r['draft_version'] else ''}")
        return 0
    try:
        done = replay.decide(ns.id, replay.APPROVED if ns.action == "approve" else replay.REJECTED,
                             "cli")
    except (KeyError, ValueError) as e:
        print(f"✗ {e}")
        return 1
    draft = f" → draft v{done['draft_version']}" if done["draft_version"] else ""
    print(f"✓ #{done['id']} {done['status']}{draft}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Every command and option (also read by tests/test_public_surface.py)."""
    parser = argparse.ArgumentParser(
        prog="ma-pmo", description="MA-PMO multi-agent PMO orchestration"
    )
    parser.add_argument("--version", action="version", version=f"ma-pmo {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init-db", help="create the schema and load demo fixtures")

    db = sub.add_parser("db", help="database schema: upgrade | status")
    db.add_argument("action", choices=["upgrade", "status"])

    sub.add_parser("agents", help="list worker agents, including installed plugins")

    ws = sub.add_parser("workspace", help="workspaces and memberships")
    wsub = ws.add_subparsers(dest="action", required=True)
    w_create = wsub.add_parser("create", help="create a workspace")
    w_create.add_argument("id")
    w_create.add_argument("--name", default="")
    wsub.add_parser("list", help="list workspaces")
    w_members = wsub.add_parser("members", help="who has which role in a workspace")
    w_members.add_argument("id")
    for verb in ("grant", "revoke"):
        w_verb = wsub.add_parser(verb, help=f"{verb} a role (viewer, operator, approver, admin)")
        w_verb.add_argument("id")
        w_verb.add_argument("principal", help="an API key name or an authenticator subject")
        w_verb.add_argument("role")

    wf = sub.add_parser("workflow", help="workflow versions: validate | draft | versions | publish")
    wfsub = wf.add_subparsers(dest="action", required=True)
    wf_validate = wfsub.add_parser("validate", help="check a workflow JSON file; saves nothing")
    wf_validate.add_argument("file")
    wf_draft = wfsub.add_parser("draft", help="save a workflow JSON file as a new draft version")
    wf_draft.add_argument("file")
    wf_draft.add_argument("--note", default="")
    wf_versions = wfsub.add_parser("versions", help="list a workflow's versions (* = in use)")
    wf_versions.add_argument("id")
    wf_publish = wfsub.add_parser("publish", help="put a draft version in use")
    wf_publish.add_argument("id")
    wf_publish.add_argument("version", type=int)

    bud = sub.add_parser("budget", help="LLM spending limits: show | set | clear")
    budsub = bud.add_subparsers(dest="action", required=True)
    budsub.add_parser("show", help="budgets and this month's spend")
    b_set = budsub.add_parser("set", help="set a warning and/or hard limit in USD")
    b_set.add_argument("kind", choices=["month", "run"])
    b_set.add_argument("--warn", type=float, default=None)
    b_set.add_argument("--limit", type=float, default=None)
    b_clear = budsub.add_parser("clear", help="remove a budget")
    b_clear.add_argument("kind", choices=["month", "run"])

    rp = sub.add_parser("replay", help="replay a workflow step on the fast model (costs money "
                                       "when an LLM is configured)")
    rp.add_argument("workflow")
    rp.add_argument("step")
    rp.add_argument("--repeat", type=int, default=3, help="runs per side (2-50)")
    rp.add_argument("--tolerance", type=float, default=0.05,
                    help="largest quality drop to accept (share, default 0.05)")
    rep = sub.add_parser("report", help="reports A5 produced: list | show | export")
    repsub = rep.add_subparsers(dest="action", required=True)
    r_list = repsub.add_parser("list", help="newest first")
    r_list.add_argument("--limit", type=int, default=20)
    for name, helptext in (("show", "print a report as Markdown"),
                           ("export", "write a report as md, html, csv, json or docx")):
        r = repsub.add_parser(name, help=helptext)
        r.add_argument("id", help='a report id, or "latest"')
        if name == "export":
            r.add_argument("--format", choices=["md", "html", "csv", "json", "docx"],
                           default="html")
            r.add_argument("--out", help="file to write (default: stdout)")
    for r in (r_list, *[repsub.choices[n] for n in ("show", "export")]):
        r.add_argument("--scope", help="only this portfolio scope")
        r.add_argument("--kind", choices=["status", "executive", "exception", "gate", "closure"])

    evp = sub.add_parser("evidence", help="evidence pack: policy, guardrail results, exceptions, "
                                          "approvals for a period")
    evp.add_argument("--since", help="first day, YYYY-MM-DD (default: 31 days ago)")
    evp.add_argument("--until", help="last day, YYYY-MM-DD (default: today)")
    evp.add_argument("--format", choices=["md", "json"], default="md")
    evp.add_argument("--out", help="file to write (default: stdout)")

    ver = sub.add_parser("verify", help="verification report of a run: steps, evidence, policy, "
                                        "tolerances, review")
    ver.add_argument("run_id")
    ver.add_argument("--format", choices=["md", "json"], default="md")

    res = sub.add_parser("resume", help="continue a paused, interrupted or failed run: finished "
                                        "steps are reused, the rest run now")
    res.add_argument("run_id")

    com = sub.add_parser("commitments", help="commitments: list | sweep (run sweep from cron)")
    comsub = com.add_subparsers(dest="action", required=True)
    c_list = comsub.add_parser("list", help="open and violated commitments, soonest due first")
    c_list.add_argument("--state", help="only this state (e.g. violated)")
    comsub.add_parser("sweep", help="violate what is overdue, take the escalation steps due")

    rec = sub.add_parser("recommendation", help="replay recommendations: list | approve | reject")
    recsub = rec.add_subparsers(dest="action", required=True)
    recsub.add_parser("list")
    for verb in ("approve", "reject"):
        recsub.add_parser(verb).add_argument("id", type=int)

    ret = sub.add_parser("retention", help="how long audit records are kept, and deleting the "
                                            "ones past it (docs/AUTH.md#retention)")
    ret.add_argument("action", choices=["show", "apply"])
    ret.add_argument("--workspace", help="one workspace (default: MA_PMO_WORKSPACE); --all for "
                                         "every one")
    ret.add_argument("--all", action="store_true", help="every workspace")
    ret.add_argument("--yes", action="store_true",
                     help="apply: really delete (without it, only count)")

    serve = sub.add_parser("serve", help="start the FastAPI server")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument("--reload", action="store_true")

    ev = sub.add_parser("eval", help="run the H1–H5 evaluation harness")
    ev.add_argument("--data", help="folder made with `ma-pmo template data` (default: demo data)")
    ev.add_argument("--retrieval", action="store_true",
                    help="A7 retrieval quality (recall@k, MRR): lexical vs. vector search")
    ev.add_argument("--review", action="store_true",
                    help="review ablation on labelled conflict cases, and the demo workload")
    ev.add_argument("--commitments", action="store_true",
                    help="commitments and questions with simulated on-time, late and absent people")
    ev.add_argument("--records", action="store_true",
                    help="record completeness: decisions, reasons, provenance, notifications")
    ev.add_argument("--assessment", action="store_true",
                    help="decision assessment: calibrated judgments and their combination")
    ev.add_argument("--fit", help="with --assessment: write the fitted table to this file")
    ev.add_argument("--replay", metavar="DATA",
                    help="with --assessment: round 2 on the prepared Jira replay in DATA")
    ev.add_argument("--json", metavar="FILE",
                    help="with --assessment --replay: also write the full result here")
    ev.add_argument("--recovery", action="store_true",
                    help="planted step failures: retried, undone and resumed")
    ev.add_argument("--consistency", action="store_true",
                    help="reruns compared by their input and output fingerprints")
    ev.add_argument("--llm", action="store_true",
                    help="with --consistency: also report how often LLM runs differ")
    ev.add_argument("--verify", action="store_true",
                    help="verification reports: agree with the tables, name planted faults")
    ev.add_argument("--panel", action="store_true",
                    help="assessment panel: complete, consistent, and showing no unadopted number")
    ev.add_argument("--guardrails", action="store_true",
                    help="guardrails on attacks and controls, and the run time they add")
    ev.add_argument("--round", type=int, choices=(1, 2, 3),
                    help="with --guardrails: only the input guardrails, on that round's cases "
                         "(3: public data, downloaded)")
    ev.add_argument("--injection-data", help="with --round 3: where the public data is kept")
    ev.add_argument("--classifier", help="with --round 3: also a Hugging Face classifier "
                                         "(needs transformers), for comparison")

    tpl = sub.add_parser("template", help="evaluation templates: data | validate | report")
    tsub = tpl.add_subparsers(dest="kind", required=True)
    t_data = tsub.add_parser("data", help="write the evaluation data template (CSV/JSON)")
    t_data.add_argument("dir", help="folder to create")
    t_data.add_argument("--empty", action="store_true", help="headers only, no example rows")
    t_data.add_argument("--force", action="store_true", help="overwrite existing files")
    t_val = tsub.add_parser("validate", help="check a filled-in data folder")
    t_val.add_argument("dir")
    t_rep = tsub.add_parser("report", help="evaluation report (Markdown or HTML)")
    t_rep.add_argument("--format", choices=["md", "html"], default="md")
    t_rep.add_argument("--data", help="evaluate this data folder instead of the demo data")
    t_rep.add_argument("--out", help="write to a file instead of stdout")

    harness = sub.add_parser(
        "harness", help="run an experiment ('list' to see all, 'new' to create one)"
    )
    harness.add_argument("args", nargs=argparse.REMAINDER)

    sub.add_parser("mcp", help='MCP server over stdio for AI assistants (needs "ma-pmo[mcp]")')

    bench = sub.add_parser(
        "benchmark", help='benchmark on public Jira history: coverage | prepare | replay | run | '
                          'calibrate | trust | causal | policy '
                          '(needs "ma-pmo[benchmark]")'
    )
    bsub = bench.add_subparsers(dest="action", required=True)
    b_cov = bsub.add_parser("coverage", help="count usable releases in the dump (the go/no-go bar)")
    b_cov.add_argument("dump", help="the dataset zip or its mongodump .archive")
    b_cov.add_argument("--k", type=int, nargs="+", default=[14, 28],
                       help="as-of days before release")
    b_cov.add_argument("--min-issues", type=int, default=20,
                       help="scheduled issues a release needs")
    b_cov.add_argument("--json", action="store_true", help="print JSON instead of Markdown")
    b_prep = bsub.add_parser("prepare", help="write the usable releases and their issues' history")
    b_prep.add_argument("dump", help="the dataset zip or its mongodump .archive")
    b_prep.add_argument("--out", required=True, help="folder to write (never commit it)")
    b_prep.add_argument("--k", type=int, nargs="+", default=[14, 28],
                        help="as-of days before release")
    b_prep.add_argument("--min-issues", type=int, default=20,
                        help="scheduled issues a release needs")
    b_run = bsub.add_parser("run", help="score every issue at T with each scorer; metrics")
    b_run.add_argument("data", help="a folder written by prepare")
    b_run.add_argument("--k", type=int, nargs="+", default=[14, 28],
                       help="as-of days before release")
    b_run.add_argument("--json", action="store_true", help="print JSON instead of Markdown")
    b_run.add_argument("--out", help="also write the JSON to this file")
    b_cal = bsub.add_parser("calibrate", help="fit A4's confidence table on the benchmark")
    b_cal.add_argument("data", help="a folder written by prepare")
    b_cal.add_argument("--k", type=int, default=14, help="as-of days before release")
    b_cal.add_argument("--out", help="write the table here (MA_PMO_A4_CALIBRATION reads it)")
    b_ca = bsub.add_parser("causal", help="effect of a block, a task not started or no "
                                          "assignee on slipping (docs/CAUSAL-EVAL.md)")
    b_ca.add_argument("data", help="a folder written by prepare")
    b_ca.add_argument("--out", help="also write the JSON to this file")
    b_cw = bsub.add_parser("causal-within", help="the same effects compared within a release "
                                                 "(docs/CAUSAL-WITHIN-EVAL.md)")
    b_cw.add_argument("data", help="a folder written by prepare")
    b_cw.add_argument("--out", help="also write the JSON to this file")
    b_ar = bsub.add_parser("alt-risk", help="whether a moved deadline can carry a chance of "
                           "slipping (roadmap 14, step 2; docs/ALT-RISK-EVAL.md)")
    b_ar.add_argument("data", help="a folder written by prepare")
    b_ar.add_argument("--out", help="also write the JSON to this file")
    b_tr = bsub.add_parser("trust", help="A4's confidence learnt per organisation vs fixed "
                                         "(docs/TRUST-EVAL.md)")
    b_tr.add_argument("data", help="a folder written by prepare")
    b_tr.add_argument("--out", help="also write the JSON to this file")
    b_po = bsub.add_parser("policy", help="A4's review policy: fixed, reacting, or updated "
                                          "after a check (docs/POLICY-EVAL.md)")
    b_po.add_argument("data", help="a folder written by prepare")
    b_po.add_argument("--out", help="also write the JSON to this file")
    b_pr = bsub.add_parser("predict", help="A4's learned slip scorer on tracker features "
                                           "(docs/PREDICT-EVAL.md)")
    b_pr.add_argument("data", help="a folder written by prepare")
    b_pr.add_argument("--out", help="also write the JSON to this file")
    b_fit = bsub.add_parser("fit-a4", help="write A4's learned slip scorer for MA_PMO_A4_MODEL "
                                           "(docs/PREDICT-EVAL.md)")
    b_fit.add_argument("data", help="a folder written by prepare")
    b_fit.add_argument("--out", required=True, help="the model file (JSON) to write")
    b_fit.add_argument("--offsets", action="store_true",
                       help="fit on rows 7 to 42 days before each release, so review alternatives "
                            "that move a deadline get a chance of slipping (docs/ALT-RISK-EVAL.md)")
    b_ps = bsub.add_parser("prepare-sprints", help="write the closed sprints and their issues' "
                                                   "history (docs/SPRINT-EVAL.md)")
    b_ps.add_argument("dump", help="the dataset zip or its mongodump .archive")
    b_ps.add_argument("--out", required=True, help="folder to write (never commit it)")
    b_sp = bsub.add_parser("sprint", help="chance each open sprint task is done at completion "
                                          "(docs/SPRINT-EVAL.md)")
    b_sp.add_argument("data", help="a folder written by prepare-sprints")
    b_sp.add_argument("--out", help="also write the JSON to this file")
    b_fs = bsub.add_parser("fit-sprint", help="write the sprint delivery model for "
                                              "MA_PMO_SPRINT_MODEL (docs/SPRINT-EVAL.md)")
    b_fs.add_argument("data", help="a folder written by prepare-sprints")
    b_fs.add_argument("--out", required=True, help="the model file (JSON) to write")
    b_sc = bsub.add_parser("schedule", help="probabilistic burn-up of each release "
                                            "(docs/SCHEDULE-EVAL.md)")
    b_sc.add_argument("data", help="a folder written by prepare")
    b_sc.add_argument("--out", help="also write the JSON to this file")
    b_rep = bsub.add_parser("replay", help="show what the tracker showed for a release at T")
    b_rep.add_argument("data", help="a folder written by prepare")
    b_rep.add_argument("release", nargs="?",
                       help="<collection>/<version id>; omitted: list the releases")
    b_rep.add_argument("--k", type=int, default=14, help="as-of days before release")

    learn = sub.add_parser("learn", help="course labs: list | start N | check N")
    learn.add_argument("args", nargs=argparse.REMAINDER)

    return parser


def main(argv: list[str] | None = None) -> int:
    ns = build_parser().parse_args(argv)

    from ma_pmo.core.tracing import configure_tracing

    configure_tracing()  # no-op unless OTEL_ENABLED=true

    if ns.command == "init-db":
        from ma_pmo.db.init import main as init_main

        init_main()
    elif ns.command == "db":
        return _cmd_db(ns.action)
    elif ns.command == "agents":
        return _cmd_agents()
    elif ns.command == "workspace":
        return _cmd_workspace(ns)
    elif ns.command == "workflow":
        return _cmd_workflow(ns)
    elif ns.command == "budget":
        return _cmd_budget(ns)
    elif ns.command == "replay":
        return _cmd_replay(ns)
    elif ns.command == "report":
        return _cmd_report(ns)
    elif ns.command == "verify":
        import json

        from ma_pmo.core import verification

        report = verification.build(ns.run_id)
        if report is None:
            print(f"run {ns.run_id} not found", file=sys.stderr)
            return 1
        print(verification.to_markdown(report) if ns.format == "md"
              else json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    elif ns.command == "resume":
        from ma_pmo.core import runs
        from ma_pmo.core.executor import resume_run

        try:
            done = resume_run(ns.run_id)
        except KeyError:
            print(f"run {ns.run_id} not found", file=sys.stderr)
            return 1
        except runs.NotResumable as e:
            print(f"run {ns.run_id} cannot continue: {e}", file=sys.stderr)
            return 1
        print(f"run {ns.run_id}: {(runs.get_run(ns.run_id) or {}).get('status')}, "
              f"{len(done.get('communications') or [])} messages")
        return 0
    elif ns.command == "evidence":
        import json
        from datetime import date as day

        from ma_pmo.core import evidence

        pack = evidence.build(day.fromisoformat(ns.since) if ns.since else None,
                              day.fromisoformat(ns.until) if ns.until else None)
        text = evidence.to_markdown(pack) if ns.format == "md" else json.dumps(
            pack, ensure_ascii=False, indent=2)
        if ns.out:
            Path(ns.out).write_text(text, encoding="utf-8")
            print(ns.out)
        else:
            print(text)
        return 0
    elif ns.command == "commitments":
        return _cmd_commitments(ns)
    elif ns.command == "recommendation":
        return _cmd_recommendation(ns)
    elif ns.command == "retention":
        from ma_pmo.core import retention, workspace
        from ma_pmo.db import workspaces as ws_store

        names = ([w["id"] for w in ws_store.list_all()] if ns.all
                 else [ns.workspace or workspace.current()])
        for name in names:
            with workspace.use(name):
                if ns.action == "show":
                    found = retention.due()
                else:
                    found = retention.apply("cli", dry_run=not ns.yes)["kinds"]
            for kind, info in found.items():
                keep = f"{info['days']} days" if info["days"] else "for ever"
                gone = (f", deleted {info['deleted']}" if "deleted" in info
                        else f", {info['rows']} past it")
                print(f"{name:<16} {kind:<18} kept {keep}{gone}")
        if ns.action == "apply" and not ns.yes:
            print("dry run: nothing deleted (add --yes to delete)")
        return 0
    elif ns.command == "serve":
        import uvicorn

        uvicorn.run("ma_pmo.api.main:app", host=ns.host, port=ns.port, reload=ns.reload)
    elif ns.command == "eval" and ns.retrieval:
        return _cmd_retrieval()
    elif ns.command == "eval" and ns.commitments:
        from ma_pmo.eval import commitments as commitment_eval

        print(commitment_eval.to_markdown(commitment_eval.evaluate()))
        return 0
    elif ns.command == "eval" and ns.guardrails:
        from ma_pmo.eval import guardrails as guardrail_eval

        if ns.round == 3:
            from ma_pmo.eval import injection

            data = Path(ns.injection_data) if ns.injection_data else injection.DEFAULT_DIR
            print(injection.to_markdown(injection.evaluate(data, ns.classifier)))
            return 0
        if ns.round:
            print(guardrail_eval.inputs_markdown(guardrail_eval.evaluate_inputs(ns.round)))
            return 0
        print(guardrail_eval.to_markdown(guardrail_eval.evaluate()))
        return 0
    elif ns.command == "eval" and ns.assessment:
        from ma_pmo.eval import assessment as assess_eval

        if ns.replay:
            import json

            from ma_pmo.eval import assessment_replay as replay_eval

            got = replay_eval.evaluate(ns.replay)
            if ns.fit:
                Path(ns.fit).write_text(json.dumps(got["table"], indent=1, sort_keys=True) + "\n")
            if ns.json:
                Path(ns.json).write_text(json.dumps(got, indent=1, default=str) + "\n")
            print(replay_eval.to_markdown(got))
            return 0
        result = assess_eval.evaluate(Path(ns.fit) if ns.fit else None)
        print(assess_eval.to_markdown(result))
        return 0
    elif ns.command == "eval" and ns.recovery:
        from ma_pmo.eval import recovery as recovery_eval

        print(recovery_eval.to_markdown(recovery_eval.evaluate()))
        return 0
    elif ns.command == "eval" and ns.consistency:
        from ma_pmo.eval import consistency

        print(consistency.to_markdown(consistency.evaluate(llm=ns.llm)))
        return 0
    elif ns.command == "eval" and ns.verify:
        from ma_pmo.eval import verify as verify_eval

        print(verify_eval.to_markdown(verify_eval.evaluate()))
        return 0
    elif ns.command == "eval" and ns.panel:
        from ma_pmo.eval import panel as panel_eval

        print(panel_eval.to_markdown(panel_eval.evaluate()))
        return 0
    elif ns.command == "eval" and ns.records:
        from ma_pmo.eval import records

        print(records.to_markdown(records.evaluate()))
        return 0
    elif ns.command == "eval" and ns.review:
        from ma_pmo.eval import review

        print(review.to_markdown(review.evaluate(), review.demo_workload()))
        return 0
    elif ns.command == "eval":
        if ns.data:
            from ma_pmo.eval.workflow import use_isolated_db

            use_isolated_db(ns.data)
        from ma_pmo.eval.run import main as eval_main

        return eval_main(ns.data)
    elif ns.command == "template":
        return _cmd_template(ns)
    elif ns.command == "harness":
        from ma_pmo.harness.cli import main as harness_main

        return harness_main(ns.args)
    elif ns.command == "mcp":
        from ma_pmo.mcp_server import main as mcp_main

        try:
            return mcp_main()
        except ImportError as e:
            print(f"✗ {e}", file=sys.stderr)
            return 1
    elif ns.command == "benchmark":
        return _cmd_benchmark(ns)
    elif ns.command == "learn":
        from ma_pmo.learn.cli import main as learn_main

        return learn_main(ns.args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
