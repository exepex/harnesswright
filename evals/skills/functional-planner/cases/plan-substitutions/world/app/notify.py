"""All customer messages go through this module."""
import logging

log = logging.getLogger(__name__)


def _send_email(to: str, subject: str, body: str) -> None:
    log.info("email to=%s subject=%s", to, subject)


def _send_sms(to: str, body: str) -> None:
    log.info("sms to=%s", to)


def send_order_confirmation(order) -> None:
    _send_email("member", f"Order {order.id} received", "Thanks for your order.")


def send_ready_message(order) -> None:
    removed = [l for l in order.lines if l.line_status == "removed"]
    body = f"Order {order.id} is ready."
    if removed:
        body += f" {len(removed)} item(s) were unavailable and you were not charged for them."
    _send_email("member", f"Order {order.id} ready", body)
