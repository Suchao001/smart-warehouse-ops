# Ticket #06: 2-Way Telegram Ops Copilot Bot (Long Polling)

- **Type:** Feature / Integration
- **Phase:** Part 4 (ChatOps Extension)
- **Priority:** Medium
- **Status:** `DONE`
- **References:** [tdd.md](../../tdd.md), [api-spec.md](../../wiki/api-spec.md)

---

## 1. เป้าหมาย (Goal)
ให้พนักงานคลัง/ฝ่ายขายสามารถพิมพ์ถาม **Ops Copilot** ผ่าน Telegram Bot (`@wearhousechat_bot`) ได้โดยตรงจากมือถือ โดยไม่ต้องเปิด Public HTTPS / `ngrok`

## 2. งานที่ต้องทำ
- [x] **Telegram Polling Bot (`backend/scripts/telegram_bot.py`):**
  - วนรับข้อความด้วย Telegram `getUpdates` (Long Polling)
  - ส่งคำถามเข้า `POST {BACKEND_API_URL}/ask` แล้วตอบกลับพร้อม `answer`, `tool_used`, และ `citations`
  - รองรับคำสั่ง `/start` และ `/help` พร้อม Error handling เมื่อ Backend ปิดอยู่
- [x] **Env Template (`backend/.env.example`):** เพิ่ม `TELEGRAM_BOT_TOKEN` และ `BACKEND_API_URL`
- [x] **Unit Tests (`backend/tests/test_telegram_bot.py`):** ทดสอบการจัดรูปแบบข้อความ, `/start`, และการยิงเข้า `/ask` แบบ Offline
