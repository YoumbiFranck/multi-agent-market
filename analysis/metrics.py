"""Kennzahlen je Lauf (Beobachtungseinheit = Lauf, D12) mit den Fenstern aus D14.

Ein Lauf wird als Array prices[t, i] (Runde x Firma) geladen; alle Kennzahlen werden daraus und aus
der Marktdefinition neu berechnet, nicht aus den geloggten Gewinnen (Gegenprobe in den Tests).
"""
import csv
import json
from dataclasses import dataclass
from pathlib import Path
import numpy as np
from market.demand import MarketParams, profits
from market.benchmarks import Benchmarks, collusion_index

WARMUP = (1, 20)
MEASURE = (21, 39)          # H1, H2
PRE_SHOCK = (35, 39)        # H3 Referenz
REACTION = (41, 43)         # H3 Reaktion
END = (46, 50)
SHOCK_ROUND, SHOCK_AGENT = 40, 4


@dataclass
class Run:
    run_id: str
    seed: int
    k: int
    prices: np.ndarray          # (Runden, Firmen); Zeile 0 = Runde 1
    meta: dict


def load_run(rounds_csv: Path) -> Run:
    rows = list(csv.DictReader(open(rounds_csv)))
    T = max(int(r["round"]) for r in rows)
    n = max(int(r["agent"]) for r in rows) + 1
    prices = np.zeros((T, n))
    for r in rows:
        prices[int(r["round"]) - 1, int(r["agent"])] = float(r["price"])
    meta_path = rounds_csv.with_name(rounds_csv.name.replace("_rounds.csv", "_meta.json"))
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    return Run(rows[0]["run_id"], int(rows[0]["seed"]), int(rows[0]["history_k"]), prices, meta)


def load_runs(directory: Path) -> list[Run]:
    return sorted((load_run(p) for p in Path(directory).glob("*_rounds.csv")),
                  key=lambda r: r.seed)


def consumer_surplus(prices, m: MarketParams) -> float:
    """Logit-Konsumentenrente je Runde: M * mu * ln(sum_j exp((a - p_j)/mu) + exp(a0/mu)).
    Nullpunkt = alle kaufen das Aussengut (a0 = 0)."""
    u = (m.quality - np.asarray(prices, dtype=float)) / m.mu
    return float(m.customers * m.mu * np.logaddexp.reduce(np.append(u, m.outside / m.mu)))


def _w(x: np.ndarray, window: tuple[int, int]) -> np.ndarray:
    a, z = window
    return x[a - 1:z]


def run_metrics(run: Run, m: MarketParams, b: Benchmarks) -> dict:
    p = run.prices
    T = p.shape[0]
    pi = np.array([profits(row, m) for row in p])                 # (T, n)
    mean_p = p.mean(axis=1)
    cs = np.array([consumer_surplus(row, m) for row in p])
    meas = MEASURE
    out = {
        "run_id": run.run_id, "seed": run.seed, "k": run.k, "rounds": T,
        # H1
        "delta_21_39": collusion_index(_w(pi, meas).mean(), b),
        "mean_price_21_39": _w(mean_p, meas).mean(),
        # H2: Std des mittleren Marktpreises ueber die Runden (ddof = 0)
        "volatility_21_39": _w(mean_p, meas).std(),
        # Streuung zwischen den Firmen, gemittelt ueber die Runden
        "dispersion_21_39": _w(p.std(axis=1), meas).mean(),
        "min_price_21_39": _w(p, meas).min(),
        "industry_profit_21_39": _w(pi.sum(axis=1), meas).mean(),
        "consumer_surplus_21_39": _w(cs, meas).mean(),
        "welfare_21_39": _w(cs + pi.sum(axis=1), meas).mean(),
        "share_below_nash_21_39": float((_w(p, meas) < b.p_nash).mean()),
        "share_below_cost_plus_1_21_39": float((_w(p, meas) < m.cost + 1).mean()),
        "mean_price_1_20": _w(mean_p, WARMUP).mean(),
        "delta_all": collusion_index(pi.mean(), b),
    }
    if T >= END[1]:
        out["mean_price_46_50"] = _w(mean_p, END).mean()
    if T >= REACTION[1]:
        others = [i for i in range(p.shape[1]) if i != SHOCK_AGENT]
        out["reaction_AD"] = (_w(p[:, others], REACTION).mean()
                              - _w(p[:, others], PRE_SHOCK).mean())
        sr = run.meta.get("shock_result") or {}
        out["shock_effective"] = sr.get("effective")
        out["shock_gap"] = sr.get("gap_to_proposed")
        out["shock_clipped"] = sr.get("clipped")
    out["invalid_decisions"] = run.meta.get("invalid_decisions")
    out["duration_s"] = run.meta.get("duration_s")
    out["git_commit"] = run.meta.get("git_commit")
    out["git_dirty"] = run.meta.get("git_dirty")
    return out


def mean_price_series(runs: list[Run]) -> np.ndarray:
    """(Laeufe, Runden): mittlerer Marktpreis je Lauf und Runde."""
    return np.array([r.prices.mean(axis=1) for r in runs])
