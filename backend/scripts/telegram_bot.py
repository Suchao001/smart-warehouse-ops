"""2-way Telegram Ops Copilot bot using Long Polling (no ngrok/HTTPS required).

Forwards incoming Telegram messages to FastAPI POST /ask and replies with
the Copilot answer, selected tool, and SOP citations.
"""

import logging
import os
import time
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("telegram_bot")

WELCOME_MESSAGE = (
    "สวัสดีครับ! ผมคือ Smart Warehouse & Order Ops Copilot\n"
    "ลองพิมพ์ถามได้เลย เช่น:\n"
    "- มีสินค้าตัวไหน low stock บ้าง?\n"
    "- สินค้า SKU-002 เหลือกี่ชิ้น?\n"
    "- สินค้า Clearance รหัส CLR- คืนได้ไหม?\n"
    "- ของขาดเกิน 5% ต้องทำอย่างไร?"
)


def format_copilot_reply(
    data: dict[str, Any],
    frontend_url: str | None = None,
) -> str:
    """Format POST /ask JSON response into a clean Telegram message with real SOP URLs."""
    base_url = (
        frontend_url
        if frontend_url is not None
        else os.getenv("FRONTEND_URL", "http://localhost:3000")
    ).rstrip("/")

    lines = [data.get("answer", "ไม่สามารถประมวลผลคำตอบได้")]
    meta_parts: list[str] = []
    if data.get("tool_used"):
        meta_parts.append(f"Tool: {data['tool_used']}")
    citations = data.get("citations") or []
    if citations:
        links = [f"{base_url}/?sop={filename}" for filename in citations]
        meta_parts.append(f"Sources:\n" + "\n".join(f"- {url}" for url in links))
    if meta_parts:
        lines.append("")
        lines.append("\n".join(meta_parts))
    return "\n".join(lines)


def send_telegram_message(
    bot_token: str,
    chat_id: int,
    text: str,
    timeout: float = 15.0,
) -> None:
    """Send a reply message back to a Telegram chat."""
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    response = httpx.post(
        url,
        json={"chat_id": chat_id, "text": text},
        timeout=timeout,
    )
    response.raise_for_status()


def process_update(
    update: dict[str, Any],
    bot_token: str,
    backend_url: str,
) -> str | None:
    """Handle one Telegram update and return the reply text sent (or None)."""
    message = update.get("message")
    if not message or "text" not in message:
        return None

    chat_id = message["chat"]["id"]
    text = (message.get("text") or "").strip()
    if not text:
        return None

    if text.startswith("/start") or text.startswith("/help"):
        send_telegram_message(bot_token, chat_id, WELCOME_MESSAGE)
        return WELCOME_MESSAGE

    try:
        res = httpx.post(
            f"{backend_url.rstrip('/')}/ask",
            json={"question": text},
            timeout=45.0,
        )
        res.raise_for_status()
        reply_text = format_copilot_reply(res.json())
    except httpx.HTTPError as exc:
        logger.warning("Backend /ask failed: %s", exc)
        reply_text = "ไม่สามารถเชื่อมต่อ Backend API ได้ในขณะนี้ (ตรวจสอบว่า FastAPI รันอยู่บนพอร์ต 8000)"

    send_telegram_message(bot_token, chat_id, reply_text)
    return reply_text


def run_polling() -> None:
    """Start the Telegram Long Polling loop."""
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    backend_url = os.getenv("BACKEND_API_URL", "http://127.0.0.1:8000").strip()
    if not bot_token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not set in backend/.env")

    logger.info("Starting Telegram Copilot bot (polling) -> %s/ask", backend_url)
    offset: int | None = None

    while True:
        try:
            params: dict[str, Any] = {"timeout": 25}
            if offset is not None:
                params["offset"] = offset
            resp = httpx.get(
                f"https://api.telegram.org/bot{bot_token}/getUpdates",
                params=params,
                timeout=35.0,
            )
            resp.raise_for_status()
            updates = resp.json().get("result", [])
            for update in updates:
                offset = update["update_id"] + 1
                process_update(update, bot_token=bot_token, backend_url=backend_url)
        except KeyboardInterrupt:
            logger.info("Telegram Copilot bot stopped.")
            break
        except Exception as exc:  # noqa: BLE001
            logger.warning("Polling error: %s (retrying in 3s)", exc)
            time.sleep(3)


if __name__ == "__main__":
    run_polling()
