# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Evaluation report template — turn H1–H5 results into a paper/executive-ready report.

    ma-pmo template report --format md|html [--data ./my-org] [--out report.html]
    GET /eval/report?format=md|html

The report has: a verdict table (one row per hypothesis), per-hypothesis details, the
five-axis KPI summary, the data source and the standard limitations. Text follows the
active language (English, Korean, Chinese or Japanese).
"""
from __future__ import annotations

import html
from datetime import UTC, datetime
from typing import Any

from ma_pmo import __version__
from ma_pmo.core.i18n import HTML_LANG, get_lang, tr
from ma_pmo.eval.aggregate import metric_summary

# verdict keys -> (English, Korean, Chinese, Japanese, colour for HTML)
_VERDICT = {
    "supported": ("Supported", "지지됨", "得到支持", "支持された", "#1a7f37"),
    "not_supported": ("Not supported", "지지 안 됨", "未得到支持", "支持されず", "#cf222e"),
    "partial": ("Partly supported", "부분 지지", "部分支持", "一部支持", "#9a6700"),
    "insufficient": ("Insufficient data", "데이터 부족", "数据不足", "データ不足", "#6e7781"),
}

_KPI_ROWS = [
    ("time", "report_cycle_time_sec", ("Report cycle time (s)", "보고 주기 시간(초)",
                                       "报告周期（秒）", "報告サイクル時間（秒）")),
    ("resource", "utilization_pct", ("Utilization (%)", "활용률(%)", "利用率（%）", "稼働率（%）")),
    ("resource", "idle_pct", ("Idle rate (%)", "유휴율(%)", "空闲率（%）", "空き率（%）")),
    ("delivery", "spi", ("SPI", "SPI")),
    ("delivery", "projected_slippage_days", ("Projected slippage (days)", "예상 지연(일)",
                                             "预计延期（天）", "予測遅延（日）")),
    ("delivery", "gate_review", ("Gate score (0–1)", "게이트 점수(0~1)", "阶段门得分（0–1）",
                                 "ゲート得点（0〜1）")),
    ("risk", "risk_lead_time_days", ("Risk lead time (days)", "리스크 선행시간(일)",
                                     "风险提前期（天）", "リスクの先行日数")),
    ("risk", "risk_detected", ("Risks detected", "탐지 리스크 수", "发现的风险数", "検出リスク数")),
    ("cost", "llm_tokens_total", ("LLM tokens", "LLM 토큰", "LLM 令牌数", "LLMトークン")),
]


def _fmt(v: Any, digits: int = 2) -> str:
    if v is None:
        return "–"
    if isinstance(v, float):
        return f"{v:.{digits}f}".rstrip("0").rstrip(".") if v != int(v) else str(int(v))
    return str(v)


def summarize(results: dict) -> list[dict]:
    """One row per hypothesis: claim, key evidence, verdict key."""
    h1, h2, h3, h4, h5 = (results.get(k, {}) for k in ("H1", "H2", "H3", "H4", "H5"))
    rows = []

    red = h1.get("reduction_pct")
    rows.append({
        "id": "H1",
        "claim": tr("Agents shorten the report cycle", "에이전트가 보고 주기를 단축한다",
                    "智能体缩短报告周期", "エージェントは報告サイクルを短縮する"),
        "evidence": tr(
            f"manual {_fmt(h1.get('baseline_manual_sec'))}s → automated "
            f"{_fmt(h1.get('automated_avg_sec'))}s ({_fmt(red, 1)}% shorter, n={h1.get('n', 0)})",
            f"수작업 {_fmt(h1.get('baseline_manual_sec'))}초 → 자동 "
            f"{_fmt(h1.get('automated_avg_sec'))}초 ({_fmt(red, 1)}% 단축, n={h1.get('n', 0)})",
            f"人工 {_fmt(h1.get('baseline_manual_sec'))} 秒 → 自动 "
            f"{_fmt(h1.get('automated_avg_sec'))} 秒（缩短 {_fmt(red, 1)}%，n={h1.get('n', 0)}"
            "）",
            f"手作業{_fmt(h1.get('baseline_manual_sec'))}秒 → 自動"
            f"{_fmt(h1.get('automated_avg_sec'))}秒（{_fmt(red, 1)}%短縮、n={h1.get('n', 0)}）",
        ),
        "verdict": "insufficient" if red is None else "supported" if red > 0 else "not_supported",
    })

    util, target = h2.get("utilization_avg_pct"), h2.get("target_utilization_pct")
    meets = h2.get("meets_target")
    rows.append({
        "id": "H2",
        "claim": tr("Allocation lowers resource idle time", "자원 배분이 유휴 시간을 줄인다",
                    "资源分配降低资源空闲", "リソース配分は空き時間を減らす"),
        "evidence": tr(
            f"utilization {_fmt(util, 1)}% vs. target {_fmt(target)}% "
            f"(idle {_fmt(h2.get('idle_avg_pct'), 1)}%)",
            f"활용률 {_fmt(util, 1)}% / 목표 {_fmt(target)}% (유휴 {_fmt(h2.get('idle_avg_pct'), 1)}%)",
            f"利用率 {_fmt(util, 1)}%，目标 {_fmt(target)}%（空闲 "
            f"{_fmt(h2.get('idle_avg_pct'), 1)}%）",
            f"稼働率{_fmt(util, 1)}%、目標{_fmt(target)}%（空き"
            f"{_fmt(h2.get('idle_avg_pct'), 1)}%）",
        ),
        "verdict": "insufficient" if meets is None else "supported" if meets else "partial",
    })

    f1 = h3.get("f1")
    rows.append({
        "id": "H3",
        "claim": tr("Risks are detected early and accurately",
                    "리스크를 조기에 정확히 탐지한다",
                    "能够及早、准确地发现风险",
                    "リスクを早く正確に検出する"),
        "evidence": tr(
            f"precision {_fmt(h3.get('precision'))} · recall {_fmt(h3.get('recall'))} · "
            f"F1 {_fmt(f1)} on {len(h3.get('detail', []))} projects",
            f"정밀도 {_fmt(h3.get('precision'))} · 재현율 {_fmt(h3.get('recall'))} · "
            f"F1 {_fmt(f1)} (프로젝트 {len(h3.get('detail', []))}개)",
            f"精确率 {_fmt(h3.get('precision'))} · 召回率 {_fmt(h3.get('recall'))} · F1 "
            f"{_fmt(f1)}（{len(h3.get('detail', []))} 个项目）",
            f"適合率 {_fmt(h3.get('precision'))} · 再現率 {_fmt(h3.get('recall'))} · F1 "
            f"{_fmt(f1)}（プロジェクト{len(h3.get('detail', []))}件）",
        ),
        "verdict": "insufficient" if f1 is None else "supported" if f1 >= 0.7
        else "partial" if f1 >= 0.4 else "not_supported",
    })

    gain = h4.get("coverage_gain")
    agents = ", ".join(h4.get("citing_agents", [])) or "–"
    rows.append({
        "id": "H4",
        "claim": tr("Lessons learned (A7) back up decisions",
                    "과거 교훈(A7)이 판단 근거를 제공한다",
                    "经验教训（A7）为决策提供依据",
                    "教訓（A7）が判断を裏付ける"),
        # other agents' messages that rest on A7's answers: counting A7's own output would only
        # show that A7 ran
        "evidence": tr(f"{_fmt(gain)} messages of other agents ({agents}) cite A7's lessons "
                       f"in {h4.get('runs_with_a7', 0)} runs; 0 without A7",
                       f"다른 에이전트({agents})의 메시지 {_fmt(gain)}건이 A7의 교훈을 인용 "
                       f"(실행 {h4.get('runs_with_a7', 0)}개), A7이 없으면 0건",
                       f"在 {h4.get('runs_with_a7', 0)} 次运行中，其他智能体（{agents}）的 "
                       f"{_fmt(gain)} 条消息引用了 A7 的经验教训；没有 A7 时为 0",
                       f"{h4.get('runs_with_a7', 0)}回の実行で、ほかのエージェント（{agents}）"
                       f"のメッセージ{_fmt(gain)}件がA7の教訓を引用。A7なしでは0件"),
        "verdict": "insufficient" if gain is None else "supported" if gain > 0 else "not_supported",
    })

    strata = h5.get("strata") or {}
    low = (strata.get("low") or {}).get("avg_spi")
    high = (strata.get("high") or {}).get("avg_spi")
    rows.append({
        "id": "H5",
        "claim": tr("Portfolio complexity moderates the effect",
                    "포트폴리오 복잡성이 효과를 조절한다",
                    "项目组合的复杂度会调节效果",
                    "ポートフォリオの複雑さが効果を左右する"),
        "evidence": tr(f"SPI low-complexity {_fmt(low, 3)} vs. high-complexity {_fmt(high, 3)}",
                       f"SPI 저복잡도 {_fmt(low, 3)} / 고복잡도 {_fmt(high, 3)}",
                       f"SPI 低复杂度 {_fmt(low, 3)}，高复杂度 {_fmt(high, 3)}",
                       f"SPI 複雑さ低 {_fmt(low, 3)}、複雑さ高 {_fmt(high, 3)}"),
        "verdict": "insufficient" if low is None or high is None
        else "supported" if high < low else "not_supported",
    })
    return rows


def kpi_summary() -> list[dict]:
    out = []
    for axis, metric, label in _KPI_ROWS:
        s = metric_summary(metric)
        out.append({"axis": axis, "metric": metric, "label": tr(*label), "count": s["count"],
                    "avg": s["avg"], "sum": s["sum"]})
    return out


def _verdict_label(key: str) -> str:
    return tr(*_VERDICT[key][:4])


def _limitations() -> list[str]:
    return [
        tr("Small samples give unstable precision/recall; report n with every number.",
           "표본이 작으면 정밀도·재현율이 불안정합니다. 모든 수치에 n을 함께 보고하세요.",
           "小样本得出的精确率和召回率不稳定；请为每个数字注明 n。",
           "標本が小さいと適合率と再現率は安定しません。どの数値にもnを併記してください。"),
        tr("LLM outputs are non-deterministic; deterministic fallbacks and schema validation "
           "limit, but do not remove, run-to-run variation.",
           "LLM 출력은 비결정적입니다. 결정론적 폴백과 스키마 검증으로 줄였지만 실행 간 차이는 남습니다.",
           "LLM 的输出具有不确定性；确定性备用方案和结构校验可以减小但不能消除每次运行的差异。",
           "LLMの出力は毎回同じとは限りません。決定論的な代替処理とスキーマ検証で差は小さくな"
           "りますが、なくなりはしません。"),
        tr("Baselines are only as good as the manual-process measurements behind them.",
           "기준선(baselines)의 신뢰도는 수작업 측정값의 품질에 달려 있습니다.",
           "基准的可靠性取决于对人工流程的测量质量。",
           "ベースラインの信頼性は、手作業プロセスの測定の質で決まります。"),
    ]


_CALIBRATION = {
    "calibrated": ("Calibrated", "보정됨", "已校准", "較正済み"),
    "overconfident": ("Overconfident", "과신", "过度自信", "自信過剰"),
    "underconfident": ("Underconfident", "과소 확신", "自信不足", "自信不足"),
    "uninformative": ("Uninformative (one confidence value)", "변별력 없음 (확신도 값이 하나)",
                      "无区分度（只有一个置信度值）", "識別力なし（確信度の値が1つ）"),
    "insufficient": ("Insufficient data", "데이터 부족", "数据不足", "データ不足"),
}


def _calibration_rows(report: dict) -> list[tuple[str, str, str, str, str, str]]:
    """(source, n, verdict, ECE, Brier, distinct values) for overall and each source."""
    cal = report["results"].get("calibration")
    if not cal:
        return []
    names = {"overall": tr("All", "전체",
                           "全部",
                           "全体"), "risk_alert": tr("Risk alerts (A4)", "리스크 경보(A4)",
                                                          "风险预警（A4）", "リスク警告（A4）"),
             "approval": tr("Approval decisions", "승인 결정", "审批决定", "承認の決定")}
    blocks = [("overall", cal["overall"]), *cal["by_source"].items()]
    return [(names[k], str(c["n"]), tr(*_CALIBRATION[c["verdict"]]), _fmt(c["ece"]),
             _fmt(c["brier"]), str(c["distinct_confidences"])) for k, c in blocks]


def build_report(results: dict, *, scope: str, source: str,
                 example_values: list[str] | None = None) -> dict:
    """Structured report content, shared by the Markdown and HTML renderers.

    `example_values` names template examples still in an organization's data; the report says so
    next to the source and among the limitations instead of presenting them as the organization's.
    """
    limitations = _limitations()
    if example_values:
        found = "; ".join(example_values)
        source = tr(f"{source} (⚠ template example values still in: {found})",
                    f"{source} (⚠ 양식의 예시 값이 남아 있음: {found})",
                    f"{source}（⚠ 仍包含模板示例值：{found}）",
                    f"{source}（⚠ テンプレートの例の値が残っています：{found}）")
        limitations.insert(0, tr(
            f"Example values from the data template are still in the data ({found}): the verdicts "
            "that rest on them describe the demo portfolio or an example baseline, not this "
            "organization.",
            f"데이터 양식의 예시 값이 남아 있습니다({found}). 그 값에 기댄 판정은 이 조직이 아니라 데모 "
            "포트폴리오나 예시 기준선의 결과입니다.",
            f"数据中仍有模板的示例值（{found}）：依据这些值得出的结论反映的是演示项目组合或示例"
            "基准，而不是本组织。",
            f"データにテンプレートの例の値が残っています（{found}）。それに基づく判定は、この"
            "組織ではなくデモのポートフォリオや例のベースラインの結果です。"))
    return {
        "title": tr("MA-PMO evaluation report", "MA-PMO 평가 보고서",
                    "MA-PMO 评估报告", "MA-PMO 評価報告書"),
        "scope": scope,
        "source": source,
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
        "version": __version__,
        "lang": get_lang(),
        "summary": summarize(results),
        "kpis": kpi_summary(),
        "results": results,
        "limitations": limitations,
    }


def render_markdown(report: dict) -> str:
    L = []
    L.append(f"# {report['title']}")
    L.append("")
    L.append(tr(
        f"- **Scope**: `{report['scope']}`\n- **Data**: {report['source']}\n"
        f"- **Generated**: {report['generated_at']} · MA-PMO {report['version']}",
        f"- **대상**: `{report['scope']}`\n- **데이터**: {report['source']}\n"
        f"- **생성**: {report['generated_at']} · MA-PMO {report['version']}",
        f"- **范围**：`{report['scope']}`\n- **数据**：{report['source']}\n- **生成时间**："
        f"{report['generated_at']} · MA-PMO {report['version']}",
        f"- **対象**：`{report['scope']}`\n- **データ**：{report['source']}\n- **作成日時**："
        f"{report['generated_at']} · MA-PMO {report['version']}",
    ))
    L.append("")
    L.append(tr("## 1. Summary", "## 1. 요약", "## 1. 摘要", "## 1. 要約"))
    L.append("")
    L.append(tr("| Hypothesis | Claim | Evidence | Verdict |", "| 가설 | 내용 | 근거 | 판정 |",
                "| 假设 | 内容 | 证据 | 结论 |", "| 仮説 | 内容 | 根拠 | 判定 |"))
    L.append("|---|---|---|---|")
    for r in report["summary"]:
        L.append(f"| {r['id']} | {r['claim']} | {r['evidence']} | "
                 f"**{_verdict_label(r['verdict'])}** |")
    L.append("")
    L.append(tr("## 2. Five-axis KPIs", "## 2. 5축 KPI", "## 2. 五维 KPI", "## 2. 5軸KPI"))
    L.append("")
    L.append(tr("| Axis | Metric | n | Average |", "| 축 | 지표 | n | 평균 |",
                "| 维度 | 指标 | n | 平均 |", "| 軸 | 指標 | n | 平均 |"))
    L.append("|---|---|---|---|")
    for k in report["kpis"]:
        L.append(f"| {k['axis']} | {k['label']} | {k['count']} | {_fmt(k['avg'])} |")
    L.append("")
    L.append(tr("## 3. H3 risk detection detail", "## 3. H3 리스크 탐지 상세",
                "## 3. H3 风险检测详情", "## 3. H3 リスク検出の詳細"))
    L.append("")
    L.append(tr("| Project | Predicted | Actual |", "| 프로젝트 | 예측 | 실제 |",
                "| 项目 | 预测 | 实际 |", "| プロジェクト | 予測 | 実際 |"))
    L.append("|---|---|---|")
    for d in report["results"].get("H3", {}).get("detail", []):
        L.append(f"| {d['project_id']} | {d['predicted']} | {d['actual']} |")
    L.append("")
    L.append(tr("## 4. Confidence calibration", "## 4. 확신도 보정",
                "## 4. 置信度校准", "## 4. 確信度の較正"))
    L.append("")
    L.append(tr("| Source | n | Verdict | ECE | Brier | Distinct values |",
                "| 출처 | n | 판정 | ECE | Brier | 확신도 값 종류 |",
                "| 来源 | n | 结论 | ECE | Brier | 不同取值数 |",
                "| 出所 | n | 判定 | ECE | Brier | 値の種類 |"))
    L.append("|---|---|---|---|---|---|")
    L += ["| " + " | ".join(row) + " |" for row in _calibration_rows(report)]
    L.append("")
    L.append(tr("## 5. Limitations", "## 5. 한계", "## 5. 局限性", "## 5. 限界"))
    L.append("")
    L += [f"- {x}" for x in report["limitations"]]
    L.append("")
    return "\n".join(L)


def render_html(report: dict) -> str:
    e = html.escape
    rows = "".join(
        f"<tr><td class='h'>{e(r['id'])}</td><td>{e(r['claim'])}</td><td>{e(r['evidence'])}</td>"
        f"<td><span class='v' style='background:{_VERDICT[r['verdict']][2]}'>"
        f"{e(_verdict_label(r['verdict']))}</span></td></tr>"
        for r in report["summary"]
    )
    kpis = "".join(
        f"<tr><td>{e(k['axis'])}</td><td>{e(k['label'])}</td><td class='n'>{k['count']}</td>"
        f"<td class='n'>{e(_fmt(k['avg']))}</td></tr>" for k in report["kpis"]
    )
    h3 = "".join(
        f"<tr><td>{e(d['project_id'])}</td><td>{e(d['predicted'])}</td>"
        f"<td>{e(d['actual'])}</td></tr>"
        for d in report["results"].get("H3", {}).get("detail", [])
    )
    cal = "".join("<tr>" + "".join(f"<td>{e(c)}</td>" for c in row) + "</tr>"
                  for row in _calibration_rows(report))
    lim = "".join(f"<li>{e(x)}</li>" for x in report["limitations"])
    labels = {
        "scope": tr("Scope", "대상", "范围", "対象"), "data": tr("Data", "데이터", "数据", "データ"),
        "generated": tr("Generated", "생성", "生成时间", "作成日時"),
        "s1": tr("Summary", "요약", "摘要", "要約"), "s2": tr("Five-axis KPIs", "5축 KPI", "五维 KPI", "5軸KPI"),
        "s3": tr("H3 risk detection detail", "H3 리스크 탐지 상세",
                 "H3 风险检测详情", "H3 リスク検出の詳細"),
        "s4": tr("Confidence calibration", "확신도 보정", "置信度校准", "確信度の較正"),
        "s5": tr("Limitations", "한계", "局限性", "限界"),
        "th4": [tr("Source", "출처", "来源", "出所"), "n", tr("Verdict", "판정", "结论", "判定"), "ECE", "Brier",
                tr("Distinct values", "확신도 값 종류", "不同取值数", "値の種類")],
        "th1": [tr("Hypothesis", "가설",
                   "假设", "仮説"), tr("Claim", "내용",
                                           "内容", "内容"), tr("Evidence", "근거",
                                                              "证据", "根拠"),
                tr("Verdict", "판정", "结论", "判定")],
        "th2": [tr("Axis", "축", "维度", "軸"), tr("Metric", "지표",
                                    "指标", "指標"), "n", tr("Average", "평균",
                                                             "平均", "平均")],
        "th3": [tr("Project", "프로젝트",
                   "项目", "プロジェクト"), tr("Predicted", "예측",
                                          "预测", "予測"), tr("Actual", "실제",
                                                                 "实际", "実際")],
    }
    th = lambda cols: "".join(f"<th>{e(c)}</th>" for c in cols)  # noqa: E731
    return f"""<!doctype html>
