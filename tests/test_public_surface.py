# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""The public surface MA-PMO promises to keep within a major version (docs/STABILITY.md).

`tests/data/public-surface.json` records it: REST paths and methods with their required
parameters and body fields, CLI commands and options, environment variables, the plugin SDK, the
plugin entry point groups and the MCP tools. This test fails when something recorded there is
removed, or when an endpoint or tool starts to require a field it did not. Additions pass.

After adding to the surface on purpose, record it:  python tests/test_public_surface.py --write
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path
from typing import Any

SNAPSHOT = Path(__file__).parent / "data" / "public-surface.json"
RESEARCH = {"benchmark", "learn"}  # research and course commands: not covered (docs/STABILITY.md)


def _required_body(op: dict[str, Any], schemas: dict[str, Any]) -> list[str]:
    content = (op.get("requestBody") or {}).get("content") or {}
    schema = (content.get("application/json") or {}).get("schema") or {}
    ref = schema.get("$ref", "")
    if ref:
        schema = schemas.get(ref.rsplit("/", 1)[-1], {})
    return sorted(schema.get("required") or [])


def rest() -> dict[str, dict[str, Any]]:
    from ma_pmo.api.main import app

    spec = app.openapi()
    schemas = (spec.get("components") or {}).get("schemas") or {}
    out: dict[str, dict[str, Any]] = {}
    for path, ops in spec["paths"].items():
        for method, op in ops.items():
            params = sorted(p["name"] for p in op.get("parameters") or []
                            if p.get("required") and p.get("in") in ("path", "query"))
            out[f"{method.upper()} {path}"] = {"required": params,
                                               "body_required": _required_body(op, schemas)}
    return out


def cli() -> dict[str, list[str]]:
    from ma_pmo.cli import build_parser

    out: dict[str, list[str]] = {}

    def walk(parser: argparse.ArgumentParser, name: str) -> None:
        options: list[str] = []
        for action in parser._actions:
            if isinstance(action, argparse._SubParsersAction):
                for sub_name, sub in action.choices.items():
                    if not name and sub_name in RESEARCH:
                        continue
                    walk(sub, f"{name} {sub_name}".strip())
            elif action.option_strings:
                options += [o for o in action.option_strings if o.startswith("--")]
            elif action.dest not in ("help",):
                options.append(f"<{action.dest}>")
        out[name or "ma-pmo"] = sorted(set(options) - {"--help"})

    walk(build_parser(), "")
    return out


def environment() -> list[str]:
    from ma_pmo.core.config import Settings

    names = {f.alias for f in Settings.model_fields.values() if f.alias}
    names |= {"DB_URL", "MA_PMO_CSV_TRACKER_DIR", "MA_PMO_NOTIFY_FILE",
              "MA_PMO_NOTIFY_FILE_MIN_SEVERITY", "OTEL_EXPORTER_OTLP_ENDPOINT"}
    return sorted(names)


def sdk() -> dict[str, Any]:
    import ma_pmo.sdk as s
    from ma_pmo.agents import registry as agents
    from ma_pmo.integrations import registry as integrations

    return {"version": s.SDK_VERSION, "names": sorted(s.__all__),
            "entry_points": sorted([agents.ENTRY_POINT_GROUP, integrations.ENTRY_POINT_GROUP])}


def mcp() -> dict[str, list[str]] | None:
    try:
        from ma_pmo.mcp_server import create_server

        server = create_server()
    except ImportError:  # the mcp extra is not installed
        return None
    tools = asyncio.run(server.list_tools())
    return {t.name: sorted((getattr(t, "inputSchema", None) or getattr(t, "input_schema", None)
                           or {}).get("required") or []) for t in tools}


def current() -> dict[str, Any]:
    return {"rest": rest(), "cli": cli(), "environment": environment(), "sdk": sdk(),
            "mcp": mcp()}


def missing(old: dict[str, Any], new: dict[str, Any]) -> list[str]:
    """What the recorded surface has and the current one lost or made stricter."""
    problems: list[str] = []
    for key, was in old["rest"].items():
        now = new["rest"].get(key)
        if now is None:
            problems.append(f"REST {key} removed")
            continue
        for part in ("required", "body_required"):
            extra = set(now[part]) - set(was[part])
            if extra:
                problems.append(f"REST {key} now requires {sorted(extra)}")
    for command, options in old["cli"].items():
        if command not in new["cli"]:
            problems.append(f"CLI '{command}' removed")
            continue
        gone = set(options) - set(new["cli"][command])
        if gone:
            problems.append(f"CLI '{command}' lost {sorted(gone)}")
        added = {o for o in set(new["cli"][command]) - set(options) if o.startswith("<")}
        if added:
            problems.append(f"CLI '{command}' now requires {sorted(added)}")
    for name in sorted(set(old["environment"]) - set(new["environment"])):
        problems.append(f"environment variable {name} removed")
    if old["sdk"]["version"] != new["sdk"]["version"]:
        problems.append(f"SDK_VERSION changed {old['sdk']['version']} -> {new['sdk']['version']}")
    for kind in ("names", "entry_points"):
        for name in sorted(set(old["sdk"][kind]) - set(new["sdk"][kind])):
            problems.append(f"SDK {kind[:-1]} {name} removed")
    if old.get("mcp") and new.get("mcp") is not None:
        for tool, req in old["mcp"].items():
            if tool not in new["mcp"]:
                problems.append(f"MCP tool {tool} removed")
            elif set(new["mcp"][tool]) - set(req):
                problems.append(f"MCP tool {tool} now requires "
                                f"{sorted(set(new['mcp'][tool]) - set(req))}")
    return problems


def test_nothing_public_was_removed_or_made_stricter():
    recorded = json.loads(SNAPSHOT.read_text())
    problems = missing(recorded, current())
    assert not problems, (
        "The public surface changed in a way 1.x promises not to (docs/STABILITY.md):\n  "
        + "\n  ".join(problems)
        + "\nDeprecate instead, or wait for the next major version.")


def test_the_check_catches_a_removal_and_a_new_requirement():
    recorded = json.loads(SNAPSHOT.read_text())
    now = json.loads(json.dumps(recorded))
    path = next(iter(now["rest"]))
    del now["rest"][path]
    some = next(k for k, v in now["rest"].items() if "body_required" in v)
    now["rest"][some]["body_required"] = [*now["rest"][some]["body_required"], "new_field"]
    now["environment"] = now["environment"][1:]
    found = missing(recorded, now)
    assert f"REST {path} removed" in found
    assert any("now requires ['new_field']" in p for p in found)
    assert any(p.startswith("environment variable") for p in found)


if __name__ == "__main__":
    if "--write" not in sys.argv:
        print(__doc__)
        sys.exit(1)
    data = current()
    if data["mcp"] is None:
        sys.exit("install the mcp extra first: the snapshot records the MCP tools too")
    SNAPSHOT.parent.mkdir(exist_ok=True)
    SNAPSHOT.write_text(json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    print(f"wrote {SNAPSHOT}: {len(data['rest'])} REST operations, {len(data['cli'])} commands, "
          f"{len(data['environment'])} variables, {len(data['mcp'])} MCP tools")
