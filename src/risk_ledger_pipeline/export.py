from __future__ import annotations

from pathlib import Path

import pandas as pd
from sqlalchemy import text

from risk_ledger_pipeline.config import PipelineConfig
from risk_ledger_pipeline.database import Database


class BalanceExporter:
    """Exports derived per-account balances from the ledger history to CSV."""

    def __init__(self, config: PipelineConfig) -> None:
        self.config = config
        self.database = Database(config.database)

    def export(self) -> Path:
        query = text(
            """
            SELECT account_id,
                   SUM(amount) AS balance,
                   COUNT(*) AS entry_count
            FROM ledger.fact_ledger_entry
            GROUP BY account_id
            ORDER BY account_id
            """
        )
        with self.database.engine.connect() as conn:
            frame = pd.read_sql(query, conn)

        out_dir = self.config.export_dir
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / self.config.balances_file
        frame.to_csv(out_path, index=False)
        return out_path

    def close(self) -> None:
        self.database.dispose()
