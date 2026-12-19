from pathlib import Path

from app.core.config import Settings


def test_settings_accept_the_example_env() -> None:
    example = Path(__file__).resolve().parents[2] / ".env.example"
    settings = Settings(_env_file=example)
    assert "http://localhost:5173" in settings.cors_origins
    assert settings.max_upload_mb == 25
