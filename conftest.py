"""Every test gets its own temporary SQLite file (no shared recipes.db between tests or agents)."""

import pytest

import main


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "test_recipes.db")
    main.init_db()
    yield
