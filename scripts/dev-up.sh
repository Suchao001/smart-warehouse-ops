#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_DIR="$ROOT_DIR/.logs"
mkdir -p "$LOG_DIR"

is_port_listening() {
  lsof -iTCP:"$1" -sTCP:LISTEN -t >/dev/null 2>&1
}

echo "=== Smart Warehouse & Order Ops — Local Startup ==="

# 1. FastAPI Backend (:8000)
if is_port_listening 8000; then
  echo "[OK] Backend (FastAPI) already running on http://127.0.0.1:8000"
else
  echo "[START] Starting Backend (FastAPI) on :8000..."
  (
    cd "$ROOT_DIR/backend"
    PYTHONPATH=. nohup .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload \
      >"$LOG_DIR/backend.log" 2>&1 &
  )
fi

# 2. Next.js Frontend (:3000)
if is_port_listening 3000; then
  echo "[OK] Frontend (Next.js) already running on http://localhost:3000"
else
  echo "[START] Starting Frontend (Next.js) on :3000..."
  (
    cd "$ROOT_DIR/frontend"
    nohup pnpm dev >"$LOG_DIR/frontend.log" 2>&1 &
  )
fi

# 3. 2-Way Telegram Copilot Bot
if pgrep -f "scripts/telegram_bot.py" >/dev/null 2>&1; then
  echo "[OK] Telegram Copilot Bot already running"
elif grep -qE '^TELEGRAM_BOT_TOKEN=.+' "$ROOT_DIR/backend/.env" 2>/dev/null; then
  echo "[START] Starting Telegram Copilot Bot (long polling)..."
  (
    cd "$ROOT_DIR/backend"
    PYTHONPATH=. nohup .venv/bin/python scripts/telegram_bot.py \
      >"$LOG_DIR/telegram_bot.log" 2>&1 &
  )
else
  echo "[SKIP] Telegram Bot (set TELEGRAM_BOT_TOKEN in backend/.env to enable)"
fi

# 4. n8n Automation (:5678 via Docker)
if is_port_listening 5678; then
  echo "[OK] n8n already running on http://localhost:5678"
elif command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  echo "[START] Starting n8n (Docker) on :5678..."
  docker run -d --rm --name n8n -p 5678:5678 \
    -v "$HOME/.n8n-warehouse:/home/node/.n8n" \
    n8nio/n8n >/dev/null
else
  echo "[SKIP] n8n (Docker daemon is not running)"
fi

echo ""
echo "Services:"
echo "  Frontend : http://localhost:3000"
echo "  Backend  : http://127.0.0.1:8000/docs"
echo "  n8n      : http://localhost:5678"
echo "  Logs     : $LOG_DIR"
