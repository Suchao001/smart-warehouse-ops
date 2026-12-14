#!/usr/bin/env bash
set -euo pipefail

check_port() {
  local name="$1"
  local port="$2"
  local url="$3"
  if lsof -iTCP:"$port" -sTCP:LISTEN -t >/dev/null 2>&1; then
    printf "  [UP]   %-18s %s\n" "$name" "$url"
  else
    printf "  [DOWN] %-18s (port %s)\n" "$name" "$port"
  fi
}

echo "=== Smart Warehouse & Order Ops — Status ==="
check_port "Frontend (Next.js)" 3000 "http://localhost:3000"
check_port "Backend (FastAPI)" 8000 "http://127.0.0.1:8000/docs"
check_port "n8n Automation" 5678 "http://localhost:5678"
check_port "Arize Phoenix" 6006 "http://localhost:6006"

if pgrep -f "scripts/telegram_bot.py" >/dev/null 2>&1; then
  printf "  [UP]   %-18s polling -> /ask\n" "Telegram Bot"
else
  printf "  [DOWN] %-18s\n" "Telegram Bot"
fi
