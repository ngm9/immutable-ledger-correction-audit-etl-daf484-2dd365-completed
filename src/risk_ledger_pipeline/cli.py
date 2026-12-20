from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from risk_ledger_pipeline.config import PipelineConfig
from risk_ledger_pipeline.export import BalanceExporter
from risk_ledger_pipeline.pipeline import LedgerPipeline


def _configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


def _cmd_smoke(config: PipelineConfig) -> int:
    """Non-strict deployability path: read the delivery and validate it."""
    from risk_ledger_pipeline.csv_io import read_transactions

    frame = read_transactions(config.transactions_file)
    logging.getLogger("smoke").info(
        "Smoke read %s rows from %s", len(frame), config.transactions_file.name
    )
    return 0


def _cmd_run(config: PipelineConfig) -> int:
    pipeline = LedgerPipeline(config)
    try:
        outcome = pipeline.run()
    finally:
        pipeline.close()
    logging.getLogger("run").info("Completed load_run_id=%s", outcome.load_run_id)
    return 0


def _cmd_export(config: PipelineConfig) -> int:
    exporter = BalanceExporter(config)
    try:
        out_path = exporter.export()
    finally:
        exporter.close()
    logging.getLogger("export").info("Wrote balances to %s", out_path)
    return 0


def main(argv: list[str] | None = None) -> int:
    _configure_logging()
    parser = argparse.ArgumentParser(description="ClearLedger ledger ETL")
    parser.add_argument("command", choices=["smoke", "run", "export"])
    parser.add_argument("--config", default="config/pipeline.yml")
    args = parser.parse_args(argv)

    config = PipelineConfig.from_yaml(Path(args.config))
    if args.command == "smoke":
        return _cmd_smoke(config)
    if args.command == "run":
        return _cmd_run(config)
    return _cmd_export(config)


if __name__ == "__main__":
    sys.exit(main())
