#!/bin/bash
# SWISH daily refresh: the same steps as the Dagster jobs (daily_reference, season_refresh,
# daily_models), in order, for the season in progress. Run by launchd every day (see
# scripts/install_daily_refresh.sh) or by hand:  ./scripts/daily_refresh.sh
#
# A failed step is logged and the rest still run (later steps use whatever data is there).
# A lock stops two runs overlapping (NBA Stats ingests must not run concurrently, AGENTS.md).
# Logs: ~/Library/Logs/swish/daily-YYYY-MM-DD.log

set -u
REPO="$(cd "$(dirname "$0")/.." && pwd)"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
export SWISH_DATABASE_URL="postgresql+psycopg://$(whoami)@localhost:5433/swish"
LOG_DIR="$HOME/Library/Logs/swish"
LOG="$LOG_DIR/daily-$(date +%F).log"
LOCK="/tmp/swish-daily-refresh.lock"
PG_CTL=/opt/homebrew/opt/postgresql@16/bin/pg_ctl
PG_DATA=/opt/homebrew/var/postgresql@16

mkdir -p "$LOG_DIR"
exec >>"$LOG" 2>&1
echo "=== SWISH daily refresh $(date '+%F %T %Z') ==="

if ! mkdir "$LOCK" 2>/dev/null; then
  echo "another refresh is running (lock $LOCK); exiting"
  exit 0
fi
trap 'rmdir "$LOCK"' EXIT

cd "$REPO" || { echo "repo not found: $REPO"; exit 1; }

# Postgres on 5433 (AGENTS.md); start it if it isn't running
if ! "$PG_CTL" -D "$PG_DATA" status >/dev/null 2>&1; then
  echo "starting Postgres"
  "$PG_CTL" -D "$PG_DATA" -o "-p 5433" -l /tmp/pg.log start || { echo "Postgres failed"; exit 1; }
  sleep 3
fi

SEASON=$(uv run python -c "from swish.cli import default_current_season; print(default_current_season())")
echo "season in progress: $SEASON"

FAILED=()
step() {
  local name="$1"; shift
  local t0=$(date +%s)
  echo "--- $name"
  if uv run swish "$@"; then
    echo "--- $name ok ($(( $(date +%s) - t0 ))s)"
  else
    echo "--- $name FAILED ($(( $(date +%s) - t0 ))s)"
    FAILED+=("$name")
  fi
}

# reference
step players         ingest players
step rosters         ingest rosters
step curated         curated load            # reloads contracts: surplus must be rebuilt below
# season in progress
step seasons         ingest seasons --first "$SEASON" --last "$SEASON"
step tracking        ingest tracking --first "$SEASON" --last "$SEASON"
step playtypes       ingest playtypes --first "$SEASON" --last "$SEASON"
step matchups        ingest matchups --first "$SEASON" --last "$SEASON"
step pbp             ingest pbp --first "$SEASON" --last "$SEASON"
step transactions    ingest transactions
# models
step schedule        ingest schedule --season "$SEASON"
step standings       ingest standings --first "$SEASON" --last "$SEASON"
step surplus         ml surplus --contract-season "$SEASON" --from-season "$SEASON"
step simulation      sim season --season "$SEASON" --iters 10000

if [ ${#FAILED[@]} -eq 0 ]; then
  echo "=== done $(date '+%T'): all steps ok"
else
  echo "=== done $(date '+%T'): FAILED: ${FAILED[*]}"
  exit 1
fi
