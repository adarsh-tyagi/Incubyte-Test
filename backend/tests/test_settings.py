import pytest

from app.db import Settings


def test_env_file_and_shell_override(tmp_path, monkeypatch):
    monkeypatch.delenv("POSTGRES_PASSWORD", raising=False)
    env = tmp_path / ".env"
    env.write_text("POSTGRES_PASSWORD=sample@:/value\n", encoding="utf-8")
    settings = Settings(_env_file=env)
    assert settings.local_url().password == "sample@:/value"
    assert "sample@:/value" not in repr(settings)
    assert "sample@:/value" not in str(settings.local_url())
    monkeypatch.setenv("POSTGRES_PASSWORD", "override")
    assert Settings(_env_file=env).local_url().password == "override"


def test_missing_password(monkeypatch):
    monkeypatch.delenv("POSTGRES_PASSWORD", raising=False)
    with pytest.raises(ValueError, match="POSTGRES_PASSWORD"):
        Settings(_env_file=None).local_url()
