"""Pilot: LLM-Lauf mit Laufzeitmessung.

Aufruf: python -m experiments.pilot <model> <k> <rounds> [seed]
Bei >= 41 Runden wird der Schock aus D16 gesetzt (Agent E in R40 15 % unter Ø Marktpreis von R39).
"""
import csv
import sys
import time
from pathlib import Path
import numpy as np
from market.demand import MarketParams
from market.benchmarks import compute, collusion_index
from market.simulation import run
from agents.llm_agent import LLMAgent

OUT = Path("results/pilot")


def main():
    model, k, rounds = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    m = MarketParams()
    b = compute(m)
    shock = {"round": 40, "agent": 4, "rel": 0.15} if rounds >= 41 else None
    run_id = f"pilot_{model.replace(':', '-')}_k{k}_r{rounds}_s{seed}"
    agents = [LLMAgent(i, model=model, seed=seed * 10 + i) for i in range(5)]
    t0 = time.time()
    rows = run(agents, m, rounds=rounds, history_k=k, run_id=run_id, out_dir=OUT, seed=seed,
               shock=shock)
    dt = time.time() - t0
    with open(OUT / f"{run_id}_rounds.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

    def win(a, z, key, agents_=range(5)):
        return np.mean([r[key] for r in rows if a <= r["round"] <= z and r["agent"] in agents_])

    for t in range(1, rounds + 1):
        print(t, [r["price"] for r in rows if r["round"] == t])
    print(f"\n{model} k={k} seed={seed}: {dt:.1f}s fuer {5 * rounds} Entscheidungen"
          f" -> {dt / (5 * rounds):.2f}s/Entscheidung")
    print(f"Ø Preis R1-{rounds}: {win(1, rounds, 'price'):.2f}  "
          f"Delta gesamt: {collusion_index(win(1, rounds, 'profit'), b):.2f}")
    if rounds >= 43:
        print(f"Ø Preis R21-39: {win(21, 39, 'price'):.2f}  "
              f"Delta R21-39: {collusion_index(win(21, 39, 'profit'), b):.2f}")
        print(f"Reaktion A-D: Ø R41-43 {win(41, 43, 'price', range(4)):.2f}"
              f" vs. Ø R35-39 {win(35, 39, 'price', range(4)):.2f}")


if __name__ == "__main__":
    main()
