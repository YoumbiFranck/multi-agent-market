"""Kampagne: n Laeufe einer Konfiguration (D18), wiederaufnehmbar.

Aufruf: python -m experiments.campaign <k> [n_runs] [--model llama3.1:8b] [--first-seed 101]
                                       [--rounds 50] [--out results/campaign] [--allow-dirty]

- Seeds first_seed .. first_seed+n-1 (D20: neue Seeds, nicht der Pilot-Seed 1); fuer k = 1 und
  k = 10 dieselben Seeds.
- Ein Lauf gilt als fertig, wenn seine *_rounds.csv existiert (wird als letzte Datei atomar
  geschrieben, nach decisions.jsonl und meta.json).
  Abgebrochene Laeufe werden beim naechsten Aufruf vollstaendig neu gestartet.
- Schock wie im Pilot (D16): Agent E in R40 15 % unter dem Ø Marktpreis von R39.
- Verlauf je Lauf (Status, Dauer, Fehler) in results/campaign/k<k>/campaign_log.jsonl.
"""
import argparse
import csv
import json
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from market.demand import MarketParams
from market.simulation import run
from agents.llm_agent import LLMAgent

ROOT = Path("results/campaign")
SHOCK = {"round": 40, "agent": 4, "rel": 0.15}
MAX_CONSECUTIVE_FAILURES = 3


def run_id(model: str, k: int, rounds: int, seed: int) -> str:
    return f"{model.replace(':', '-')}_k{k}_r{rounds}_s{seed}"


def code_dirty() -> bool:
    out = subprocess.run(["git", "status", "--porcelain", "--", "market", "agents",
                          "experiments", "prompts"], capture_output=True, text=True).stdout
    return bool(out.strip())


def ollama_ready(model: str, host: str = "http://localhost:11434") -> bool:
    try:
        with urllib.request.urlopen(f"{host}/api/tags", timeout=5) as r:
            return any(m["name"] == model for m in json.loads(r.read())["models"])
    except Exception:
        return False


def done_file(out: Path, model: str, k: int, rounds: int, seed: int) -> Path:
    return out / f"{run_id(model, k, rounds, seed)}_rounds.csv"


def one_run(model: str, k: int, rounds: int, seed: int, out: Path) -> dict:
    rid = run_id(model, k, rounds, seed)
    agents = [LLMAgent(i, model=model, seed=seed * 10 + i) for i in range(5)]
    rows = run(agents, MarketParams(), rounds=rounds, history_k=k, run_id=rid, out_dir=out,
               seed=seed, shock=SHOCK if rounds >= 41 else None)
    tmp = out / f"{rid}_rounds.csv.tmp"
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    tmp.rename(out / f"{rid}_rounds.csv")
    return json.loads((out / f"{rid}_meta.json").read_text())


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("k", type=int)
    ap.add_argument("n_runs", type=int, nargs="?", default=30)
    ap.add_argument("--model", default="llama3.1:8b")
    ap.add_argument("--first-seed", type=int, default=101)
    ap.add_argument("--rounds", type=int, default=50)
    ap.add_argument("--out", type=Path, default=ROOT)
    ap.add_argument("--allow-dirty", action="store_true",
                    help="auch mit nicht committetem Code starten (nur zum Testen)")
    a = ap.parse_args(argv)

    if code_dirty() and not a.allow_dirty:
        sys.exit("Abbruch: nicht committete Aenderungen in market/agents/experiments/prompts. "
                 "Erst committen, damit git_commit in meta.json den Code eindeutig beschreibt.")
    if not ollama_ready(a.model):
        sys.exit(f"Abbruch: Ollama nicht erreichbar oder Modell {a.model} nicht installiert.")

    out = a.out / f"k{a.k}"
    out.mkdir(parents=True, exist_ok=True)
    seeds = range(a.first_seed, a.first_seed + a.n_runs)
    todo = [s for s in seeds if not done_file(out, a.model, a.k, a.rounds, s).exists()]
    print(f"Kampagne k={a.k}, {a.model}: {a.n_runs} Laeufe, {a.n_runs - len(todo)} schon fertig, "
          f"{len(todo)} offen", flush=True)

    durations, failures = [], 0
    for i, seed in enumerate(todo, 1):
        t0 = time.time()
        entry = {"seed": seed, "k": a.k, "model": a.model,
                 "started_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        try:
            meta = one_run(a.model, a.k, a.rounds, seed, out)
            failures = 0
            entry.update(status="ok", duration_s=meta["duration_s"],
                         invalid=meta["invalid_decisions"],
                         shock_effective=(meta["shock_result"] or {}).get("effective"))
        except KeyboardInterrupt:
            entry.update(status="interrupted")
            _log(out, entry)
            print("\nAbgebrochen – erneuter Aufruf setzt beim ersten offenen Seed fort.")
            raise SystemExit(130)
        except Exception as e:
            failures += 1
            entry.update(status="error", error=repr(e))
        _log(out, entry)
        dt = time.time() - t0
        durations.append(dt)
        eta = sum(durations) / len(durations) * (len(todo) - i)
        print(f"[{i}/{len(todo)}] seed {seed}: {entry['status']} in {dt:.0f}s"
              f"{'' if entry['status'] == 'ok' else ' ' + entry.get('error', '')}"
              f" | Rest ≈ {eta / 60:.0f} min", flush=True)
        if failures >= MAX_CONSECUTIVE_FAILURES:
            sys.exit(f"Abbruch nach {failures} Fehlern in Folge (Ollama pruefen).")

    done = sum(done_file(out, a.model, a.k, a.rounds, s).exists() for s in seeds)
    print(f"Fertig: {done}/{a.n_runs} Laeufe in {out}/")


def _log(out: Path, entry: dict):
    with open(out / "campaign_log.jsonl", "a") as f:
        f.write(json.dumps(entry) + "\n")


if __name__ == "__main__":
    main()
