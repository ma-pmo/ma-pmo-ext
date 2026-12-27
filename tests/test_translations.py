# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Every message has its Korean, Chinese and Japanese text, with the same values in each.

`python tests/test_translations.py --table out.csv` writes all of them, side by side, for a
native speaker to review.
"""
from __future__ import annotations

import ast
import csv
import json
import re
import sys
from collections.abc import Iterator
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LANGS = ("en", "ko", "zh", "ja")
# their guides are in English and Korean only, and so are their messages
ENGLISH_AND_KOREAN = ("ma_pmo/learn/", "ma_pmo/harness/")
HANGUL, KANA = re.compile("[가-힣]"), re.compile("[\u3040-\u30fa]")


def _calls() -> Iterator[tuple[str, ast.Call]]:
    for path in sorted((ROOT / "ma_pmo").rglob("*.py")):
        name = path.relative_to(ROOT).as_posix()
        if name.startswith(ENGLISH_AND_KOREAN):
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id == "tr"
                    and not any(isinstance(a, ast.Starred) for a in node.args)):
                yield f"{name}:{node.lineno}", node


def _text(node: ast.expr) -> str:
    """The message as written, with {expression} where a value goes."""
    if isinstance(node, ast.Constant):
        return str(node.value)
    if isinstance(node, ast.JoinedStr):
        return "".join(str(v.value) if isinstance(v, ast.Constant)
                       else "{" + ast.unparse(v.value) + "}"  # type: ignore[attr-defined]
                       for v in node.values)
    return ast.unparse(node)


def _values(node: ast.expr) -> set[str]:
    """The names a message fills in (words inside an expression may differ by language)."""
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}


def test_every_message_is_translated_with_the_same_values():
    wrong = []
    for where, call in _calls():
        if len(call.args) != len(LANGS):
            wrong.append(f"{where}: {len(call.args)} of {len(LANGS)} languages")
            continue
        ko, zh, ja = call.args[1:]
        if not _values(ko) == _values(zh) == _values(ja):
            wrong.append(f"{where}: the values differ")
        if HANGUL.search(_text(zh) + _text(ja)) or KANA.search(_text(zh)):
            wrong.append(f"{where}: a text is in the wrong place")
    assert not wrong, "\n".join(wrong)


def test_tables_and_demo_data_are_translated():
    from ma_pmo.agents import registry, risk_model
    from ma_pmo.core.scenarios import _HYPO_LABEL, CATEGORIES
    from ma_pmo.eval import report
    from ma_pmo.reports.kinds import KINDS

    rows = [*CATEGORIES.values(), *_HYPO_LABEL.values(), *risk_model.REASONS.values(),
            *(k.title for k in KINDS.values()), *(v[:4] for v in report._VERDICT.values()),
            *report._CALIBRATION.values(), *(row[2] for row in report._KPI_ROWS)]
    for agent in registry.BUILTINS:
        rows += [agent.name, agent.default_task]
    for flow in json.loads((ROOT / "ma_pmo/fixtures/workflows.json").read_text("utf-8")):
        rows += [[flow[k].get(lang) for lang in LANGS] for k in ("title", "goal", "description")]
    for lesson in json.loads((ROOT / "ma_pmo/fixtures/lessons.json").read_text("utf-8")):
        rows += [[lesson[k], *(lesson["translations"][lang].get(k) for lang in LANGS[1:])]
                 for k in ("title", "text")]
    for row in rows:
        assert len(row) == len(LANGS) or set(row) == {"SPI"}, row
        assert all(row), row
        assert not HANGUL.search("".join(row[2:])), row


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "--table":
        sys.exit("usage: python tests/test_translations.py --table out.csv")
    with open(sys.argv[2], "w", encoding="utf-8-sig", newline="") as out:  # BOM: for Excel
        table = csv.writer(out)
        table.writerow(["where", *LANGS])
        for place, found in _calls():
            table.writerow([place, *(_text(a) for a in found.args)])
