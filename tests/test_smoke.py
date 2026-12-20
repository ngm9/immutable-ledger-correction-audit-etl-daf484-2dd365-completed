from __future__ import annotations

from sqlalchemy import text

from risk_ledger_pipeline.config import PipelineConfig
from risk_ledger_pipeline.csv_io import read_transactions


def test_config_loads(config: PipelineConfig) -> None:
    assert config.run_label
    assert config.batch_size >= 1


def test_reference_seed_present(config: PipelineConfig, engine) -> None:
    with engine.connect() as conn:
        n = conn.execute(
            text("SELECT COUNT(*) FROM reference.account")
        ).scalar_one()
    assert n >= 5


def test_transactions_readable(config: PipelineConfig) -> None:
    frame = read_transactions(config.transactions_file)
    assert len(frame) > 0
    assert "source_event_id" in frame.columns
