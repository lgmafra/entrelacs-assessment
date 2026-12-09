import os

os.environ["DATABASE_URL"] = (
    "postgresql+psycopg://wellbeing:wellbeing@localhost:5432/wellbeing_test"
)
os.environ["JWT_SECRET"] = "test-only-secret-with-32-bytes-min"

import pytest
from app.config import get_settings
from fastapi.testclient import TestClient
from sqlalchemy import delete, text
from sqlalchemy.exc import OperationalError

get_settings.cache_clear()

from app.database import SessionLocal, engine
from app.main import app
from app.models import Base
from app.seed import seed


def _reset_schema() -> None:
    if engine.url.database != "wellbeing_test":
        raise RuntimeError(f"Refusing to reset database {engine.url.database}")
    Base.metadata.drop_all(engine)
    with engine.begin() as connection:
        connection.execute(text("DROP TYPE IF EXISTS check_in_status"))
        connection.execute(text("DROP TYPE IF EXISTS user_role"))
    Base.metadata.create_all(engine)


@pytest.fixture(scope="session")
def database():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except OperationalError as exc:
        pytest.fail(f"Test database is not available. Start Postgres with `make db`. {exc}")
    _reset_schema()
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture
def client(database: None):
    with SessionLocal() as session:
        for table in reversed(Base.metadata.sorted_tables):
            session.execute(delete(table))
        session.commit()
        seed(session)
    with TestClient(app) as test_client:
        yield test_client
