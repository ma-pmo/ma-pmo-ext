# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""`python -m ma_pmo.eval.run` (or `ma-pmo eval`) — run the H1–H5 harness and print a summary.

If the DB schema/fixtures are missing, run `ma-pmo init-db` first.
"""
from __future__ import annotations

import json

from ma_pmo.core.i18n import tr


def main(data_dir: str | None = None) -> int:
    """Print H1–H5 for the demo data, or for a data folder (see `ma-pmo template data`)."""
    from ma_pmo.eval import workflow

    if data_dir:
        try:
            results, ds, issues = workflow.evaluate_dataset(data_dir)
        except workflow.DatasetError as e:
            for issue in e.issues:
                print(f"  {issue}")
            print(f"✗ {e}")
            return 1
        for issue in issues:
            print(f"  {issue}")
        scope = ds.scope
    else:
        results = workflow.evaluate_demo()
        scope = workflow.DEMO_SCOPE
    print("=" * 60)
    print(tr(
        "MA-PMO hypothesis validation (H1–H5) — five-axis KPI measurement",
        "MA-PMO 가설 검증 (H1~H5) — 5축 KPI 실측",
        "MA-PMO 假设检验（H1–H5）：五维 KPI 实测", "MA-PMO 仮説の検証（H1〜H5）：5軸KPIの実測",
    ))
    print(f"{scope}")
    print("=" * 60)
    for key, r in results.items():
        print(f"\n[{key}] {r['hypothesis']}")
        for k, v in r.items():
            if k in ("hypothesis", "detail"):
                continue
            print(f"  - {k}: {json.dumps(v, ensure_ascii=False)}")
    from ma_pmo.reports.store import quality

    q = quality()
    print("\n" + tr("[Reports] narratives checked against the facts",
                    "[보고서] 서술과 사실 대조",
                    "[报告] 将叙述与事实核对",
                    "[報告書] 文章と事実の照合"))
    for k, v in q.items():
        print(f"  - {k}: {json.dumps(v, ensure_ascii=False)}")
    print(tr("\n(full JSON: GET /eval · report: ma-pmo template report)",
             "\n(전체 JSON: GET /eval · 보고서: ma-pmo template report)",
             "\n（完整 JSON：GET /eval · 报告：ma-pmo template report）",
             "\n（全JSON：GET /eval · 報告書：ma-pmo template report）"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
