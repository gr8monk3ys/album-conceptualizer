"""The engine answers when an OpenTelemetry logger provider is configured.

On Vercel the Python runtime installs a logger provider, which turns on FastAPI's
native request telemetry. FastAPI (0.165.1) calls ``_logs.get_logger(name,
version, provider, schema_url=...)`` positionally, and opentelemetry-api 1.46.0
made everything after ``name`` keyword-only, so every request raised a TypeError
and the engine answered 500 (the web app's /api/health then reported the engine
down). pyproject pins opentelemetry-api below 1.46 until FastAPI catches up.
Locally no provider is configured, so only this test exercises that path.
"""

from fastapi.testclient import TestClient
from opentelemetry import _logs

from album_conceptualizer.api.app import create_app


class _ConfiguredLoggerProvider(_logs.LoggerProvider):
    """A provider FastAPI treats as configured (not one of the API's deferred defaults)."""

    def get_logger(self, name, *args, **kwargs):  # type: ignore[no-untyped-def]
        return _logs.NoOpLogger(name)


def test_health_answers_with_a_logger_provider_configured(monkeypatch) -> None:
    monkeypatch.setattr(_logs, "get_logger_provider", _ConfiguredLoggerProvider)
    client = TestClient(create_app())
    response = client.get("/api/v1/health")
    assert response.status_code == 200
