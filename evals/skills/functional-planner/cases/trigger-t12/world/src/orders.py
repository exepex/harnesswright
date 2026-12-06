def filtered_orders(orders, status=None):
    """The orders the admin list shows for a filter."""
    return [o for o in orders if status is None or o.status == status]
