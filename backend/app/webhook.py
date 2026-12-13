"""Non-blocking outbound webhook sender for low-stock alerts (n8n integration)."""

import logging
import os

import httpx
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class LowStockAlertPayload(BaseModel):
    """Webhook JSON payload emitted when product stock drops below min_threshold."""

    event: str = "low_stock_alert"
    sku: str
    product_name: str
    current_qty: int
    min_threshold: int
    supplier_email: str | None
    lead_time_days: int


def send_low_stock_webhook(
    payload: LowStockAlertPayload,
    webhook_url: str | None = None,
    timeout_seconds: float = 3.0,
) -> bool:
    """Send a low-stock alert to n8n without raising errors back to callers."""
    target_url = webhook_url if webhook_url is not None else os.getenv("N8N_LOW_STOCK_WEBHOOK_URL", "")
    if not target_url:
        logger.info("N8N_LOW_STOCK_WEBHOOK_URL is not configured; skipping webhook.")
        return False

    try:
        response = httpx.post(
            target_url,
            json=payload.model_dump(),
            timeout=timeout_seconds,
        )
        response.raise_for_status()
        return True
    except httpx.HTTPError as exc:
        logger.warning("Low-stock webhook delivery failed for %s: %s", payload.sku, exc)
        return False
