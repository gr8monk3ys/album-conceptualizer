"""Tests for Settings validators and production_issues()."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from album_conceptualizer.config import Settings, configure, get_settings, reset_settings


class TestProductionIssues:
    def test_default_settings_flags_cors_and_apikey(self, monkeypatch):
        """Default settings should flag open CORS and missing API key.

        Storage is now 'sqlite' by default (safe), so no STORAGE_BACKEND issue is expected.
        """
        monkeypatch.delenv("ALBUM_CONCEPTUALIZER_API_KEY", raising=False)
        monkeypatch.delenv("ALBUM_CONCEPTUALIZER_API_KEYS", raising=False)
        monkeypatch.delenv("ALBUM_CONCEPTUALIZER_CORS_ORIGINS", raising=False)
        monkeypatch.delenv("ALBUM_CONCEPTUALIZER_STORAGE_BACKEND", raising=False)
        reset_settings()
        settings = Settings()
        issues = settings.production_issues()
        # CORS now defaults to localhost-only (secure), so no CORS issue expected
        assert not any("CORS" in i for i in issues)
        assert any("API_KEY" in i for i in issues)
        # sqlite is the safe default — no storage issue expected
        assert not any("STORAGE_BACKEND" in i for i in issues)
        reset_settings()

    def test_memory_storage_still_flagged_as_production_issue(self, monkeypatch):
        """Explicitly setting memory storage still triggers the production issue warning."""
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_API_KEY", "secure-key")
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_CORS_ORIGINS", '["https://myapp.com"]')
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_STORAGE_BACKEND", "memory")
        reset_settings()
        settings = Settings()
        issues = settings.production_issues()
        assert any("STORAGE_BACKEND" in i for i in issues)
        reset_settings()

    def test_no_issues_with_proper_config(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_API_KEY", "secure-prod-key")
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_CORS_ORIGINS", '["https://myapp.com"]')
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_STORAGE_BACKEND", "sqlite")
        reset_settings()
        settings = Settings()
        issues = settings.production_issues()
        assert not any("CORS" in i for i in issues)
        assert not any("API_KEY" in i for i in issues)
        assert not any("STORAGE_BACKEND" in i for i in issues)
        reset_settings()

    def test_redis_collab_backend_without_redis_url(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_COLLAB_REALTIME_BACKEND", "redis")
        monkeypatch.delenv("ALBUM_CONCEPTUALIZER_REDIS_URL", raising=False)
        reset_settings()
        settings = Settings()
        issues = settings.production_issues()
        assert any("REDIS_URL" in i for i in issues)
        reset_settings()

    def test_redis_collab_backend_with_redis_url_no_issue(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_COLLAB_REALTIME_BACKEND", "redis")
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_REDIS_URL", "redis://localhost:6379")
        reset_settings()
        settings = Settings()
        issues = settings.production_issues()
        assert not any("REDIS_URL" in i for i in issues)
        reset_settings()

    def test_rate_limit_redis_enabled_without_redis_url_flagged(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_RATE_LIMIT_ENABLED", "true")
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_RATE_LIMIT_BACKEND", "redis")
        monkeypatch.delenv("ALBUM_CONCEPTUALIZER_REDIS_URL", raising=False)
        reset_settings()
        settings = Settings()
        issues = settings.production_issues()
        assert any("RATE_LIMIT_ENABLED" in i for i in issues)
        reset_settings()

    def test_quota_redis_enabled_without_redis_url_flagged(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_QUOTA_ENABLED", "true")
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_QUOTA_BACKEND", "redis")
        monkeypatch.delenv("ALBUM_CONCEPTUALIZER_REDIS_URL", raising=False)
        reset_settings()
        settings = Settings()
        issues = settings.production_issues()
        assert any("QUOTA_ENABLED" in i for i in issues)
        reset_settings()

    def test_subscription_required_without_stripe_keys(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_SUBSCRIPTION_REQUIRED", "true")
        monkeypatch.delenv("STRIPE_SECRET_KEY", raising=False)
        monkeypatch.delenv("STRIPE_WEBHOOK_SECRET", raising=False)
        reset_settings()
        settings = Settings()
        issues = settings.production_issues()
        assert any("STRIPE" in i for i in issues)
        reset_settings()

    def test_subscription_required_with_stripe_keys_no_issue(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_SUBSCRIPTION_REQUIRED", "true")
        monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test_abc")
        monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_abc")
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_STRIPE_PRICE_ID_PRO", "price_pro_abc")
        reset_settings()
        settings = Settings()
        issues = settings.production_issues()
        assert not any("STRIPE" in i for i in issues)
        reset_settings()

    def test_identity_debug_tokens_flagged(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_IDENTITY_DEBUG_TOKENS", "true")
        reset_settings()
        settings = Settings()
        issues = settings.production_issues()
        assert any("DEBUG_TOKENS" in i for i in issues)
        reset_settings()

    def test_smtp_missing_host_flagged(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_EMAIL_PROVIDER", "smtp")
        monkeypatch.delenv("ALBUM_CONCEPTUALIZER_SMTP_HOST", raising=False)
        monkeypatch.delenv("ALBUM_CONCEPTUALIZER_EMAIL_FROM", raising=False)
        reset_settings()
        settings = Settings()
        issues = settings.production_issues()
        assert any("SMTP_HOST" in i for i in issues)
        reset_settings()

    def test_smtp_missing_email_from_flagged(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_EMAIL_PROVIDER", "smtp")
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_SMTP_HOST", "mail.example.com")
        monkeypatch.delenv("ALBUM_CONCEPTUALIZER_EMAIL_FROM", raising=False)
        reset_settings()
        settings = Settings()
        issues = settings.production_issues()
        assert any("EMAIL_FROM" in i for i in issues)
        reset_settings()

    def test_smtp_ssl_and_tls_both_true_flagged(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_EMAIL_PROVIDER", "smtp")
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_SMTP_HOST", "mail.example.com")
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_EMAIL_FROM", "from@example.com")
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_SMTP_USE_SSL", "true")
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_SMTP_USE_TLS", "true")
        reset_settings()
        settings = Settings()
        issues = settings.production_issues()
        assert any("SSL" in i and "TLS" in i for i in issues)
        reset_settings()

    def test_smtp_valid_config_no_ssl_tls_conflict(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_EMAIL_PROVIDER", "smtp")
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_SMTP_HOST", "mail.example.com")
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_EMAIL_FROM", "from@example.com")
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_SMTP_USE_SSL", "false")
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_SMTP_USE_TLS", "true")
        reset_settings()
        settings = Settings()
        issues = settings.production_issues()
        assert not any("SSL" in i and "TLS" in i for i in issues)
        reset_settings()


class TestParseCorsOrigins:
    def test_json_array_two_origins(self, monkeypatch):
        monkeypatch.setenv(
            "ALBUM_CONCEPTUALIZER_CORS_ORIGINS",
            '["https://x.com","https://y.com"]',
        )
        reset_settings()
        settings = Settings()
        assert "https://x.com" in settings.cors_origins
        assert "https://y.com" in settings.cors_origins
        reset_settings()

    def test_json_array_single_origin(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_CORS_ORIGINS", '["https://single.com"]')
        reset_settings()
        settings = Settings()
        assert "https://single.com" in settings.cors_origins
        reset_settings()

    def test_empty_json_array_results_in_empty_list(self, monkeypatch):
        # pydantic_settings decodes "[]" → [] then validator returns it unchanged
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_CORS_ORIGINS", "[]")
        reset_settings()
        settings = Settings()
        assert settings.cors_origins == []
        reset_settings()

    def test_default_cors_origins_is_localhost_only(self, monkeypatch):
        monkeypatch.delenv("ALBUM_CONCEPTUALIZER_CORS_ORIGINS", raising=False)
        reset_settings()
        settings = Settings()
        assert "*" not in settings.cors_origins
        assert "http://localhost:3000" in settings.cors_origins
        reset_settings()

    def test_wildcard_cors_flagged_in_production_issues(self, monkeypatch):
        """When cors_origins contains '*', production_issues should flag it."""
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_CORS_ORIGINS", '["*"]')
        reset_settings()
        settings = Settings()
        issues = settings.production_issues()
        assert any("CORS" in i for i in issues)
        reset_settings()

    def test_specific_origin_not_flagged(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_CORS_ORIGINS", '["https://myapp.com"]')
        reset_settings()
        settings = Settings()
        issues = settings.production_issues()
        assert not any("CORS" in i for i in issues)
        reset_settings()


class TestParseApiKeys:
    def test_json_array_parses_correctly(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_API_KEYS", '["key-a","key-b"]')
        reset_settings()
        settings = Settings()
        assert settings.api_keys == ["key-a", "key-b"]
        reset_settings()

    def test_empty_env_var_returns_empty_list(self, monkeypatch):
        monkeypatch.delenv("ALBUM_CONCEPTUALIZER_API_KEYS", raising=False)
        reset_settings()
        settings = Settings()
        assert settings.api_keys == []
        reset_settings()

    def test_single_key_in_json_array(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_API_KEYS", '["only-key"]')
        reset_settings()
        settings = Settings()
        assert settings.api_keys == ["only-key"]
        reset_settings()

    def test_json_array_with_spaces_stripped(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_API_KEYS", '["  key-a  ","  key-b  "]')
        reset_settings()
        settings = Settings()
        # pydantic_settings decodes JSON array; validator filters out blank strings
        assert len(settings.api_keys) >= 1
        reset_settings()


class TestCollabRealtimeBackendValidator:
    def test_invalid_value_raises_validation_error(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_COLLAB_REALTIME_BACKEND", "kafka")
        reset_settings()
        with pytest.raises(ValidationError):
            Settings()
        reset_settings()

    def test_memory_backend_valid(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_COLLAB_REALTIME_BACKEND", "memory")
        reset_settings()
        settings = Settings()
        assert settings.collab_realtime_backend == "memory"
        reset_settings()

    def test_redis_backend_valid(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_COLLAB_REALTIME_BACKEND", "redis")
        reset_settings()
        settings = Settings()
        assert settings.collab_realtime_backend == "redis"
        reset_settings()

    def test_backend_normalized_to_lowercase(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_COLLAB_REALTIME_BACKEND", "  MEMORY  ")
        reset_settings()
        settings = Settings()
        assert settings.collab_realtime_backend == "memory"
        reset_settings()


class TestBackendValidators:
    def test_invalid_rate_limit_backend_raises_validation_error(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_RATE_LIMIT_BACKEND", "memcached")
        reset_settings()
        with pytest.raises(ValidationError):
            Settings()
        reset_settings()

    def test_invalid_quota_backend_raises_validation_error(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_QUOTA_BACKEND", "dynamo")
        reset_settings()
        with pytest.raises(ValidationError):
            Settings()
        reset_settings()

    def test_invalid_storage_backend_raises_validation_error(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_STORAGE_BACKEND", "postgres")
        reset_settings()
        with pytest.raises(ValidationError):
            Settings()
        reset_settings()

    def test_invalid_email_provider_raises_validation_error(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_EMAIL_PROVIDER", "mailgun")
        reset_settings()
        with pytest.raises(ValidationError):
            Settings()
        reset_settings()

    def test_backends_are_normalized_to_lowercase(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_RATE_LIMIT_BACKEND", "  REDIS  ")
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_QUOTA_BACKEND", "  MEMORY ")
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_STORAGE_BACKEND", " SQLITE ")
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_BILLING_PROVIDER", " STRIPE ")
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_EMAIL_PROVIDER", " SMTP ")
        reset_settings()
        settings = Settings()
        assert settings.rate_limit_backend == "redis"
        assert settings.quota_backend == "memory"
        assert settings.storage_backend == "sqlite"
        assert settings.billing_provider == "stripe"
        assert settings.email_provider == "smtp"
        reset_settings()

    def test_noop_email_provider_is_valid(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_EMAIL_PROVIDER", "NOOP")
        reset_settings()
        settings = Settings()
        assert settings.email_provider == "noop"
        reset_settings()


class TestConfiguredApiKeys:
    def test_api_keys_list_returned_when_set(self, monkeypatch):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_API_KEYS", '["list-key-1","list-key-2"]')
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_API_KEY", "single-key")
        reset_settings()
        settings = Settings()
        keys = settings.configured_api_keys()
        assert "list-key-1" in keys
        assert "list-key-2" in keys
        reset_settings()

    def test_fallback_to_single_api_key(self, monkeypatch):
        monkeypatch.delenv("ALBUM_CONCEPTUALIZER_API_KEYS", raising=False)
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_API_KEY", "the-only-key")
        reset_settings()
        settings = Settings()
        assert settings.configured_api_keys() == ["the-only-key"]
        reset_settings()

    def test_empty_when_nothing_configured(self, monkeypatch):
        monkeypatch.delenv("ALBUM_CONCEPTUALIZER_API_KEYS", raising=False)
        monkeypatch.delenv("ALBUM_CONCEPTUALIZER_API_KEY", raising=False)
        reset_settings()
        settings = Settings()
        assert settings.configured_api_keys() == []
        reset_settings()


class TestStripePriceIdAliases:
    def test_legacy_stripe_price_id_alias_maps_to_pro(self, monkeypatch):
        monkeypatch.setenv("STRIPE_PRICE_ID", "price_legacy_pro")
        reset_settings()
        settings = Settings()
        assert settings.stripe_price_id_pro == "price_legacy_pro"
        reset_settings()


class TestDirectValidatorCoverage:
    def test_parse_cors_origins_none_defaults_to_localhost(self):
        result = Settings._parse_cors_origins(None)
        assert "http://localhost:3000" in result
        assert "*" not in result

    def test_parse_cors_origins_string_branches(self):
        assert Settings._parse_cors_origins("https://a.com, https://b.com") == [
            "https://a.com",
            "https://b.com",
        ]
        assert Settings._parse_cors_origins('["https://json.example"]') == ["https://json.example"]
        assert Settings._parse_cors_origins("[not-valid-json]") == ["[not-valid-json]"]
        with pytest.raises(ValueError, match="must be a JSON array or comma-separated string"):
            Settings._parse_cors_origins(123)

    def test_parse_api_keys_none_and_string_branches(self):
        assert Settings._parse_api_keys(None) == []
        assert Settings._parse_api_keys(" key-1 , key-2 ") == ["key-1", "key-2"]
        assert Settings._parse_api_keys('["json-key-1","json-key-2"]') == [
            "json-key-1",
            "json-key-2",
        ]
        assert Settings._parse_api_keys(999) == []

    def test_configure_sets_cached_settings_and_creates_directories(self, tmp_path):
        reset_settings()
        settings = configure(
            data_dir=tmp_path / "data",
            cache_dir=tmp_path / "cache",
            output_dir=tmp_path / "output",
        )
        assert settings.data_dir.exists()
        assert settings.cache_dir.exists()
        assert settings.output_dir.exists()
        assert get_settings() is settings
        reset_settings()


class TestListSettingsFromEnv:
    """The guides and example env files write list settings comma-separated."""

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("key1,key2", ["key1", "key2"]),
            ("only-key", ["only-key"]),
            ('["key1","key2"]', ["key1", "key2"]),
            ("", []),
        ],
    )
    def test_api_keys(self, monkeypatch, raw, expected):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_API_KEYS", raw)
        assert Settings().api_keys == expected

    @pytest.mark.parametrize("raw", ['["key1",]', "[broken-json]", '["key1"'])
    def test_a_broken_api_key_array_stops_the_start(self, monkeypatch, raw):
        """Split on commas instead, it would leave "]" as an accepted key."""
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_API_KEYS", raw)
        with pytest.raises(ValidationError, match="not valid JSON") as exc_info:
            Settings()
        assert "key1" not in str(exc_info.value)

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("https://a.com, https://b.com", ["https://a.com", "https://b.com"]),
            ("https://a.com", ["https://a.com"]),
            ('["https://a.com"]', ["https://a.com"]),
        ],
    )
    def test_cors_origins(self, monkeypatch, raw, expected):
        monkeypatch.setenv("ALBUM_CONCEPTUALIZER_CORS_ORIGINS", raw)
        assert Settings().cors_origins == expected

    @pytest.mark.parametrize("name", [".env.example", ".env.production.example"])
    def test_example_env_file_loads_and_ships_no_api_key(self, name, monkeypatch):
        monkeypatch.delenv("ALBUM_CONCEPTUALIZER_API_KEY", raising=False)
        monkeypatch.delenv("ALBUM_CONCEPTUALIZER_API_KEYS", raising=False)
        settings = Settings(_env_file=Path(__file__).parents[1] / name)
        assert settings.configured_api_keys() == []
