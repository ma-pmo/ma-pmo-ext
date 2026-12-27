# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Every source file says who holds the copyright, its license and where the additional terms are.

AGPL section 7 asks for a statement in the source files when terms are added (ADDITIONAL_TERMS.md).
Add the header to new files:  python tests/test_license_headers.py --write
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LINES = ("Copyright (C) 2026 myeongjin.ji",
         "SPDX-License-Identifier: AGPL-3.0-or-later",
         "Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md")
COMMENT = {".py": "#", ".sh": "#", ".ts": "//", ".tsx": "//", ".js": "//", ".mjs": "//"}
# folders with our source; apps, deploy and docs are not in the source package
FOLDERS = ("ma_pmo", "tests", "examples", "apps/web/app", "apps/web/tests", "deploy", "docs")
SKIP = {"node_modules", "__pycache__", ".next", "build", "dist", ".venv"}


def header(path: Path) -> str:
    return "".join(f"{COMMENT[path.suffix]} {line}\n" for line in LINES)


EXTRA = ("apps/web/next.config.mjs",)


def sources() -> list[Path]:
    extra = [ROOT / name for name in EXTRA if (ROOT / name).exists()]
    return extra + sorted(p for folder in FOLDERS for p in (ROOT / folder).rglob("*")
                  if p.is_file() and p.suffix in COMMENT
                  and not SKIP & set(p.relative_to(ROOT).parts))


def missing() -> list[Path]:
    # a shebang may come first
    return [p for p in sources()
            if header(p) not in "".join(p.read_text(encoding="utf-8").splitlines(True)[:4])]


def test_every_source_file_has_the_license_header() -> None:
    names = [str(p.relative_to(ROOT)) for p in missing()]
    assert not names, f"run `python tests/test_license_headers.py --write`: {names}"


def write() -> None:
    for path in missing():
        text = path.read_text(encoding="utf-8")
        first, rest = "", text
        if text.startswith("#!"):
            first, _, rest = text.partition("\n")
            first += "\n"
        path.write_text(first + header(path) + rest, encoding="utf-8")
        print(path.relative_to(ROOT))


if __name__ == "__main__" and "--write" in sys.argv:
    write()
