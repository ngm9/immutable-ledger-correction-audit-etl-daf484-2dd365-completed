from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class DatabaseConfig:
    host: str
    port: int
    dbname: str
    user: str
    password: str

    @property
    def sqlalchemy_url(self) -> str:
        return (
            f"postgresql+psycopg2://{self.user}:{self.password}"
            f"@{self.host}:{self.port}/{self.dbname}"
        )

    def psycopg2_dsn(self) -> str:
        return (
            f"host={self.host} port={self.port} dbname={self.dbname} "
            f"user={self.user} password={self.password}"
        )


@dataclass(frozen=True)
class PipelineConfig:
    run_label: str
    database: DatabaseConfig
    incoming_dir: Path
    reference_file: Path
    transactions_file: Path
    rejects_dir: Path
    export_dir: Path
    batch_size: int
    balances_file: str

    @classmethod
    def from_yaml(cls, path: str | Path) -> "PipelineConfig":
        raw: dict[str, Any] = yaml.safe_load(Path(path).read_text())
        db = raw["database"]
        paths = raw["paths"]
        return cls(
            run_label=str(raw["run_label"]),
            database=DatabaseConfig(
                host=str(db["host"]),
                port=int(db["port"]),
                dbname=str(db["dbname"]),
                user=str(db["user"]),
                password=str(db["password"]),
            ),
            incoming_dir=Path(paths["incoming_dir"]),
            reference_file=Path(paths["reference_file"]),
            transactions_file=Path(paths["transactions_file"]),
            rejects_dir=Path(paths["rejects_dir"]),
            export_dir=Path(paths["export_dir"]),
            batch_size=int(raw["load"]["batch_size"]),
            balances_file=str(raw["export"]["balances_file"]),
        )
