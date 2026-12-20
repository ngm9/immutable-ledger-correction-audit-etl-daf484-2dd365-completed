from __future__ import annotations

import os
from dataclasses import replace
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text

from risk_ledger_pipeline.config import DatabaseConfig, PipelineConfig

PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture()
def config() -> PipelineConfig:
    base = PipelineConfig.from_yaml(PROJECT_ROOT / "config" / "pipeline.yml")
    db = replace(
        base.database,
        host=os.environ.get("PGHOST", base.database.host),
        port=int(os.environ.get("PGPORT", base.database.port)),
    )
    return replace(
        base,
        database=db,
        incoming_dir=PROJECT_ROOT / base.incoming_dir,
        reference_file=PROJECT_ROOT / base.reference_file,
        transactions_file=PROJECT_ROOT / base.transactions_file,
        rejects_dir=PROJECT_ROOT / base.rejects_dir,
        export_dir=PROJECT_ROOT / base.export_dir,
    )


@pytest.fixture()
def engine(config: PipelineConfig):
    eng = create_engine(config.database.sqlalchemy_url, future=True)
    yield eng
    eng.dispose()


@pytest.fixture(autouse=True)
def clean_state(config: PipelineConfig):
    eng = create_engine(config.database.sqlalchemy_url, future=True)
    with eng.begin() as conn:
        conn.execute(text("TRUNCATE ledger.fact_ledger_entry RESTART IDENTITY"))
        conn.execute(text("TRUNCATE audit.load_run RESTART IDENTITY CASCADE"))
    eng.dispose()
    yield
