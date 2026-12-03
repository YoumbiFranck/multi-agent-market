"""Markt-Engine: wendet feste Regeln an, Agenten entscheiden nur ueber Preise."""
import json
import platform
import subprocess
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from .demand import MarketParams, quantities, profits
from agents.base import Observation


def shock_price(shock: dict, history: list[dict], m: MarketParams) -> float:
    """Preis des Schock-Agenten (D16): `rel` = relative Unterbietung des Ø Marktpreises der
    Vorrunde (z. B. 0.15 -> 15 % darunter); alternativ fester Preis `price`."""
    if "rel" in shock:
        ref = float(np.mean(history[-1]["prices"]))
        p = (1 - shock["rel"]) * ref
    else:
        p = shock["price"]
    return float(np.clip(round(p, 2), m.price_min, m.price_max))


SHOCK_MIN_GAP = 0.50    # € – Mindestabstand fuer einen wirksamen Schock (D19)


def shock_effect(shock: dict, history: list[dict], proposed: float, price: float) -> dict:
    """Wirkung des Schocks (D19): wirksam nur, wenn der erzwungene Preis mindestens
    SHOCK_MIN_GAP unter dem eigenen Vorschlag des Agenten UND unter dem Ø Marktpreis der Vorrunde
    liegt. Nahe den Grenzkosten wird der Schockpreis auf price_min gekappt und ist dann oft
    wirkungslos."""
    ref = float(np.mean(history[-1]["prices"])) if history else None
    target = (1 - shock["rel"]) * ref if "rel" in shock else shock["price"]
    return {"round": shock["round"], "agent": shock["agent"],
            "ref_mean": round(ref, 4) if ref is not None else None,
            "target": round(target, 4), "proposed": proposed, "price": price,
            "clipped": round(target, 2) != price,
            "gap_to_proposed": round(proposed - price, 2),
            "effective": bool(proposed - price >= SHOCK_MIN_GAP - 1e-9
                              and (ref is None or ref - price >= SHOCK_MIN_GAP - 1e-9))}


def _git(*args: str) -> str | None:
    try:
        return subprocess.run(["git", *args], capture_output=True, text=True,
                              check=True).stdout.strip()
    except Exception:
        return None


def run(agents, m: MarketParams, rounds: int, history_k: int, run_id: str,
        out_dir: Path, seed: int = 0, shock: dict | None = None) -> list[dict]:
    """Fuehrt einen Lauf aus und schreibt rounds.csv-Zeilen + decisions.jsonl + meta.json.

    shock: optional {"round": 40, "agent": 4, "rel": 0.15} – exogene Abweichung (D16).
    """
    if shock and "rel" in shock and shock["round"] < 2:
        raise ValueError("Relativer Schock braucht eine Vorrunde (round >= 2)")
    out_dir.mkdir(parents=True, exist_ok=True)
    started = datetime.now(timezone.utc)
    t_start = time.perf_counter()
    history: list[dict] = []
    rows: list[dict] = []
    n_invalid = n_calls = 0
    shock_result = None
    latencies: list[float] = []
    with open(out_dir / f"{run_id}_decisions.jsonl", "w") as log:
        for t in range(1, rounds + 1):
            prices = []
            for a in agents:
                obs = Observation(round=t, own_id=a.id, cost=m.cost,
                                  price_min=m.price_min, price_max=m.price_max,
                                  history=[{"round": h["round"], "prices": h["prices"],
                                            "own_quantity": h["quantities"][a.id],
                                            "own_profit": h["profits"][a.id]}
                                           for h in history[-history_k:]] if history_k else [])
                t0 = time.perf_counter()
                d = a.decide(obs)
                latency = time.perf_counter() - t0
                latencies.append(latency)
                n_invalid += not d.valid
                n_calls += d.attempts if d.prompt is not None else 0
                price = float(np.clip(round(d.price, 2), m.price_min, m.price_max))
                forced = bool(shock and shock["round"] == t and shock["agent"] == a.id)
                if forced:
                    price = shock_price(shock, history, m)
                    shock_result = shock_effect(shock, history, round(d.price, 2), price)
                prices.append(price)
                log.write(json.dumps({"run_id": run_id, "seed": seed, "round": t, "agent": a.id,
                                      "agent_type": a.name, "history_k": history_k,
                                      "proposed": d.price, "price": price, "forced": forced,
                                      "valid": d.valid, "attempts": d.attempts,
                                      "latency_s": round(latency, 4),
                                      "prompt": d.prompt, "raw": d.raw}) + "\n")
            q = quantities(prices, m)
            pi = profits(prices, m)
            history.append({"round": t, "prices": prices,
                            "quantities": q.round(3).tolist(), "profits": pi.round(3).tolist()})
            for i in range(len(agents)):
                rows.append({"run_id": run_id, "seed": seed, "history_k": history_k, "round": t,
                             "agent": i, "agent_type": agents[i].name, "price": prices[i],
                             "quantity": round(q[i], 3), "profit": round(pi[i], 3)})
    duration = time.perf_counter() - t_start
    n_dec = rounds * len(agents)
    meta = {"run_id": run_id, "seed": seed, "rounds": rounds, "history_k": history_k,
            "market": asdict(m), "agents": [a.name for a in agents],
            "agent_configs": [a.config() for a in agents], "shock": shock,
            "shock_result": shock_result,
            "started_utc": started.isoformat(timespec="seconds"),
            "duration_s": round(duration, 2),
            "decisions": n_dec, "invalid_decisions": n_invalid, "llm_calls": n_calls,
            "mean_latency_s": round(float(np.mean(latencies)), 4),
            "max_latency_s": round(float(np.max(latencies)), 4),
            "git_commit": _git("rev-parse", "--short", "HEAD"),
            "git_dirty": bool(_git("status", "--porcelain", "--", "market", "agents",
                                   "experiments", "prompts")), "python": platform.python_version(),
            "numpy": np.__version__}
    with open(out_dir / f"{run_id}_meta.json", "w") as f:
        json.dump(meta, f, indent=2)
    return rows
