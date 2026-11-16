"""Test-database isolation without CREATEDB (supplied in Exercise 3.3.1, explained in 3.4.2).

One connection per test. The test runs inside an outer transaction that is
ALWAYS rolled back, and every service transaction becomes a SAVEPOINT inside it:

    BEGIN                      <- outer, opened here
      SAVEPOINT ... RELEASE    <- each service call (rolled back on error)
    ROLLBACK                   <- here, after the test: the seeded data is untouched

Needs the seeded database (python -m src.data.seed_database --reset) and DB_* in .env.
"""
from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient

from src.api.main import create_app
from src.data.database_manager import DatabaseManager
from src.services.complaint_service import ComplaintService


class SavepointDB:
    """Looks like DatabaseManager to the service, but shares one connection."""

    def __init__(self, conn):
        self.conn = conn

    @contextmanager
    def transaction(self):
        with self.conn.transaction():      # nested -> SAVEPOINT
            yield self.conn


@pytest.fixture
def db_conn():
    conn = DatabaseManager().connect()
    try:
        with conn.transaction(force_rollback=True):   # outer BEGIN ... ROLLBACK
            yield conn
    finally:
        conn.close()


@pytest.fixture
def test_db(db_conn):
    return SavepointDB(db_conn)


@pytest.fixture
def service(test_db):
    return ComplaintService(test_db)


@pytest.fixture
def api(test_db, service):
    return TestClient(create_app(db=test_db, service=service))


def count(conn, sql, *params):
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchone()["n"]


    """Each test uses an outer transaction that is rolled back.

Service transactions use savepoints on the same connection.
"""

from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from src.api.main import create_app
from src.data.session_manager import DatabaseManager
from src.services.complaint_service import ComplaintService


class SavepointDB:
    def __init__(self, conn):
        self.conn = conn

    @contextmanager
    def transaction(self):
        with Session(
            bind=self.conn,
            join_transaction_mode="create_savepoint",
        ) as session:
            with session.begin():
                yield session


@pytest.fixture
def db_conn():
    db = DatabaseManager()

    try:
        with db.engine.connect() as conn:
            transaction = conn.begin()

            try:
                yield conn
            finally:
                transaction.rollback()
    finally:
        db.engine.dispose()


@pytest.fixture
def test_db(db_conn):
    return SavepointDB(db_conn)


@pytest.fixture
def service(test_db):
    return ComplaintService(test_db)


@pytest.fixture
def api(test_db, service):
    with TestClient(create_app(db=test_db, service=service)) as client:
        yield client


def count(conn, sql, *params):
    result = conn.exec_driver_sql(sql, params)
    return result.mappings().one()["n"]
