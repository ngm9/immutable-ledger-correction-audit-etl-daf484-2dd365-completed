from __future__ import annotations

import contextlib
from collections.abc import Iterator

import psycopg2
from psycopg2.extensions import connection as PgConnection
from sqlalchemy import Engine, create_engine

from risk_ledger_pipeline.config import DatabaseConfig


class Database:
    """Thin access layer: SQLAlchemy Core for queries, psycopg2 for bulk writes."""

    def __init__(self, config: DatabaseConfig) -> None:
        self._config = config
        self._engine: Engine = create_engine(config.sqlalchemy_url, future=True)

    @property
    def engine(self) -> Engine:
        return self._engine

    @contextlib.contextmanager
    def psycopg2_connection(self) -> Iterator[PgConnection]:
        conn = psycopg2.connect(self._config.psycopg2_dsn())
        try:
            yield conn
        finally:
            conn.close()

    def dispose(self) -> None:
        self._engine.dispose()
