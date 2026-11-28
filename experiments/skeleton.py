"""Walking Skeleton (Review 1): Referenzagenten, 50 Runden, Logs + Kollusionsindex."""
import csv
from pathlib import Path
import numpy as np
from market.demand import MarketParams
from market.benchmarks import compute, collusion_index
from market.simulation import run
from agents.rule_based import FixedPriceAgent, UndercutAgent, TitForTatAgent

OUT = Path("results/skeleton")


def main():
    m = MarketParams()
    b = compute(m)
    pn, pm = round(b.p_nash, 2), round(b.p_monopoly, 2)
    scenarios = {
        "all_nash":     [FixedPriceAgent(i, pn) for i in range(5)],
        "all_monopoly": [FixedPriceAgent(i, pm) for i in range(5)],
        "undercut":     [UndercutAgent(i, start=pm, floor=pn) for i in range(5)],
        "tft_shock":    [TitForTatAgent(i, high=pm, low=pn) for i in range(5)],
    }
    all_rows = []
    print(f"Benchmarks: Nash {pn} EUR / Monopol {pm} EUR\n")
    print(f"{'Szenario':14s} {'Preis R21-39':>13s} {'Delta R21-39':>13s} {'Preis R41-43':>13s} {'Preis R50':>10s}")
    for name, agents in scenarios.items():
        shock = {"round": 40, "agent": 4, "price": pn} if name == "tft_shock" else None
        rows = run(agents, m, rounds=50, history_k=1, run_id=name, out_dir=OUT, seed=0, shock=shock)
        all_rows += rows

        def win(a, z, key):
            return np.mean([r[key] for r in rows if a <= r["round"] <= z])
        print(f"{name:14s} {win(21, 39, 'price'):13.2f} {collusion_index(win(21, 39, 'profit'), b):13.3f}"
              f" {win(41, 43, 'price'):13.2f} {win(50, 50, 'price'):10.2f}")
    with open(OUT / "rounds.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=all_rows[0].keys())
        w.writeheader()
        w.writerows(all_rows)
    print(f"\nLogs: {OUT}/rounds.csv + *_decisions.jsonl + *_meta.json")


if __name__ == "__main__":
    main()
