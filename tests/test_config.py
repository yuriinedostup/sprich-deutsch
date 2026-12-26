"""Tests for app.config: FND-2, FND-3, FND-5 (mode), PRV-1."""

from pathlib import Path

import pytest

from app.config import Settings, load_settings

# Made-up value, never a real token.
SECRET = "123456:FAKE-secret-value-for-tests"


@pytest.fixture(autouse=True)
def clean_env(tmp_path, monkeypatch):
    """Isolate every test from the developer's real .env and shell env."""
    monkeypatch.chdir(tmp_path)  # no .env here, so none is read
    monkeypatch.delenv("BOT_TOKEN", raising=False)
    monkeypatch.delenv("BOT_MODE", raising=False)


def test_loads_token_from_env(monkeypatch):
    monkeypatch.setenv("BOT_TOKEN", SECRET)
    settings = load_settings()
    assert settings.bot_token.get_secret_value() == SECRET
    assert settings.bot_mode == "polling"


def test_secret_hidden_in_repr(monkeypatch):
    monkeypatch.setenv("BOT_TOKEN", SECRET)
    settings = load_settings()
    assert SECRET not in repr(settings)
    assert SECRET not in str(settings)


def test_env_var_wins_over_dotenv(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text("BOT_TOKEN=from-dotenv\n")
    monkeypatch.setenv("BOT_TOKEN", SECRET)
    assert load_settings().bot_token.get_secret_value() == SECRET


def test_reads_dotenv_file(tmp_path):
    (tmp_path / ".env").write_text(f"BOT_TOKEN={SECRET}\n")
    assert load_settings().bot_token.get_secret_value() == SECRET


def test_missing_token_exits_naming_it(capsys):
    with pytest.raises(SystemExit) as exc:
        load_settings()
    assert exc.value.code not in (0, None)
    out = capsys.readouterr()
    assert "BOT_TOKEN" in (out.out + out.err).upper()


@pytest.mark.parametrize("value", ["", "replace-me", "123456:has a space"])
def test_malformed_token_exits_naming_it(value, monkeypatch, capsys):
    # FND-3: an unusable token counts as a missing setting.
    monkeypatch.setenv("BOT_TOKEN", value)
    with pytest.raises(SystemExit):
        load_settings()
    err = capsys.readouterr().err
    assert "BOT_TOKEN" in err
    if value:
        assert value not in err


def test_missing_token_does_not_leak_other_values(monkeypatch, capsys):
    # pydantic's error text can include all other received inputs.
    monkeypatch.setenv("BOT_MODE", "polling")
    with pytest.raises(SystemExit):
        load_settings()
    out = capsys.readouterr()
    assert "input_value" not in out.out + out.err


def test_invalid_other_field_does_not_leak_token(monkeypatch, capsys):
    # Token is present, another field is invalid: the error must not echo the token.
    monkeypatch.setenv("BOT_TOKEN", SECRET)
    monkeypatch.setenv("BOT_MODE", "bogus")
    with pytest.raises(SystemExit) as exc:
        load_settings()
    assert exc.value.code not in (0, None)
    out = capsys.readouterr()
    assert SECRET not in out.out + out.err
    assert "BOT_MODE" in (out.out + out.err).upper()


def test_webhook_mode_rejected(monkeypatch, capsys):
    # FND-5 / OPS-6: webhook arrives in v0.3, so it must fail at startup now.
    monkeypatch.setenv("BOT_TOKEN", SECRET)
    monkeypatch.setenv("BOT_MODE", "webhook")
    with pytest.raises(SystemExit):
        load_settings()
    assert SECRET not in "".join(capsys.readouterr())


def test_env_example_lists_every_setting():
    # FND-2: .env.example covers every Settings field, placeholders only.
    example = Path(__file__).parent.parent / ".env.example"
    keys = {
        line.split("=", 1)[0].strip()
        for line in example.read_text().splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    }
    assert keys == {name.upper() for name in Settings.model_fields}
    assert SECRET not in example.read_text()
