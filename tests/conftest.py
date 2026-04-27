import pytest


@pytest.fixture(autouse=True)
def _disable_external_apis(monkeypatch):
    monkeypatch.setenv("LASTFM_API_KEY", "")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-used")
