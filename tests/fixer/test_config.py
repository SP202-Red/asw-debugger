# tests/fixer/test_config.py
import pytest

from agents.fixer import config


def test_get_model_id_returns_env_value(monkeypatch):
    monkeypatch.setattr(config, "load_dotenv", lambda *_a, **_k: None)
    monkeypatch.setenv("GEMINI_MODEL", "some-model")
    assert config.get_model_id() == "some-model"


def test_get_model_id_raises_when_unset(monkeypatch):
    monkeypatch.setattr(config, "load_dotenv", lambda *_a, **_k: None)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    with pytest.raises(RuntimeError, match="GEMINI_MODEL"):
        config.get_model_id()