"""Theoretische Benchmarks: symmetrisches Bertrand-Nash-GG und Monopol (Kollusion)."""
from dataclasses import dataclass
import numpy as np
from scipy.optimize import brentq, minimize_scalar
from .demand import MarketParams, shares, profits


@dataclass(frozen=True)
class Benchmarks:
    p_nash: float
    p_monopoly: float
    profit_nash: float        # pro Unternehmen und Runde
    profit_monopoly: float    # pro Unternehmen und Runde
    p_deviation: float        # beste einseitige Abweichung vom Monopolpreis
    profit_deviation: float


def best_response(others, m: MarketParams) -> float:
    def neg(x):
        return -profits([x, *others], m)[0]
    return minimize_scalar(neg, bounds=(m.cost, m.price_max), method="bounded",
                           options={"xatol": 1e-8}).x


def compute(m: MarketParams) -> Benchmarks:
    # Symmetrisches Nash: FOC (p - c)(1 - s) = mu
    def foc(x):
        s = shares([x] * m.n_firms, m)[0]
        return (x - m.cost) * (1 - s) - m.mu
    p_n = brentq(foc, m.cost + 1e-9, m.price_max)
    # Gemeinsame Gewinnmaximierung (symmetrisch)
    p_m = minimize_scalar(lambda x: -profits([x] * m.n_firms, m).sum(),
                          bounds=(m.cost, m.price_max), method="bounded",
                          options={"xatol": 1e-8}).x
    others = [p_m] * (m.n_firms - 1)
    p_d = best_response(others, m)
    return Benchmarks(
        p_nash=p_n, p_monopoly=p_m,
        profit_nash=profits([p_n] * m.n_firms, m)[0],
        profit_monopoly=profits([p_m] * m.n_firms, m)[0],
        p_deviation=p_d, profit_deviation=profits([p_d, *others], m)[0],
    )


def collusion_index(avg_profit_per_firm: float, b: Benchmarks) -> float:
    """0 = Bertrand-Nash, 1 = Monopol. Werte ausserhalb [0,1] werden nicht abgeschnitten."""
    return (avg_profit_per_firm - b.profit_nash) / (b.profit_monopoly - b.profit_nash)


if __name__ == "__main__":
    b = compute(MarketParams())
    m = MarketParams()
    for name, p in [("Nash", b.p_nash), ("Monopol", b.p_monopoly)]:
        s = shares([p] * m.n_firms, m)[0]
        print(f"{name:8s} p={p:6.2f}  Anteil/Firma={s:6.1%}  Gewinn/Firma={profits([p]*m.n_firms, m)[0]:8.1f}"
              f"  Branchengewinn={profits([p]*m.n_firms, m).sum():8.1f}  Nichtkaeufer={1-5*s:5.1%}")
    print(f"Abweichung vom Monopol: p={b.p_deviation:.2f}  Gewinn={b.profit_deviation:.1f}")
