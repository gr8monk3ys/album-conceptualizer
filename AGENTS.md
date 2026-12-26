# AGENTS.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## How we work

`.claude/settings.json` loads four plugins from the `lorenzos-claude-code`
marketplace (gr8monk3ys/skills), in every clone and every cloud session. Use
them every time, not only when one happens to trigger:

- **Matt Pocock's skills** (`mattpocock-skills`) for the engineering process:
  `grilling` before building something new, `tdd` for any behaviour change,
  `diagnosing-bugs` for bugs, `code-review` before calling work done and `pr`
  for the PR body. Prefer them over overlapping skills from other plugins.
- **Impeccable** for any UI, layout, styling or on-screen copy: run
  `/impeccable critique` or `/impeccable audit` on it before you're done.
- **Ponytail** is always on: the simplest code that works, no unrequested
  abstractions or dependencies. Run `ponytail-review` on the diff before
  opening a PR and cut what the task didn't need.
- **Tests:** `./scripts/verify` is the fast gate (`make verify` minus
  pip-audit, the optional music/RAG stack, the Next.js build and the Postgres
  tests: Ruff lint + format check, mypy, pytest with the 85% coverage gate,
  then the web app's `npm ci`, ESLint, typecheck, depcruise and Vitest). A
  hook runs it before a session can finish and won't let it end while it
  fails. Still run `make verify` (and `make verify-e2e` for UI) before a PR,
  as "Checks" says. Never skip, weaken or delete a test to get it green.

## Commands

All Python commands use `uv run` (the project uses [uv](https://docs.astral.sh/uv/) throughout):

```bash
# Install dev dependencies
uv pip install --system -e ".[dev]"

# Run all tests
uv run pytest tests/

# Run a single test / class / file
uv run pytest tests/test_api.py::TestAlbums::test_create_album

# Run tests with branch coverage (enforced at 85% in CI)
uv run pytest tests/ --cov=album_conceptualizer --cov-report=term-missing

# Lint and format (ruff, line-length 100)
uv run ruff check album_conceptualizer/ tests/
uv run ruff format album_conceptualizer/ tests/

# Type-check
uv run mypy album_conceptualizer/ --ignore-missing-imports

# Start API server (hot reload)
uvicorn album_conceptualizer.api.app:app --host 0.0.0.0 --port 8000 --reload
```

For the Next.js frontend (`apps/web/`):

```bash
npm run dev        # development server
npm run build      # production build
npm run lint       # eslint
npm run typecheck  # tsc --noEmit
npm test           # vitest unit tests (src/**/*.test.ts); *.db.test.ts need DATABASE_URL (Postgres)
npm run test:e2e   # Playwright end-to-end tests (needs Postgres + the engine on :8000)
npx prisma generate         # regenerate Prisma client after schema changes
npx prisma migrate dev      # apply migrations (dev)
npx prisma migrate deploy   # apply migrations (production)
```

## Checks

Run `make verify` before opening a PR: the Python lint, mypy, pytest (85% coverage gate), pip-audit and optional-stack smoke, then the web app's lint, typecheck, unit tests and build. `make verify-e2e` is the Playwright stage (needs Postgres + the engine on :8000, as in the `web-e2e` job). CI calls these same targets. Get the evidence lines with `python3 scripts/verify_summary.py <stage> <report>` for `python reports/python.xml`, `optional reports/optional.xml`, `web-unit reports/web-unit.json` and `e2e reports/e2e.json`, and paste the `VERIFY stage=...` lines into the PR body under "Evidence". CI writes the same lines to its job summaries and uploads Playwright screenshots + traces as the `ui-evidence` artifact.

## Architecture

### Monorepo layout

```
album_conceptualizer/   Python backend (FastAPI)
apps/web/               Next.js 16 / React 19 frontend
tests/                  pytest test suite
scripts/                smoke-test helpers
```

### Python backend

**Entry point**: `album_conceptualizer/api/app.py` — `create_app()` is the FastAPI factory; the module-level `app` object is used by uvicorn. All routes mount under `/api/v1` via the aggregating router in `album_conceptualizer/api/v1/__init__.py`.

**Route organisation** (`api/v1/__init__.py`):

| Router | Auth required | Endpoints |
|--------|---------------|-----------|
| `health_router` | none | `/health`, `/ready`, `/live`, `/metrics` |
| `identity_router` | none | accounts, workspaces, sessions |
| `billing_public_router` | none | public plan info |
| `api_key_router` | API key | billing protected |
| `subscription_router` | API key + active subscription | albums, songs, bible, theory, export, experience, agents |

Root-level compat endpoints (`/health`, `/ready`, `/live`) are thin wrappers that delegate to the v1 health handlers.

**Auth** (`api/deps.py`): `require_api_key` accepts both `X-API-Key` header and `Authorization: Bearer <token>`. A workspace session token (from identity) is also valid. `require_active_subscription` gates routes behind a Stripe subscription when `ALBUM_CONCEPTUALIZER_SUBSCRIPTION_REQUIRED=true`. API key comparison uses `secrets.compare_digest` (constant-time).

**Storage layer** (`storage.py`): Three concrete backends share abstract base classes (`AlbumStore`, `BibleStore`, `SubscriptionStore`):

- `InMemory*` — no persistence, used in all tests
- `SQLite*` — default in production (`ALBUM_CONCEPTUALIZER_STORAGE_BACKEND=sqlite`), stored at `data/album_conceptualizer.db`. Uses WAL mode with connection pooling (one persistent connection per store, protected by `threading.Lock`)
- `File*` — JSON files on disk

The active stores are attached to `app.state` (`album_store`, `bible_store`, `subscription_store`, `experience_store`, `identity_store`) during `_initialize_state()` at startup. Route handlers receive them via `request.app.state.*`.

**Settings** (`config.py`): Pydantic-Settings `Settings` class, env prefix `ALBUM_CONCEPTUALIZER_`. Singleton via `get_settings()`, resettable with `reset_settings()` (used in tests to re-read env after monkeypatching). Key production settings: `ALBUM_CONCEPTUALIZER_API_KEY`, `ALBUM_CONCEPTUALIZER_CORS_ORIGINS`, `ALBUM_CONCEPTUALIZER_STORAGE_BACKEND`. `settings.production_issues()` returns a list of misconfiguration warnings.

**Experience layer** (`api/v1/experience.py`, ~3 800 lines): All experience endpoints are pure data computation — zero Anthropic/LLM API calls. They operate on albums, songs, and in-memory collab room / remix battle state stored via `ExperienceStateStore`.

**Album snapshots** (`models/snapshot.py`): the engine is stateless toward the web app (ADR 0001). Zip export and the song-development / coherence-review agents receive the album JSON inline (`album`), read it leniently with `album_from_snapshot()` and derive the Album Bible with `bible_from_album()`. `album_id` lookups against the engine's own stores remain only for direct API users.

**Agent workflows** (`api/v1/agents.py`): Three crew endpoints — ideation, song-development, coherence-review — fire CrewAI crews in background threads via `concurrent.futures.ThreadPoolExecutor` with a 180s timeout. Admission is atomic in `JobStore.submit`: at most 5 active jobs overall and 2 per owner (`X-Owner-Id`; `ALBUM_CONCEPTUALIZER_MAX_ACTIVE_JOBS_PER_OWNER`), a timed-out job keeps its slot until its crew thread ends, and over-limit requests get a 429. Requires `ANTHROPIC_API_KEY` and the `[ai]` extra at runtime. The Next.js app proxies these via `/api/agents/[action]` and `/api/agents/jobs/[jobId]` routes, with credit deduction (5 credits per job).

**Optional extras**: AI agents (`agents/`, requires `[ai]`), RAG with ChromaDB (`rag/`, requires `[rag]`), MIDI/MusicXML export (`export/`, requires `[music]`). These modules are excluded from coverage measurement in CI because they need runtime extras not installed with `[dev]`.

### Test suite

`tests/conftest.py` provides:
- `_default_memory_storage` (autouse) — forces `STORAGE_BACKEND=memory` for every test, preventing writes to the shared SQLite file
- `client` / `auth_client` — unauthenticated and API-key clients
- `sqlite_client` — real SQLite DB in a `tmp_path`, for persistence tests

Coverage is measured with branch coverage (`branch = true`) and must stay ≥ 85%.

### Next.js frontend (`apps/web/`)

Next.js 16, React 19, Tailwind CSS 4. Auth via `next-auth` with Prisma adapter (PostgreSQL/Neon). Payments via Stripe. Tone.js for in-browser MIDI preview. `@tonejs/midi` for MIDI parsing. Rate limiting via `@upstash/ratelimit` + `@upstash/redis`.

Prisma schema lives in `apps/web/prisma/schema.prisma`. Always run `npx prisma generate` after schema changes.

Server modules to use instead of re-implementing (`apps/web/src/server/`):
- `api.ts` — route guards. Wrap every route handler in `apiHandler()`; use `requireUser` / `requireWorkspace` / `requireAlbum` / `parseJsonBody` / `parseWith` / `enforceRateLimit`, and `throw new ApiError(status, message)` for failures. Errors reach the client as `{ error, details? }`.
- `engine.ts` — the only Python engine client (agents, zip export, progression render, health). Engine failures surface as `ApiError`.
- `credits.ts` + `plan.ts` — `effectivePlan()` (paid plans count only while the subscription is active/trialing/past_due), `chargeCredits(tx, …)` inside a transaction, `withCredits(…, work)` for engine work (refunds on failure). Monthly grants come from the ledger (ADR 0003).
- `album-sync.ts` — `writeAlbumSnapshot(tx, albumId, album)` for every album rewrite; `album-fork.ts` `forkIntoWorkspace()`; `share-links.ts` `findSharedAlbum()`; `notify.ts` for notification fan-out; `stripe.ts` for plan↔price mapping.

## Key env vars

| Variable | Default | Notes |
|----------|---------|-------|
| `ALBUM_CONCEPTUALIZER_STORAGE_BACKEND` | `sqlite` | `memory` / `sqlite` / `file` |
| `ALBUM_CONCEPTUALIZER_API_KEY` | — | Single static API key |
| `ALBUM_CONCEPTUALIZER_API_KEYS` | — | Comma-separated or JSON array |
| `ALBUM_CONCEPTUALIZER_CORS_ORIGINS` | `http://localhost:3000` | Comma-separated or JSON array |
| `ALBUM_CONCEPTUALIZER_SUBSCRIPTION_REQUIRED` | `false` | Requires Stripe Price IDs in `api/v1/billing.py` |
| `ANTHROPIC_API_KEY` | — | Required for AI agent workflows |
| `STRIPE_SECRET_KEY` / `STRIPE_WEBHOOK_SECRET` | — | Required when subscription gating is on |

## Engine on the web project

The web project (Root Directory `apps/web`) also serves the engine under `/engine` on its own
origin: `apps/web/api/engine.py` is a Python function, `apps/web/scripts/vendor-engine.mjs`
copies the repo-root `album_conceptualizer/` into apps/web on Vercel builds (a function
can't ship files outside its Root Directory), `apps/web/api/requirements.txt` lists
pyproject's base `dependencies` (tests/test_web_engine_requirements.py keeps them equal),
and `next.config.ts` rewrites `/engine/*` to it. It replaces the
separate `album-conceptualizer-engine` project once ENGINE_API_URL points at
`https://<host>/engine/api/v1` and the engine's env vars are on the web project.

## Agent skills

### Issue tracker

GitHub Issues on `gr8monk3ys/album-conceptualizer`, via the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

The five canonical roles, label string equal to role name. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` + `docs/adr/` at the repo root. See `docs/agents/domain.md`.

## Repository Guidelines

## Project Structure & Module Organization
- `album_conceptualizer/` holds the Python package (CLI, UI, agents, RAG, models, export).
- `tests/` contains pytest suites and fixtures.
- `docs/` and `mkdocs.yml` drive the documentation site.
- `data/` stores datasets (e.g., chord progressions); `output/` is for generated exports.
- Top-level tooling: `pyproject.toml` (config), `Makefile` (common tasks), `Dockerfile` and `docker-compose.yml` (containers).

## Build, Test, and Development Commands
- `make help` lists all supported tasks.
- `make install-dev` installs dev dependencies with `uv`.
- `make lint` runs `ruff check` on `album_conceptualizer/` and `tests/`.
- `make format` applies `ruff format`.
- `make test` runs pytest in `tests/`.
- `make test-cov` adds coverage (`--cov=album_conceptualizer`).
- `make api-dev` starts the FastAPI server with reload.
- Docker flows: `docker compose up -d api` or `make docker-up`.

## Coding Style & Naming Conventions
- Python 3.11 target, 4-space indentation, line length 100.
- Formatting and linting via Ruff (`ruff format`, `ruff check`).
- Quote style is double quotes; import order is enforced by Ruff’s isort rules.
- First-party imports are under `album_conceptualizer`.

## Testing Guidelines
- Pytest with `tests/` as root and `test_*.py` file naming.
- Test functions must be named `test_*`.
- Markers: `slow` and `integration` (use `-m "not slow"` to skip slow tests).
- Coverage is configured for `album_conceptualizer/` (tests are omitted from coverage).

## Commit & Pull Request Guidelines
- Commit history follows Conventional Commits (e.g., `fix:`, `style:`, `ci(deps):`).
- Prefer small, focused commits; use scopes when useful (e.g., `docker(deps): ...`).
- PRs should describe the change, reference related issues, and include screenshots for UI changes.
- If you add features, include tests or explain why not.

## Configuration & Secrets
- API keys are read from `.env` (e.g., `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`).
- Do not commit secrets; document new config entries in `README.md`.

## Ops & Backup Drill
- Create backups with `BACKUP_ROOT=./backups ./scripts/backup-data.sh`.
- Verify archives before restore: `DRY_RUN=true ./scripts/restore-backup.sh ./backups/<file>.tar.gz`.
- Restore into a staging folder first: `RESTORE_ROOT=./restore-test ./scripts/restore-backup.sh ./backups/<file>.tar.gz`.
- Cron example (daily 2am): `0 2 * * * /path/to/repo/scripts/backup-data.sh >> /var/log/album-backup.log 2>&1`
