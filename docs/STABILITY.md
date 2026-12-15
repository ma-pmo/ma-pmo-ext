# What 1.x keeps stable

**English | [한국어](STABILITY.ko.md)**

From 1.0.0 MA-PMO follows [Semantic Versioning](https://semver.org/). Within 1.x, an upgrade
does not break the things listed below. Anything that would is either deprecated first and kept
working until 2.0, or waits for 2.0.

## Covered

| What | Kept | May still change |
|---|---|---|
| REST API | every path and method; the parameters and body fields it accepts; the fields it returns | new paths, new optional parameters, new response fields |
| Command line | every `ma-pmo` command and option, except `benchmark` and `learn` | new commands and options |
| Configuration | every environment variable in [.env.example](../.env.example) and its meaning | new variables, with defaults that keep today's behaviour |
| Plugin SDK | `ma_pmo.sdk` (`SDK_VERSION = "1"`) and the entry point groups `ma_pmo.agents` and `ma_pmo.integrations` | new names in `ma_pmo.sdk` |
| MCP server | every tool and the arguments it accepts | new tools and optional arguments |
| Database | `ma-pmo db upgrade` takes a database from any earlier release to the current one with its data | the schema itself (use the API, not the tables) |
| Records | decision records, PROV-JSON export, evidence packs: existing fields keep their meaning | new fields |

A field "kept" means a client written for 1.0 keeps working: no path, option, variable or field
it uses goes away, and nothing it can leave out becomes required.

## Not covered

- The dashboard's layout and wording. Use the API to automate.
- Text an LLM writes (report narratives, explanations) and the exact numbers agents produce: a
  better model or a recalibration changes them.
- Evaluation results, and the `benchmark` and `learn` commands, which are research and course
  tools.
- Model files written by `ma-pmo benchmark fit-*`: refit them after an upgrade if the release
  notes say so.
- Python modules outside `ma_pmo.sdk`.
- Behaviour that is off by default and called experimental in its documentation.

## Deprecation

Something on the covered list is retired in three steps:

1. The CHANGELOG lists it under **Deprecated**, with what to use instead.
2. Where it can, MA-PMO logs a warning when it is used. It keeps working for the rest of 1.x.
3. It is removed in 2.0 at the earliest.

## How this is checked

`tests/test_public_surface.py` compares the API (paths, methods and required inputs), commands,
variables, SDK and MCP tools with the list recorded in `tests/data/public-surface.json`, and fails when something recorded there is
removed or starts to require a field it did not. Additions are recorded on purpose with
`python tests/test_public_surface.py --write`. `tests/test_migrations.py` upgrades databases from
before the first migration to the latest one. Response fields are not checked automatically:
reviewers check them against this page.

## Support

Fixes, including security fixes, go into the latest 1.x minor release; see
[SECURITY.md](../SECURITY.md). Longer support for an earlier release, or a contract about it,
is part of a [commercial license](../COMMERCIAL_LICENSE.md).
