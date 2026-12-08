---
name: verify
description: Boots the Album Conceptualizer engine (FastAPI, in-memory storage) on a local port and checks its health endpoint and an API route answer.
---

# Verify album-conceptualizer

The engine boots with no keys and no database. The web app (`apps/web/`) needs Postgres and the engine on :8000; see the last section.

## Boot and check the engine

`uv run` installs the dependencies on first use. Memory storage keeps the run out of `data/`. Start, probe and stop in one command:

```bash
ALBUM_CONCEPTUALIZER_STORAGE_BACKEND=memory uv run --python 3.11 --with '.[dev]' \
  uvicorn album_conceptualizer.api.app:app --port 3222 >/dev/null 2>&1 &
pid=$!
for i in $(seq 90); do curl -fsS -o /dev/null localhost:3222/health && break; sleep 1; done
curl -sS localhost:3222/health; echo
curl -sS -o /dev/null -w '%{http_code}\n' localhost:3222/api/v1/albums
kill $pid
```

Expected:

```
{"status":"healthy","timestamp":"...","version":"1.0.0","components":{"api":"healthy","database":"not_configured"}}
200
```

## Web app

`cd apps/web && npm ci && npm run dev` serves on :3000 but every signed-in page needs `DATABASE_URL` (Postgres) and the engine on :8000. `make verify-e2e` drives it in Playwright with both up; `apps/web/docker-compose.local.yml` and `scripts/web-e2e-backstop.sh` bring up the local stack. Without those, `make verify-web` (lint, typecheck, depcruise, Vitest, build) is the check that runs anywhere.
