import os

os.environ.setdefault("DISABLE_SQLALCHEMY_CEXT", "1")
os.environ["DATABASE_URL"] = "sqlite:///./test_beacon.db"
os.environ["SERVICENOW_MODE"] = "simulation"
os.environ["DEMO_MODE"] = "true"

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
from app.database.seed import seed_demo_database
from app.database.session import engine as app_engine, get_db
from app.main import app


TEST_ENGINE = create_engine("sqlite:///./test_beacon.db", connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=TEST_ENGINE)


@pytest.fixture(scope="session")
def db_session():
    Base.metadata.drop_all(bind=TEST_ENGINE)
    Base.metadata.create_all(bind=TEST_ENGINE)
    db = TestingSessionLocal()
    seed_demo_database(db, force=True)
    yield db
    db.close()
    TEST_ENGINE.dispose()
    app_engine.dispose()
    if os.path.exists("./test_beacon.db"):
        try:
            os.remove("./test_beacon.db")
        except PermissionError:
            pass


@pytest.fixture(scope="session")
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def login_token(client: TestClient, identifier: str, password: str) -> str:
    resp = client.post("/api/v1/auth/login", json={"identifier": identifier, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]