<html lang="{e(HTML_LANG[report['lang']])}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(report['title'])}</title>
<style>
:root{{--fg:#1f2328;--muted:#59636e;--line:#d1d9e0;--bg:#fff;--card:#f6f8fa}}
@media (prefers-color-scheme:dark){{:root{{--fg:#e6edf3;--muted:#9198a1;--line:#3d444d;--bg:#0d1117;--card:#151b23}}}}
body{{margin:0;background:var(--bg);color:var(--fg);
  font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI","Apple SD Gothic Neo",sans-serif}}
main{{max-width:960px;margin:0 auto;padding:40px 20px}}
h1{{margin:0 0 8px;font-size:28px}} h2{{margin:36px 0 12px;font-size:19px}}
.meta{{color:var(--muted);font-size:13px}} .meta b{{color:var(--fg)}}
table{{width:100%;border-collapse:collapse;background:var(--card);border-radius:10px;overflow:hidden}}
th,td{{text-align:left;padding:10px 12px;border-bottom:1px solid var(--line);vertical-align:top}}
th{{font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted)}}
td.h{{font-weight:700}} td.n{{text-align:right;font-variant-numeric:tabular-nums}}
.v{{color:#fff;border-radius:999px;padding:2px 10px;font-size:12px;font-weight:600;white-space:nowrap}}
ul{{padding-left:20px}} footer{{margin-top:40px;color:var(--muted);font-size:12px}}
</style></head><body><main>
<h1>{e(report['title'])}</h1>
<div class="meta"><b>{labels['scope']}</b> {e(report['scope'])} · <b>{labels['data']}</b>
{e(report['source'])} · <b>{labels['generated']}</b> {e(report['generated_at'])}</div>
<h2>1. {labels['s1']}</h2><table><tr>{th(labels['th1'])}</tr>{rows}</table>
<h2>2. {labels['s2']}</h2><table><tr>{th(labels['th2'])}</tr>{kpis}</table>
<h2>3. {labels['s3']}</h2><table><tr>{th(labels['th3'])}</tr>{h3}</table>
<h2>4. {labels['s4']}</h2><table><tr>{th(labels['th4'])}</tr>{cal}</table>
<h2>5. {labels['s5']}</h2><ul>{lim}</ul>
<footer>MA-PMO {e(report['version'])} · github.com/ma-pmo/ma-pmo-ext</footer>
</main></body></html>
"""


def render(report: dict, fmt: str = "md") -> str:
    if fmt == "html":
        return render_html(report)
    if fmt in ("md", "markdown"):
        return render_markdown(report)
    raise ValueError(f"unknown report format: {fmt} (use md or html)")
