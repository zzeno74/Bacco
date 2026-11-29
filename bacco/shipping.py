"""Costo di spedizione e costo reale per bottiglia."""
from __future__ import annotations


def shipping_cost(rule: dict, bottles: int, subtotal: float) -> float:
    free_from = rule.get("free_from")
    if free_from is not None and subtotal >= free_from:
        return 0.0
    for tier in rule.get("tiers") or []:
        if bottles <= tier["max_bottles"]:
            return float(tier["fee"])
    return float(rule.get("fee") or 0.0)


def order_total(rule: dict, unit_price: float, bottles: int) -> dict:
    sub = round(unit_price * bottles, 2)
    ship = shipping_cost(rule, bottles, sub)
    total = round(sub + ship, 2)
    # quante bottiglie servono per avere la spedizione gratuita
    free_from = rule.get("free_from")
    to_free = None
    if free_from and unit_price > 0:
        n = int(-(-free_from // unit_price))
        to_free = n
    return {
        "bottles": bottles,
        "subtotal": sub,
        "shipping": ship,
        "total": total,
        "per_bottle": round(total / bottles, 2),
        "bottles_for_free_shipping": to_free,
        "shipping_verified": bool(rule.get("verified")),
    }
