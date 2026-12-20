from __future__ import annotations

from decimal import Decimal, InvalidOperation
from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS = (
    "source_event_id",
    "account_id",
    "amount",
    "currency",
    "entry_kind",
    "corrects_event_id",
    "posted_at",
)


def read_transactions(path: Path) -> pd.DataFrame:
    """Read raw transaction events, keeping identifiers as exact strings."""
    df = pd.read_csv(
        path,
        dtype={
            "source_event_id": "string",
            "account_id": "string",
            "currency": "string",
            "entry_kind": "string",
            "corrects_event_id": "string",
        },
        keep_default_na=True,
    )
    missing = set(REQUIRED_COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f"Transaction file missing columns: {sorted(missing)}")
    return df


def parse_amount(raw: object) -> Decimal | None:
    """Parse a monetary amount into Decimal, or None if not parseable."""
    if raw is None:
        return None
    text = str(raw).strip()
    if text == "" or text.lower() == "nan":
        return None
    try:
        return Decimal(text)
    except (InvalidOperation, ValueError):
        return None


def write_rejects(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame(rows)
    frame.to_csv(path, index=False)
