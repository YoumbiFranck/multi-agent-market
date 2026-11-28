"""Logit-Nachfrage und Gewinnfunktion (Markt-Engine, regelfest)."""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class MarketParams:
    n_firms: int = 5
    cost: float = 10.0
    quality: float = 20.0
    outside: float = 0.0
    mu: float = 2.5
    customers: int = 1000
    price_min: float = 10.0
    price_max: float = 30.0


def shares(prices, m: MarketParams) -> np.ndarray:
    """Marktanteile s_i(p) nach Logit-Modell."""
    p = np.asarray(prices, dtype=float)
    u = (m.quality - p) / m.mu
    u0 = m.outside / m.mu
    shift = max(u.max(), u0)                    # numerische Stabilitaet
    e = np.exp(u - shift)
    return e / (e.sum() + np.exp(u0 - shift))


def quantities(prices, m: MarketParams) -> np.ndarray:
    return shares(prices, m) * m.customers


def profits(prices, m: MarketParams) -> np.ndarray:
    p = np.asarray(prices, dtype=float)
    return (p - m.cost) * quantities(p, m)
