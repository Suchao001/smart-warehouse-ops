#!/usr/bin/env bash
set -euo pipefail

echo "=== Stopping Smart Warehouse & Order Ops Local Services ==="

for port in 8000 3000; do
  pids="$(lsof -iTCP:"$port" -sTCP:LISTEN -t 2>/dev/null || true)"
  if [ -n "$pids" ]; then
    echo "$pids" | xargs kill 2>/dev/null || true
    echo "[STOP] Stopped process on port $port"
  fi
done

if pgrep -f "scripts/telegram_bot.py" >/dev/null 2>&1; then
  pkill -f "scripts/telegram_bot.py" 2>/dev/null || true
  echo "[STOP] Stopped Telegram Copilot Bot"
fi

if command -v docker >/dev/null 2>&1 && docker ps --format '{{.Names}}' 2>/dev/null | grep -qx 'n8n'; then
  docker stop n8n >/dev/null
  echo "[STOP] Stopped n8n Docker container"
fi

echo "Done."
