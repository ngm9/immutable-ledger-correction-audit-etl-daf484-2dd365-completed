from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import text

from risk_ledger_pipeline.audit import AuditRecorder
from risk_ledger_pipeline.config import PipelineConfig
from risk_ledger_pipeline.csv_io import read_transactions, write_rejects
from risk_ledger_pipeline.database import Database
from risk_ledger_pipeline.facts import FactBuilder
from risk_ledger_pipeline.loaders import FactBatchLoader

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class LoadOutcome:
    load_run_id: int
    source_file: str
    rows_in: int
    rows_accepted: int
    rows_rejected: int


class LedgerPipeline:
    """Orchestrates reading a delivery, validating it, and loading the ledger."""

    def __init__(self, config: PipelineConfig) -> None:
        self.config = config
        self.database = Database(config.database)
        self.loader = FactBatchLoader(config.batch_size)
        self.audit = AuditRecorder()

    def _known_accounts(self) -> set[str]:
        with self.database.engine.connect() as conn:
            rows = conn.execute(
                text("SELECT account_id FROM reference.account")
            ).fetchall()
        return {str(r[0]) for r in rows}

    def run_file(self, transactions_file: Path) -> LoadOutcome:
        source_file = transactions_file.name
        frame = read_transactions(transactions_file)
        rows_in = len(frame)

        builder = FactBuilder(self._known_accounts(), source_file)
        result = builder.build(frame)

        if result.rejected:
            reject_path = self.config.rejects_dir / f"rejects_{source_file}"
            write_rejects(reject_path, result.rejected)

        with self.database.psycopg2_connection() as conn:
            load_run_id = self.audit.open_run(conn, source_file, rows_in)
            inserted = self.loader.load(conn, result.accepted, load_run_id)
            self.audit.finalize_run(
                conn,
                load_run_id,
                rows_accepted=len(result.accepted),
                rows_rejected=len(result.rejected),
            )
            conn.commit()

        logger.info(
            "Loaded %s: in=%s accepted=%s rejected=%s inserted=%s",
            source_file,
            rows_in,
            len(result.accepted),
            len(result.rejected),
            inserted,
        )
        return LoadOutcome(
            load_run_id=load_run_id,
            source_file=source_file,
            rows_in=rows_in,
            rows_accepted=len(result.accepted),
            rows_rejected=len(result.rejected),
        )

    def run(self) -> LoadOutcome:
        return self.run_file(self.config.transactions_file)

    def close(self) -> None:
        self.database.dispose()
