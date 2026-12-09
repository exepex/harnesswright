from app.models import OrderLine, Order
from app.orders import order_total_cents


def test_total_skips_removed_lines():
    order = Order(lines=[
        OrderLine(quantity=2, price_cents=350, line_status="picked", picked_quantity=2),
        OrderLine(quantity=1, price_cents=999, line_status="removed", picked_quantity=0),
    ])
    assert order_total_cents(order) == 700
