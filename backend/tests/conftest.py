import asyncio
import os
from pathlib import Path
import sys

import httpx
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Ensure backend root is on sys.path
BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["KAFKA_ENABLED"] = "false"
os.environ["REDIS_ENABLED"] = "false"
os.environ["ENABLE_HEAVY_ML_MODELS"] = "false"
os.environ["LLM_PROVIDER"] = "rule_based"

from app.core.rate_limit import rate_limiter
from app.database.base import Base
from app.database.session import get_db
from app.main import create_app
import app.workers.ml_worker as ml_worker


class HttpxSyncTestClient:
    """Synchronous wrapper around httpx.AsyncClient + ASGITransport."""

    def __init__(self, app) -> None:
        self._app = app
        self._loop = asyncio.new_event_loop()
        self._transport = httpx.ASGITransport(app=app)
        self._client = httpx.AsyncClient(transport=self._transport, base_url="http://testserver")

    def request(self, method: str, url: str, **kwargs):
        return self._loop.run_until_complete(self._client.request(method, url, **kwargs))

    def get(self, url: str, **kwargs):
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs):
        return self.request("POST", url, **kwargs)

    def delete(self, url: str, **kwargs):
        return self.request("DELETE", url, **kwargs)

    def close(self) -> None:
        self._loop.run_until_complete(self._client.aclose())
        self._loop.close()


@pytest.fixture()
def test_db_engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db_session(test_db_engine, tmp_path, monkeypatch):
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_db_engine)
    monkeypatch.setattr(ml_worker, "SessionLocal", TestingSessionLocal)
    monkeypatch.setenv("LOCAL_STORAGE_PATH", str(tmp_path / "storage"))
    from app.core.config import get_settings

    get_settings.cache_clear()
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(test_db_engine, tmp_path, monkeypatch):
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_db_engine)
    monkeypatch.setattr(ml_worker, "SessionLocal", TestingSessionLocal)
    monkeypatch.setenv("LOCAL_STORAGE_PATH", str(tmp_path / "storage"))

    from app.core.config import get_settings

    get_settings.cache_clear()
    rate_limiter.reset()

    app = create_app()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    sync_client = HttpxSyncTestClient(app)
    try:
        yield sync_client
    finally:
        sync_client.close()
        app.dependency_overrides.clear()
