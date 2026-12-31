# Album Conceptualizer

A workspace for planning concept albums. One idea becomes a tracklist, a narrative arc, themes, lyrics and chords, and
then a clean handoff to your DAW.

**[Open it](https://album-conceptualizer.lscaturchio.xyz)** ·
[43-second demo](apps/web/public/videos/album-conceptualizer-demo.mp4) ·
[Quickstart](docs/getting-started/quickstart.md) · [Docs](docs/index.md)

[![The landing page: the headline "Build a concept album that actually holds together" beside an example eight-track album, with a grid showing which of five themes each track carries](docs/images/landing.webp)](https://album-conceptualizer.lscaturchio.xyz)

The album is the unit, not the song. The grid in the picture is the whole idea: every track, its job in the story, and
the themes it carries. A theme that turns up twice in eight tracks is easy to miss in a folder of demos. It is hard to
miss there.

It does not generate audio. It plans the record, so the audio you make later has something to hold on to.

## What it does

- **Plan:** a short wizard takes the concept, the arc, the themes and the sequence. An AI brainstorm is optional.
- **Write:** the Studio holds sections, lyrics and chord progressions for each track, with the whole sequence in view.
- **Keep it straight:** a Story bible for what the album is about, a Sound bible for how it should sound.
- **Check it:** the Coherence report scores narrative, lyrics, harmony, flow and motifs. It is computed from what you
  wrote, with no model call. Tracks without lyrics cap the score, and an album with unwritten songs is labelled
  "Unfinished" whatever the number says.
- **Hand it off:** MIDI, MusicXML, ChordPro, JSON or plain text, or a written brief for a DAW, Suno or Udio.
- **Share it:** a private link, or publish to Discover, where other people can remix the plan into their own album.

There are also comments, tasks, versions, rough demos and daily challenges.

## Limits

- A workspace has one member. There is no way to invite someone yet.
- The MIDI and MP3 previews play the chord progressions and nothing else.
- Creating, remixing, exporting and AI runs cost credits. The free plan has 50 a month and five albums.
- The AI workflows run on Claude and need an `ANTHROPIC_API_KEY` on the engine. Without one, they say so and the rest
  works.

## Run it

You need Python 3.11, [uv](https://docs.astral.sh/uv/), Node.js and Docker.

```bash
git clone https://github.com/gr8monk3ys/album-conceptualizer
cd album-conceptualizer
docker compose -f apps/web/docker-compose.local.yml up -d   # Postgres on 5433, Redis on 6379

cd apps/web
npm install
cp .env.example .env.local
```

The example file has placeholders for a hosted database, so change these in `.env.local`:

```bash
DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:5433/album_conceptualizer?schema=album_conceptualizer
PRISMA_ADAPTER=pg
NEXTAUTH_SECRET=dev-secret
AUTH_SECRET=dev-secret
NEXTAUTH_URL=http://127.0.0.1:3002
NEXT_PUBLIC_APP_URL=http://127.0.0.1:3002
ENABLE_DEV_LOGIN=1
NEXT_PUBLIC_ENABLE_DEV_LOGIN=1
ENGINE_API_URL=http://127.0.0.1:8000/api/v1
```

Then make the tables and start both halves, each in its own terminal:

```bash
npm run prisma:migrate:deploy   # in apps/web
npm run dev -- -p 3002          # in apps/web
make api-dev                    # in the repo root
```

Open `http://127.0.0.1:3002/sign-in` and use Dev Login. The [quickstart](docs/getting-started/quickstart.md) has smoke
checks and the usual things that go wrong.

## How it is put together

| Path | What is there |
| --- | --- |
| `apps/web/` | The product: Next.js, Prisma, Postgres |
| `album_conceptualizer/` | The engine: FastAPI, music theory, exports, AI crews |
| `tests/` | pytest suite for the engine |
| `docs/` | Documentation, including the [repo map](docs/developer/repo-map.md) and [architecture](docs/developer/architecture.md) |
| `scripts/` | Smoke tests, backup, restore |

Albums live in the web app's Postgres. The engine keeps no copy: each request
[carries the album with it](docs/adr/0001-engine-is-stateless-toward-the-web-app.md), because syncing two copies had
already broken two features.

<details>
<summary>Deploying</summary>

- The web app is the primary product surface and Postgres is its system of record.
- The Python engine must be reachable from the web app for export. It can run as its own service, or under `/engine` on
  the web project.
- Gate the web app on `/api/health`.
- Start with the [production guide](docs/getting-started/production.md) and the
  [staging checklist](docs/getting-started/web-staging-checklist.md). [Runbooks](docs/operations/runbooks.md) cover the
  rest.
- Optional: set `ALBUM_CONCEPTUALIZER_LAYA_URL` (or `LAYA_URL`) to let a laya server pick the RAG retriever for `auto`
  queries. The keyword router remains the fallback. See
  [laya query routing](docs/getting-started/installation.md#optional-laya-query-routing).

</details>

## Development

```bash
make verify       # what CI runs: lint, types, tests with an 85% coverage floor, audit, web checks and build
make verify-e2e   # Playwright. Needs Postgres and the engine on :8000
```

[Local development](docs/developer/local-development.md), [testing](docs/developer/testing-and-quality.md),
[web routes](docs/developer/web-route-reference.md), [data model](docs/developer/data-model.md) and the
[web app's own README](apps/web/README.md) go further. The words the code uses are in [GLOSSARY.md](GLOSSARY.md).

## Licence

[GPL-3.0](LICENSE). Made by [Lorenzo Scaturchio](https://lscaturchio.xyz).
