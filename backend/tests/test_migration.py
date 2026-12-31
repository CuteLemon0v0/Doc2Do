import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import uuid4

from alembic import command
from alembic.config import Config
from pytest import MonkeyPatch

from app.core.config import get_settings

BACKEND = Path(__file__).resolve().parents[1]


def test_initial_migration_upgrade_check_and_downgrade(monkeypatch: MonkeyPatch) -> None:
    database = f"file:doc2do-{uuid4().hex}?mode=memory&cache=shared"
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{database}&uri=true")
    config = Config(BACKEND / "alembic.ini")
    config.set_main_option("script_location", (BACKEND / "migrations").as_posix())
    get_settings.cache_clear()
    try:
        # Keep the in-memory database alive across Alembic's separate connections.
        with closing(sqlite3.connect(database, uri=True)) as connection:
            command.upgrade(config, "head")
            command.check(config)
            tables = connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
            assert {"workspaces", "documents", "workflows", "tasks", "generation_previews"} <= {
                row[0] for row in tables
            }
            command.downgrade(config, "base")
            tables = connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
            assert tables == [("alembic_version",)]
    finally:
        get_settings.cache_clear()
