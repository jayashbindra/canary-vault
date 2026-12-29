"""Shared pytest fixtures spinning up an isolated temp SQLite database per session."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient

from app.cache import store
from app.config import get_settings
from app.database import get_session_factory, init_db, reset_engine_for_tests
from app.main import create_app
from app.seed import seed_database


@pytest.fixture()
def tmp_db_url(tmp_path: Path) -> str:
    db_file = tmp_path / "test_canaryvault.db"
    return f"sqlite+aiosqlite:///{db_file.as_posix()}"


@pytest_asyncio.fixture()
async def app_client(tmp_db_url: str, tmp_path: Path):
    settings = get_settings()
    orig_db = settings.database_url
    orig_upload = settings.upload_dir
    settings.upload_dir = tmp_path / "uploads"
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    os.environ["DATABASE_URL"] = tmp_db_url
    await reset_engine_for_tests(tmp_db_url)
    await store.clear_memory()
    await init_db()
    factory = get_session_factory()
    async with factory() as session:
        await seed_database(session)

    app = create_app()
    with TestClient(app) as client:
        yield client

    await reset_engine_for_tests(orig_db)
    settings.upload_dir = orig_upload
    os.environ.pop("DATABASE_URL", None)


def login_as(client: TestClient, role: str) -> tuple[dict[str, str], dict]:
    resp = client.post("/api/v1/auth/demo-login", json={"role": role})
    assert resp.status_code == 200, resp.text
    data = resp.json()
    return {"Authorization": f"Bearer {data['access_token']}"}, data["user"]
