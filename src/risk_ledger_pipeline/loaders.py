from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Sequence

from psycopg2.extensions import connection as PgConnection
from psycopg2.extras import execute_values


@dataclass(frozen=True)
class PreparedEntry:
    source_event_id: str
    account_id: str
    amount: Decimal
    currency: str
    entry_kind: str
    corrects_event_id: str | None
    posted_at: str
    source_file: str


INSERT_SQL = (
    "INSERT INTO ledger.fact_ledger_entry "
    "(source_event_id, account_id, amount, currency, entry_kind, "
    "corrects_event_id, posted_at, source_file, load_run_id) VALUES %s"
)


class FactBatchLoader:
    """Batched loader for the append-only ledger fact surface.

    Inserts prepared entries for a single delivery using the shared connection
    so the caller controls the transaction boundary.
    """

    def __init__(self, batch_size: int) -> None:
        self._batch_size = max(1, batch_size)

    def load(
        self,
        conn: PgConnection,
        entries: Sequence[PreparedEntry],
        load_run_id: int,
    ) -> int:
        records = [
            (
                e.source_event_id,
                e.account_id,
                e.amount,
                e.currency,
                e.entry_kind,
                e.corrects_event_id,
                e.posted_at,
                e.source_file,
                load_run_id,
            )
            for e in entries
        ]
        inserted = 0
        with conn.cursor() as cur:
            for start in range(0, len(records), self._batch_size):
                chunk = records[start : start + self._batch_size]
                execute_values(cur, INSERT_SQL, chunk, page_size=self._batch_size)
                inserted += len(chunk)
        return inserted
