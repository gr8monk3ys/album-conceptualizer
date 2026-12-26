# Installation

This guide covers all installation methods for Album Conceptualizer.

## Prerequisites

- **Python 3.11** or higher
- **uv** (recommended) or pip

## Quick Install

### Using uv (Recommended)

[uv](https://docs.astral.sh/uv/) is a fast Python package manager.

```bash
# Clone the repository
git clone https://github.com/gr8monk3ys/album-conceptualizer.git
cd album-conceptualizer

# Install with uv
uv pip install --system -e .
```

### Using pip

```bash
# Clone the repository
git clone https://github.com/gr8monk3ys/album-conceptualizer.git
cd album-conceptualizer

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install
pip install -e .
```

### Using Docker

```bash
# Build and run
docker compose up -d api

# Access at http://localhost:8000
```

## Optional Dependencies

Album Conceptualizer uses optional dependencies to keep the base install light.
Install what you need:

### AI Features

For CrewAI multi-agent workflows:

```bash
uv pip install --system -e ".[ai]"
```

### RAG Features

For vector search and embeddings:

```bash
uv pip install --system -e ".[rag]"
```

### Music Processing

For MIDI and MusicXML export:

```bash
uv pip install --system -e ".[music]"
```

### Full Installation

Install everything:

```bash
uv pip install --system -e ".[full]"
```

### Development

For contributing:

```bash
uv pip install --system -e ".[dev]"
```

## Configuration

### API Keys

The AI agent workflows run on Claude and need an Anthropic key:

```bash
# Create .env file
cat > .env << EOF
ANTHROPIC_API_KEY=your-key-here
EOF
```

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `ANTHROPIC_API_KEY` | Anthropic API key for the AI agent workflows | None |
| `LLM` | JSON to run the agents on another Claude model, like `{"model": "claude-opus-5-6"}` | `claude-sonnet-5-6` |
| `OPENAI_API_KEY` | OpenAI API key, only for the optional OpenAI embeddings | None |
| `LOG_LEVEL` | Logging level | INFO |
| `CHROMA_PERSIST_DIRECTORY` | ChromaDB storage path for the API's vector store | None (off) |
| `ALBUM_CONCEPTUALIZER_API_KEY` | API key auth (single key) | None |
| `ALBUM_CONCEPTUALIZER_API_KEYS` | API key auth (several keys: `key1,key2`) | None |
| `ALBUM_CONCEPTUALIZER_STRICT_PRODUCTION` | Fail startup on insecure production config | false |
| `ALBUM_CONCEPTUALIZER_STORAGE_BACKEND` | API persistence backend (`memory`, `file`, `sqlite`) | sqlite |
| `ALBUM_CONCEPTUALIZER_STORAGE_DB` | SQLite DB path (when storage backend is `sqlite`) | ./data/album_conceptualizer.db |
| `ALBUM_CONCEPTUALIZER_SUBSCRIPTION_REQUIRED` | Require active subscriptions | false |
| `STRIPE_SECRET_KEY` | Stripe secret key (for checkout) | None |
| `STRIPE_WEBHOOK_SECRET` | Stripe webhook secret | None |
| `ALBUM_CONCEPTUALIZER_EMAIL_PROVIDER` | Onboarding email provider (`outbox`, `noop`, `smtp`) | outbox |
| `ALBUM_CONCEPTUALIZER_EMAIL_FROM` | Sender identity for SMTP mode | None |
| `ALBUM_CONCEPTUALIZER_SMTP_HOST` | SMTP host for `smtp` provider | None |
| `ALBUM_CONCEPTUALIZER_TELEMETRY` | Enable telemetry | false |
| `ALBUM_CONCEPTUALIZER_LAYA_URL` (or `LAYA_URL`) | laya server for RAG query routing (see below) | None (off) |
| `ALBUM_CONCEPTUALIZER_LAYA_API_KEY` (or `LAYA_API_KEY`) | Bearer token for the laya server | None |
| `ALBUM_CONCEPTUALIZER_LAYA_MIN_CONFIDENCE` | Minimum laya confidence to accept its route | 0.6 |

#### Optional: laya query routing

`UnifiedRetriever.retrieve(..., retriever_type="auto")` normally picks the lyrics,
music-theory or narrative retriever by counting keywords. When a laya URL is set, it
first asks the laya server (`POST /v1/systemone`) one `choice` question over those three
retrievers. The keyword logic is still used when laya is not configured, errors or times
out (4 s), returns an unexpected answer, or is less confident than
`ALBUM_CONCEPTUALIZER_LAYA_MIN_CONFIDENCE`. laya is called over plain HTTP, so it adds no
new dependencies.

## Verify Installation

```bash
# Check CLI
album-conceptualizer --help

# Run tests
pytest tests/ -v

# Start API
uvicorn album_conceptualizer.api.app:app --reload
```

## Troubleshooting

### Import Errors

If you see import errors, ensure all dependencies are installed:

```bash
uv pip install --system -e ".[full,dev]"
```

### MIDI Export Not Working

MIDI export requires compiled dependencies:

```bash
uv pip install --system -e ".[music]"
```

### ChromaDB Issues

If ChromaDB fails to initialize:

```bash
# Clear the database
rm -rf ./data/chroma

# Reinstall
uv pip install --system chromadb --force-reinstall
```

## Next Steps

- [Production Guide](production.md) - Deployment and operational hardening
- [REST API](../api/rest-api.md) - API usage and endpoint reference
