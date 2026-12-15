"""Long-only FIFO ledger with explicit cash flows and trading costs."""


def ledger(rows):
    cash = 0.0
    contributions = 0.0
    realised = 0.0
    dividends = 0.0
    lots = {}
    for row in rows:
        kind, qty, price = row["kind"], row["quantity"], row["price"]
        amount, fee, ticker = row["amount"], row["fee"], row["symbol"]
        if kind == "deposit":
            cash += amount
            contributions += amount
        elif kind == "withdrawal":
            cash -= amount
            contributions -= amount
        elif kind == "dividend":
            cash += amount
            dividends += amount
        elif kind == "buy":
            cash -= qty * price + fee
            lots.setdefault(ticker, []).append([qty, price + fee/qty])
        elif kind == "sell":
            remaining = qty
            inventory = lots.setdefault(ticker, [])
            if sum(l[0] for l in inventory) + 1e-9 < qty:
                raise ValueError(f"Insufficient shares of {ticker}")
            cost = 0.0
            while remaining > 1e-9:
                count = min(remaining, inventory[0][0])
                cost += count * inventory[0][1]
                inventory[0][0] -= count
                remaining -= count
                if inventory[0][0] < 1e-9:
                    inventory.pop(0)
            cash += qty * price - fee
            realised += qty*price-fee-cost
        else:
            raise ValueError("Unknown transaction kind")
        if cash < -1e-7:
            raise ValueError("Insufficient cash at this transaction date")
    positions = []
    for ticker, inventory in sorted(lots.items()):
        quantity = sum(l[0] for l in inventory)
        if quantity > 1e-9:
            cost = sum(l[0]*l[1] for l in inventory)
            positions.append({"symbol":ticker, "quantity":quantity, "cost":cost, "average_cost":cost/quantity})
    return {"cash":max(0,cash), "contributions":contributions, "realised":realised,
            "dividends":dividends, "positions":positions}
