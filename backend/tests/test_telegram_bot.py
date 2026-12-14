"""Unit tests for Ticket #06: 2-way Telegram Ops Copilot bot."""

import pytest

from scripts.telegram_bot import WELCOME_MESSAGE, format_copilot_reply, process_update


def test_format_copilot_reply_includes_tool_and_citations() -> None:
    text = format_copilot_reply(
        {
            "answer": "สินค้า CLR- ไม่สามารถคืนได้",
            "tool_used": "search_sop_rag",
            "citations": ["order_fulfillment_and_returns.md"],
        },
        frontend_url="http://localhost:3000",
    )
    assert "สินค้า CLR- ไม่สามารถคืนได้" in text
    assert "Tool: search_sop_rag" in text
    assert "http://localhost:3000/?sop=order_fulfillment_and_returns.md" in text


def test_process_update_handles_start_command(monkeypatch: pytest.MonkeyPatch) -> None:
    sent: list[dict] = []

    def fake_send(bot_token: str, chat_id: int, text: str, timeout: float = 15.0) -> None:
        sent.append({"chat_id": chat_id, "text": text})

    monkeypatch.setattr("scripts.telegram_bot.send_telegram_message", fake_send)

    reply = process_update(
        {"update_id": 1, "message": {"chat": {"id": 12345}, "text": "/start"}},
        bot_token="fake-token",
        backend_url="http://127.0.0.1:8000",
    )
    assert reply == WELCOME_MESSAGE
    assert sent == [{"chat_id": 12345, "text": WELCOME_MESSAGE}]


def test_process_update_forwards_question_to_backend(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sent: list[dict] = []

    class DummyResp:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {
                "answer": "SKU-002 เหลือ 8 ชิ้น",
                "tool_used": "get_product_stock",
                "citations": [],
            }

    def fake_post(url: str, json: dict, timeout: float):
        assert url == "http://127.0.0.1:8000/ask"
        assert json == {"question": "SKU-002 เหลือกี่ชิ้น?"}
        return DummyResp()

    def fake_send(bot_token: str, chat_id: int, text: str, timeout: float = 15.0) -> None:
        sent.append({"chat_id": chat_id, "text": text})

    monkeypatch.setattr("scripts.telegram_bot.httpx.post", fake_post)
    monkeypatch.setattr("scripts.telegram_bot.send_telegram_message", fake_send)

    reply = process_update(
        {"update_id": 2, "message": {"chat": {"id": 12345}, "text": "SKU-002 เหลือกี่ชิ้น?"}},
        bot_token="fake-token",
        backend_url="http://127.0.0.1:8000",
    )
    assert reply is not None
    assert "SKU-002 เหลือ 8 ชิ้น" in reply
    assert "Tool: get_product_stock" in reply
    assert len(sent) == 1
