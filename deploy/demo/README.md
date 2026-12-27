# Public read-only demo

**English | [한국어](README.ko.md)**

Live: **<https://huggingface.co/spaces/ma-pmo/demo>**

The dashboard on fictional demo data, with no LLM and no key. Anyone can look around; nobody
can change anything. It comes in two forms: one container with the API and the dashboard (any
container host), and a static copy recorded from it (the Hugging Face Space, below).

## What makes it read-only

`MA_PMO_READ_ONLY=true` (see [docs/AUTH.md](../../docs/AUTH.md#read-only-demo)):

- every caller is a `viewer`, whatever the auth mode or key;
- everything that changes data answers `403`: approvals, scenario and agent runs, the stop
  switch, policy, budgets, roles, RAID edits, workflow drafts, webhooks;
- the two checks that store nothing stay open (`POST /templates/validate`, `/workflows/validate`);
- the dashboard shows a **Read-only demo** badge and hides the stop button.

The data lives in SQLite inside the container and is seeded on every start
([deploy/entrypoint.sh](../entrypoint.sh) does the same for the normal image), so a restart
always brings the demo back to where it began.

## How it is built

[`Dockerfile`](Dockerfile) clones the repository at `MA_PMO_REF` (default `main`), builds the
dashboard as a **static export** (`MA_PMO_STATIC_EXPORT=1`: plain HTML and JavaScript, no Next.js
server), installs the API, and [`start.sh`](start.sh) runs [`serve.py`](serve.py) on `$PORT`
(7860). `serve.py` serves the pages and sends `/api/*` to the API with the prefix taken off, so
the API sees its usual paths and role checks, and the browser talks to one address. Before
that, `start.sh` loads the demo portfolio and runs [`seed.py`](seed.py): the agents run the
weekly status, risk, briefing and stage gate workflows on the demo's own calendar (2026-02-16),
so Today has decisions to look at and Records has runs, decisions and reports.

No Next.js server faces the internet, so Next.js server advisories (the image optimizer, server
components, middleware) do not reach the demo. `/_next/image` answers 404.

Try it locally from your checkout:

```bash
docker build -f deploy/demo/Dockerfile --build-context source=. -t ma-pmo/demo .
docker run --rm -p 7860:7860 ma-pmo/demo     # http://localhost:7860
```

About 350 MB of memory. Any host that runs one container works.

## Hugging Face Space (static)

Docker Spaces in an organization need a paid Hugging Face plan, but static Spaces are free, so
the public demo at `ma-pmo/demo` is static: no server runs at all.
[`static/build.sh`](static/build.sh) starts the container above, copies its static dashboard,
and [`static/record.mjs`](static/record.mjs) opens every page in every language (detail pages,
select options and buttons included) and keeps every answer the dashboard read from `/api` as
`snapshot.json`. In the Space, [`static/runtime-config.js`](static/runtime-config.js) answers
the dashboard's API calls from that file: a change gets the read-only 403, a read that was not
recorded a 404 saying so.

```bash
deploy/demo/static/build.sh                      # -> deploy/demo/static/out (Docker, Chrome)
hf upload ma-pmo/demo deploy/demo/static/out . --repo-type space
```

Run both again to refresh the demo after a change to the dashboard or the demo data. On a host
that runs containers, use the [Dockerfile](Dockerfile) instead: everything works there,
including reads the recording missed.
