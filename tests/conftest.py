"""Keep the project test suite offline even when a local Groq key is configured."""
import pytest


@pytest.fixture(autouse=True)
def offline_chat_tests(monkeypatch):
    from src.ai import ui

    def offline_setting(name, default=""):
        return default

    monkeypatch.setattr(ui, "setting", offline_setting)
