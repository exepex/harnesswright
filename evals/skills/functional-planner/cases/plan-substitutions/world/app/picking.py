"""Picking screen used by store staff on handheld scanners."""
from flask import Blueprint, jsonify

from . import db
from .models import Order, OrderLine
from .notify import send_ready_message

bp = Blueprint("picking", __name__, url_prefix="/picking")


def mark_picked(line: OrderLine, quantity: int) -> None:
    line.picked_quantity = quantity
    line.line_status = "picked" if quantity >= line.quantity else "short"
    db.session.commit()


def mark_unavailable(line: OrderLine) -> None:
    # Today the picker can only drop the item. The member sees it missing on the receipt.
    line.picked_quantity = 0
    line.line_status = "removed"
    db.session.commit()


def finish_order(order: Order) -> None:
    order.status = "ready" if order.fulfilment == "pickup" else "out_for_delivery"
    db.session.commit()
    send_ready_message(order)


@bp.get("/<int:order_id>")
def view(order_id: int):
    order = db.get_or_404(Order, order_id)
    return jsonify([
        {"line": l.id, "product": l.product_id, "qty": l.quantity, "status": l.line_status,
         "note": l.note}
        for l in order.lines
    ])
