import pytest

from app import create_app


@pytest.fixture()
def app(tmp_path):
    db_path = tmp_path / "test.db"
    app = create_app(
        {
            "TESTING": True,
            "DATABASE_URL": f"sqlite+pysqlite:///{db_path}",
            "CREATE_TABLES": True,
        }
    )
    return app


@pytest.fixture()
def client(app):
    return app.test_client()
