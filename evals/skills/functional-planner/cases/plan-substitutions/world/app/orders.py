from flask import Blueprint, jsonify, request

from . import db
from .models import Order, OrderLine, Product
from .notify import send_order_confirmation

bp = Blueprint("orders", __name__, url_prefix="/orders")

STATUSES = ["placed", "picking", "ready", "out_for_delivery", "collected", "cancelled"]


def place_order(member_id: int, store: str, fulfilment: str, slot_start, items: list[dict]) -> Order:
    order = Order(member_id=member_id, store=store, fulfilment=fulfilment, slot_start=slot_start)
    for item in items:
        product = db.session.get(Product, item["product_id"])
        order.lines.append(
            OrderLine(product_id=product.id, quantity=item["quantity"], price_cents=product.price_cents,
                      note=item.get("note"))
        )
    db.session.add(order)
    db.session.commit()
    send_order_confirmation(order)
    return order


def order_total_cents(order: Order) -> int:
    total = 0
    for line in order.lines:
        if line.line_status == "removed":
            continue
        qty = line.picked_quantity if line.picked_quantity is not None else line.quantity
        total += qty * line.price_cents
    return total


@bp.post("/")
def create():
    data = request.get_json()
    order = place_order(data["member_id"], data["store"], data["fulfilment"], data["slot_start"],
                        data["items"])
    return jsonify({"id": order.id, "total_cents": order_total_cents(order)}), 201
