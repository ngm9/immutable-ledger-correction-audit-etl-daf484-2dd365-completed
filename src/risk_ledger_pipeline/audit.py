from __future__ import annotations

from psycopg2.extensions import connection as PgConnection


class AuditRecorder:
    """Writes per-delivery load_run audit records.

    A load_run row summarises one load of one source file so reviewers can
    trace ledger entries back to the delivery that produced them.
    """

    def open_run(self, conn: PgConnection, source_file: str, rows_in: int) -> int:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO audit.load_run (source_file, rows_in, rows_accepted, "
                "rows_rejected, status) VALUES (%s, %s, %s, %s, %s) "
                "RETURNING load_run_id",
                (source_file, rows_in, 0, 0, "completed"),
            )
            row = cur.fetchone()
            assert row is not None
            return int(row[0])

    def finalize_run(
        self,
        conn: PgConnection,
        load_run_id: int,
        rows_accepted: int,
        rows_rejected: int,
        status: str = "completed",
    ) -> None:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE audit.load_run SET rows_accepted = %s, rows_rejected = %s, "
                "status = %s, finished_at = now() WHERE load_run_id = %s",
                (rows_accepted, rows_rejected, status, load_run_id),
            )
