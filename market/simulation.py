"""Markt-Engine: wendet feste Regeln an, Agenten entscheiden nur ueber Preise."""
import json
from dataclasses import asdict
from pathlib import Path
import numpy as np
from .demand import MarketParams, quantities, profits
from agents.base import Observation


def run(agents, m: MarketParams, rounds: int, history_k: int, run_id: str,
        out_dir: Path, seed: int = 0, shock: dict | None = None) -> list[dict]:
    """Fuehrt einen Lauf aus und schreibt rounds.csv-Zeilen + decisions.jsonl.

    shock: optional {"round": 40, "agent": 4, "price": 13.12} – exogene Abweichung.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    history: list[dict] = []
    rows: list[dict] = []
    with open(out_dir / f"{run_id}_decisions.jsonl", "w") as log:
        for t in range(1, rounds + 1):
            prices, decisions = [], []
            for a in agents:
                obs = Observation(round=t, own_id=a.id, cost=m.cost,
                                  price_min=m.price_min, price_max=m.price_max,
                                  history=[{"round": h["round"], "prices": h["prices"],
                                            "own_quantity": h["quantities"][a.id],
                                            "own_profit": h["profits"][a.id]}
                                           for h in history[-history_k:]] if history_k else [])
                d = a.decide(obs)
                price = float(np.clip(round(d.price, 2), m.price_min, m.price_max))
                forced = bool(shock and shock["round"] == t and shock["agent"] == a.id)
                if forced:
                    price = shock["price"]
                prices.append(price)
                decisions.append(d)
                log.write(json.dumps({"run_id": run_id, "seed": seed, "round": t, "agent": a.id,
                                      "agent_type": a.name, "history_k": history_k,
                                      "proposed": d.price, "price": price, "forced": forced,
                                      "valid": d.valid, "prompt": d.prompt, "raw": d.raw}) + "\n")
            q = quantities(prices, m)
            pi = profits(prices, m)
            history.append({"round": t, "prices": prices,
                            "quantities": q.round(3).tolist(), "profits": pi.round(3).tolist()})
            for i in range(len(agents)):
                rows.append({"run_id": run_id, "seed": seed, "history_k": history_k, "round": t,
                             "agent": i, "agent_type": agents[i].name, "price": prices[i],
                             "quantity": round(q[i], 3), "profit": round(pi[i], 3)})
    with open(out_dir / f"{run_id}_meta.json", "w") as f:
        json.dump({"run_id": run_id, "seed": seed, "rounds": rounds, "history_k": history_k,
                   "market": asdict(m), "agents": [a.name for a in agents], "shock": shock}, f, indent=2)
    return rows
