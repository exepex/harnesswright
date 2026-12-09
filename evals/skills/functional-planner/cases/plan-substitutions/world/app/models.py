from datetime import datetime

from . import db


class Member(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    member_number = db.Column(db.String(12), unique=True, nullable=False)
    email = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(30))
    sms_opt_in = db.Column(db.Boolean, default=False)
    home_store = db.Column(db.String(20), nullable=False)


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sku = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(200), nullable=False)
    department = db.Column(db.String(40), nullable=False)
    price_cents = db.Column(db.Integer, nullable=False)
    sold_by_weight = db.Column(db.Boolean, default=False)
    organic = db.Column(db.Boolean, default=False)
    local = db.Column(db.Boolean, default=False)


class Stock(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.ForeignKey("product.id"), nullable=False)
    store = db.Column(db.String(20), nullable=False)
    on_hand = db.Column(db.Integer, nullable=False, default=0)
    synced_at = db.Column(db.DateTime, default=datetime.utcnow)


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.ForeignKey("member.id"), nullable=False)
    store = db.Column(db.String(20), nullable=False)
    fulfilment = db.Column(db.String(10), nullable=False)  # "pickup" | "delivery"
    slot_start = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="placed")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    lines = db.relationship("OrderLine", backref="order")


class OrderLine(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.ForeignKey("order.id"), nullable=False)
    product_id = db.Column(db.ForeignKey("product.id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price_cents = db.Column(db.Integer, nullable=False)
    picked_quantity = db.Column(db.Integer)
    line_status = db.Column(db.String(20), default="open")  # open | picked | short | removed
    note = db.Column(db.String(200))
