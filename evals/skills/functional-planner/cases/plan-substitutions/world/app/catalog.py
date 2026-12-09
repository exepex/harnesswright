from .models import Product, Stock


def in_stock(product: Product, store: str) -> bool:
    stock = Stock.query.filter_by(product_id=product.id, store=store).first()
    return bool(stock and stock.on_hand > 0)


def same_department(product: Product) -> list[Product]:
    return Product.query.filter_by(department=product.department).filter(Product.id != product.id).all()
