"""Pilot: misst Laufzeit pro LLM-Aufruf. Aufruf: python -m experiments.pilot <model> <k> <rounds>"""
import sys
import time
from pathlib import Path
import numpy as np
from market.demand import MarketParams
from market.benchmarks import compute, collusion_index
from market.simulation import run
from agents.llm_agent import LLMAgent

model, k, rounds = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
m = MarketParams()
rng = np.random.default_rng(1)
agents = [LLMAgent(i, model=model, seed=1 * 10 + i) for i in range(5)]
t0 = time.time()
rows = run(agents, m, rounds=rounds, history_k=k, run_id=f"pilot_{model.replace(':', '-')}_k{k}",
           out_dir=Path("results/pilot"), seed=1)
dt = time.time() - t0
b = compute(m)
for t in range(1, rounds + 1):
    print(t, [r["price"] for r in rows if r["round"] == t])
print(f"{model} k={k}: {dt:.1f}s fuer {5*rounds} Entscheidungen -> {dt/(5*rounds):.2f}s/Entscheidung;"
      f" Delta gesamt={collusion_index(np.mean([r['profit'] for r in rows]), b):.2f}")
