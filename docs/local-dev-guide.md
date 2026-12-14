# Local Development Run Guide

คู่มือรวมคำสั่งรันทุกส่วนของโปรเจกต์ `smart-warehouse-ops` บนเครื่อง Local

---

## 1. รันทั้งหมดด้วยคำสั่งเดียว (แนะนำ)
สคริปต์จะ **เช็กก่อนทุกตัวว่าพอร์ตหรือโปรเซสรันอยู่แล้วหรือไม่** (ไม่เปิดซ้ำ) และเก็บ Log ไว้ใน `.logs/`

```bash
cd /Users/suchao/Desktop/myproject/smart-warehouse-ops

./scripts/dev-up.sh       # เปิดทุกตัวที่ยังไม่รัน (Backend, Frontend, Telegram Bot, n8n)
./scripts/dev-status.sh   # เช็กสถานะ [UP] / [DOWN] ของทุก Service
./scripts/dev-down.sh     # ปิดทุก Service
```

### URLs หลัก
| Service | Port | URL |
| --- | --- | --- |
| Frontend (Next.js Workbench) | `3000` | http://localhost:3000 |
| Backend (FastAPI + Swagger UI) | `8000` | http://127.0.0.1:8000/docs |
| n8n Automation | `5678` | http://localhost:5678 |
| Arize Phoenix (Optional) | `6006` | http://localhost:6006 |

---

## 2. คำสั่งรันแยกทีละ Service (Manual)

### Backend (FastAPI + SQLite + RAG + Agent)
```bash
cd /Users/suchao/Desktop/myproject/smart-warehouse-ops/backend
PYTHONPATH=. .venv/bin/uvicorn app.main:app --reload
```

### Frontend (Next.js + TypeScript)
```bash
cd /Users/suchao/Desktop/myproject/smart-warehouse-ops/frontend
pnpm dev
```

### 2-Way Telegram Ops Copilot Bot (Long Polling)
*(ต้องตั้งค่า `TELEGRAM_BOT_TOKEN` ใน `backend/.env` และเปิด Backend `:8000` ไว้ก่อน)*
```bash
cd /Users/suchao/Desktop/myproject/smart-warehouse-ops/backend
PYTHONPATH=. .venv/bin/python scripts/telegram_bot.py
```

### n8n Automation (Docker)
```bash
docker run -it --rm --name n8n -p 5678:5678 \
  -v ~/.n8n-warehouse:/home/node/.n8n \
  n8nio/n8n
```

---

## 3. คำสั่งทดสอบ & Evaluation

### Unit & API Tests (`pytest`)
```bash
cd /Users/suchao/Desktop/myproject/smart-warehouse-ops/backend
PYTHONPATH=. .venv/bin/pytest -v
```

### RAG Benchmark 10 ข้อ (`v1` vs `v2` vs `v3`)
```bash
cd /Users/suchao/Desktop/myproject/smart-warehouse-ops/backend
PYTHONPATH=. .venv/bin/python scripts/run_eval.py
```

### Frontend Production Build Check
```bash
cd /Users/suchao/Desktop/myproject/smart-warehouse-ops/frontend
pnpm build
```

### ดู Logs เมื่อรันผ่าน `dev-up.sh`
```bash
tail -f .logs/backend.log
tail -f .logs/frontend.log
tail -f .logs/telegram_bot.log
```
