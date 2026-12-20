#!/usr/bin/env bash
set -Eeuo pipefail

cd /root/task

echo "[1/6] Installing Python dependencies..."
python -m pip install -q -e .

echo "[2/6] Starting PostgreSQL via Docker Compose..."
docker compose up -d

echo "[3/6] Waiting for PostgreSQL health..."
ATTEMPTS=0
MAX_ATTEMPTS=40
until docker compose exec -T postgres pg_isready -U ledger_user -d ledger_db >/dev/null 2>&1; do
  ATTEMPTS=$((ATTEMPTS + 1))
  if [ "$ATTEMPTS" -ge "$MAX_ATTEMPTS" ]; then
    echo "PostgreSQL did not become ready in time." >&2
    exit 1
  fi
  sleep 2
done
echo "PostgreSQL is accepting connections."

echo "[4/6] Verifying package import and configuration load..."
python -c "import risk_ledger_pipeline; from risk_ledger_pipeline.config import PipelineConfig; cfg = PipelineConfig.from_yaml('config/pipeline.yml'); print('Loaded config for run:', cfg.run_label)"

echo "[5/6] Running happy-path smoke command..."
python -m risk_ledger_pipeline.cli smoke --config config/pipeline.yml

echo "[6/6] Optional test collection (non-gating)..."
set +e
python -m pytest -q --collect-only >/dev/null 2>&1
PYTEST_RC=$?
set -e
if [ "$PYTEST_RC" -ge 2 ] && [ "$PYTEST_RC" -ne 5 ]; then
  echo "pytest could not collect tests (rc=$PYTEST_RC)." >&2
  exit 1
fi

echo "Readiness check complete. Starter is deployable."
exit 0
