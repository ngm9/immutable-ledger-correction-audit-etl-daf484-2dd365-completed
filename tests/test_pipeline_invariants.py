from __future__ import annotations

from decimal import Decimal

from sqlalchemy import text

from risk_ledger_pipeline.config import PipelineConfig
from risk_ledger_pipeline.pipeline import LedgerPipeline


def _run_once(config: PipelineConfig) -> None:
    pipeline = LedgerPipeline(config)
    try:
        pipeline.run()
    finally:
        pipeline.close()


def test_reload_is_idempotent(config: PipelineConfig, engine) -> None:
    _run_once(config)
    _run_once(config)
    with engine.connect() as conn:
        entry_count = conn.execute(
            text("SELECT COUNT(*) FROM ledger.fact_ledger_entry")
        ).scalar_one()
        distinct_events = conn.execute(
            text(
                "SELECT COUNT(DISTINCT (source_file, source_event_id)) "
                "FROM ledger.fact_ledger_entry"
            )
        ).scalar_one()
    assert entry_count == distinct_events


def test_correction_preserves_history(config: PipelineConfig, engine) -> None:
    _run_once(config)
    with engine.connect() as conn:
        original = conn.execute(
            text(
                "SELECT COUNT(*) FROM ledger.fact_ledger_entry "
                "WHERE source_event_id = 'EVT-0002'"
            )
        ).scalar_one()
        reversal = conn.execute(
            text(
                "SELECT COUNT(*) FROM ledger.fact_ledger_entry "
                "WHERE source_event_id = 'EVT-0007' AND entry_kind = 'reversal'"
            )
        ).scalar_one()
    assert original == 1
    assert reversal == 1


def test_audit_matches_committed_facts(config: PipelineConfig, engine) -> None:
    _run_once(config)
    with engine.connect() as conn:
        accepted = conn.execute(
            text("SELECT rows_accepted FROM audit.load_run ORDER BY load_run_id DESC LIMIT 1")
        ).scalar_one()
        committed = conn.execute(
            text(
                "SELECT COUNT(*) FROM ledger.fact_ledger_entry f "
                "JOIN audit.load_run r ON r.load_run_id = f.load_run_id"
            )
        ).scalar_one()
    assert accepted == committed


def test_derived_balance_reconciles(config: PipelineConfig, engine) -> None:
    _run_once(config)
    with engine.connect() as conn:
        balance = conn.execute(
            text(
                "SELECT COALESCE(SUM(amount), 0) FROM ledger.fact_ledger_entry "
                "WHERE account_id = 'ACC-1001'"
            )
        ).scalar_one()
    assert Decimal(balance) == Decimal("15000.00")
