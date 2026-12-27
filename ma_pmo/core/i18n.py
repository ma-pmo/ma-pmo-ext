# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Output language for user-facing text: English (default), Korean, Simplified Chinese, Japanese.

The active language is stored in a context variable so each API request can pick
its own language (`?lang=ko` or `Accept-Language: ko`) without global state.
The process-wide default comes from `MA_PMO_LANG` (see `core/config.py`).

The translations of a message stand side by side in the `tr()` call, so an f-string fills the same
values in each. `tests/test_translations.py` fails when one is missing or leaves out a value;
`python tests/test_translations.py --table out.csv` lists them all for a native speaker to review.
The labs (`learn`) and experiments (`harness`) are in English and Korean only, as their guides.
"""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

SUPPORTED = ("en", "ko", "zh", "ja")
# for prompts and the lang attribute of HTML (zh is Simplified Chinese)
NAMES = {"en": "English", "ko": "Korean", "zh": "Simplified Chinese", "ja": "Japanese"}
HTML_LANG = {"en": "en", "ko": "ko", "zh": "zh-Hans", "ja": "ja"}

_lang: ContextVar[str | None] = ContextVar("ma_pmo_lang", default=None)


def normalize(lang: str | None) -> str | None:
    """Map 'ko-KR', 'KO', 'en_US' … to a supported code, or None if unsupported."""
    if not lang:
        return None
    code = lang.strip().lower().replace("_", "-").split("-")[0]
    return code if code in SUPPORTED else None


def default_lang() -> str:
    from ma_pmo.core.config import get_settings

    return normalize(get_settings().default_lang) or "en"


def get_lang() -> str:
    return _lang.get() or default_lang()


def set_lang(lang: str | None) -> None:
    _lang.set(normalize(lang))


@contextmanager
def use_lang(lang: str | None) -> Iterator[None]:
    token = _lang.set(normalize(lang))
    try:
        yield
    finally:
        _lang.reset(token)


def tr(en: str, ko: str, zh: str | None = None, ja: str | None = None) -> str:
    """Return the string for the active language, English where there is no translation (plugins
    may give English and Korean only)."""
    return {"en": en, "ko": ko, "zh": zh, "ja": ja}[get_lang()] or en


def from_accept_language(header: str | None) -> str | None:
    """Pick the first supported language from an Accept-Language header."""
    for part in (header or "").split(","):
        code = normalize(part.split(";")[0])
        if code:
            return code
    return None
