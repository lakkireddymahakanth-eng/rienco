def max_allowable_discount(quote_price: float, cost_basis: float, min_profit: float = 100.0) -> float:
    max_discount = quote_price - cost_basis - min_profit
    return max(0.0, max_discount)
