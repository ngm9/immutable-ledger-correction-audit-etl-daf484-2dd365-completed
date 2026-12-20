from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

import pandas as pd

from risk_ledger_pipeline.csv_io import parse_amount
from risk_ledger_pipeline.loaders import PreparedEntry

VALID_KINDS = {"posting", "reversal", "restatement"}


@dataclass(frozen=True)
class ValidationResult:
    accepted: list[PreparedEntry]
    rejected: list[dict[str, object]]


def _clean_optional(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if text == "" or text.lower() == "nan" or text == "<NA>":
        return None
    return text


class FactBuilder:
    """Validates raw event rows and prepares immutable ledger fact entries."""

    def __init__(self, known_accounts: set[str], source_file: str) -> None:
        self._known_accounts = known_accounts
        self._source_file = source_file

    def build(self, frame: pd.DataFrame) -> ValidationResult:
        accepted: list[PreparedEntry] = []
        rejected: list[dict[str, object]] = []

        for row in frame.to_dict(orient="records"):
            event_id = _clean_optional(row.get("source_event_id"))
            account_id = _clean_optional(row.get("account_id"))
            currency = _clean_optional(row.get("currency"))
            entry_kind = _clean_optional(row.get("entry_kind")) or "posting"
            corrects = _clean_optional(row.get("corrects_event_id"))
            posted_at = _clean_optional(row.get("posted_at"))
            amount: Decimal | None = parse_amount(row.get("amount"))

            reason: str | None = None
            if event_id is None:
                reason = "missing source_event_id"
            elif account_id is None or account_id not in self._known_accounts:
                reason = "unknown or missing account_id"
            elif amount is None:
                reason = "unparseable amount"
            elif entry_kind not in VALID_KINDS:
                reason = "invalid entry_kind"
            elif posted_at is None:
                reason = "missing posted_at"

            if reason is not None:
                rejected.append({**row, "reject_reason": reason})
                continue

            accepted.append(
                PreparedEntry(
                    source_event_id=str(event_id),
                    account_id=str(account_id),
                    amount=amount,  # type: ignore[arg-type]
                    currency=str(currency or "USD"),
                    entry_kind=entry_kind,
                    corrects_event_id=corrects,
                    posted_at=str(posted_at),
                    source_file=self._source_file,
                )
            )

        return ValidationResult(accepted=accepted, rejected=rejected)
