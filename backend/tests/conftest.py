import pytest

from backend.app.monitoring import database


@pytest.fixture(autouse=True)
def isolated_monitoring_database(tmp_path, monkeypatch):
    test_db = tmp_path / "test_intelliroute.db"

    monkeypatch.setattr(database, "DB_PATH", test_db)

    database.initialize_database()

    yield test_db
