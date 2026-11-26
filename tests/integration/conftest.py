from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

REPO = Path(__file__).resolve().parents[2]
URL = os.environ.get("SWISH_TEST_DATABASE_URL")

pytestmark = pytest.mark.db


def alembic_config(url: str) -> Config:
    cfg = Config(str(REPO / "alembic.ini"))
    cfg.set_main_option("script_location", str(REPO / "src/swish/db/migrations"))
    cfg.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    return cfg


def reset(engine: Engine) -> None:
    with engine.begin() as c:
        c.execute(text("DROP SCHEMA IF EXISTS sim CASCADE"))
        c.execute(text("DROP SCHEMA IF EXISTS ml CASCADE"))
        c.execute(text("DROP SCHEMA IF EXISTS features CASCADE"))
        c.execute(text("DROP SCHEMA IF EXISTS raw_meta CASCADE"))
        c.execute(text("DROP SCHEMA IF EXISTS assets CASCADE"))
        c.execute(text("DROP SCHEMA IF EXISTS finance CASCADE"))
        c.execute(text("DROP SCHEMA IF EXISTS stats CASCADE"))
        c.execute(text("DROP SCHEMA IF EXISTS ref CASCADE"))
        c.execute(text("DROP TABLE IF EXISTS public.alembic_version"))


@pytest.fixture(scope="session")
def db_url() -> str:
    if not URL:
        pytest.skip("SWISH_TEST_DATABASE_URL not set (needs PostgreSQL 16 with btree_gist)")
    return URL


@pytest.fixture(scope="session")
def engine(db_url: str) -> Iterator[Engine]:
    eng = create_engine(db_url)
    reset(eng)
    command.upgrade(alembic_config(db_url), "head")
    yield eng
    eng.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    """A session inside a transaction that is rolled back after each test."""
    conn = engine.connect()
    trans = conn.begin()
    s = sessionmaker(bind=conn, join_transaction_mode="create_savepoint")()
    try:
        yield s
    finally:
        s.close()
        trans.rollback()
        conn.close()
