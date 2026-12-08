# Public read-only demo

**English | [한국어](README.ko.md)**

Live: **<https://huggingface.co/spaces/ma-pmo/demo>**

One container with the API and the dashboard, on fictional demo data, with no LLM and no key.
Anyone can look around; nobody can change anything.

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
the API sees its usual paths and role checks, and the browser talks to one address.

No Next.js server faces the internet, so Next.js server advisories (the image optimizer, server
components, middleware) do not reach the demo. `/_next/image` answers 404.

Try it locally from your checkout:

```bash
docker build -f deploy/demo/Dockerfile --build-context source=. -t ma-pmo/demo .
docker run --rm -p 7860:7860 ma-pmo/demo     # http://localhost:7860
```

About 350 MB of memory. Any host that runs one container works.

## Hugging Face Space

The Space `ma-pmo/demo` holds two files:

| In the Space | From |
|---|---|
| `Dockerfile` | [deploy/demo/Dockerfile](Dockerfile) |
| `README.md` | [deploy/demo/space-README.md](space-README.md) (the Space settings: Docker SDK, port 7860) |

To update the demo after a change lands on `main`, open the Space's **Settings** and choose
**Factory rebuild**. To pin a release instead, set `ARG MA_PMO_REF=v0.13.0` in the Space's
`Dockerfile`.
