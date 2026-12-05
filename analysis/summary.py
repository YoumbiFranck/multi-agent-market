"""Auswertung einer Kampagne: Kennzahlen je Lauf + Zusammenfassung je Konfiguration.

Aufruf: python -m analysis.summary [k ...]          (Standard: 1)
  -> results/analysis/k<k>_runs.csv, k<k>_summary.csv, k<k>_summary.md
Liegen k = 1 und k = 10 vor, werden zusaetzlich H1-H3 verglichen (comparison.md).
"""
import csv
import sys
from pathlib import Path
import numpy as np
from market.demand import MarketParams
from market.benchmarks import compute
from .metrics import load_runs, run_metrics
from .stats import describe, compare, holm

CAMPAIGN = Path("results/campaign")
OUT = Path("results/analysis")

# (Kennzahl, Beschriftung, Format)
REPORT = [
    ("delta_21_39", "Kollusionsindex Δ R21–39 (H1)", "{:.2f}"),
    ("mean_price_21_39", "Ø Marktpreis R21–39 (€)", "{:.2f}"),
    ("volatility_21_39", "Volatilität Ø Preis R21–39 (€, H2)", "{:.2f}"),
    ("dispersion_21_39", "Dispersion zwischen Firmen R21–39 (€)", "{:.2f}"),
    ("industry_profit_21_39", "Branchengewinn je Runde R21–39 (€)", "{:.0f}"),
    ("consumer_surplus_21_39", "Konsumentenrente je Runde R21–39 (€)", "{:.0f}"),
    ("welfare_21_39", "Wohlfahrt je Runde R21–39 (€)", "{:.0f}"),
    ("share_below_nash_21_39", "Anteil Preise < Nash R21–39", "{:.0%}"),
    ("mean_price_1_20", "Ø Marktpreis R1–20 (€)", "{:.2f}"),
    ("mean_price_46_50", "Ø Marktpreis R46–50 (€)", "{:.2f}"),
    ("reaction_AD", "Reaktion A–D R41–43 − R35–39 (€, H3, nur wirksamer Schock)", "{:+.2f}"),
]
# D12: zweiseitig; Richtung ueber das Vorzeichen von Cliff's delta (k = 10 gegen k = 1).
# Erwartet: H1 delta > 0, H2 delta < 0, H3 delta < 0 (staerkere Bestrafung = staerkere Senkung).
HYPOTHESES = [("H1", "delta_21_39", "+"), ("H2", "volatility_21_39", "−"),
              ("H3", "reaction_AD", "−")]


def values(rows, key):
    if key == "reaction_AD":
        rows = [r for r in rows if r.get("shock_effective")]
    return [r[key] for r in rows if r.get(key) is not None]


def fmt(v, f):
    return "–" if v is None or (isinstance(v, float) and np.isnan(v)) else f.format(v)


def summarize(k: int, m, b) -> list[dict] | None:
    runs = load_runs(CAMPAIGN / f"k{k}")
    if not runs:
        print(f"k={k}: keine Laeufe in {CAMPAIGN / f'k{k}'}")
        return None
    rows = [run_metrics(r, m, b) for r in runs]
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / f"k{k}_runs.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(key for r in rows for key in r)))
        w.writeheader()
        w.writerows(rows)

    summ = []
    for key, label, f in REPORT:
        d = describe(values(rows, key))
        summ.append({"metric": key, "label": label, **d})
    with open(OUT / f"k{k}_summary.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["metric", "label", "n", "mean", "sd", "median", "min",
                                           "max", "ci_low", "ci_high"])
        w.writeheader()
        w.writerows(summ)

    n_eff = sum(bool(r.get("shock_effective")) for r in rows)
    commits = sorted({r["git_commit"] for r in rows})
    lines = [f"# Kampagne k = {k}: {len(rows)} Läufe (Seeds {rows[0]['seed']}–{rows[-1]['seed']})", "",
             f"Benchmarks: Nash {b.p_nash:.2f} € / {b.profit_nash:.0f} €, "
             f"Monopol {b.p_monopoly:.2f} € / {b.profit_monopoly:.0f} € (Gewinn je Firma und Runde).",
             f"Code: {', '.join(commits)}; nicht committete Änderungen: "
             f"{sum(bool(r['git_dirty']) for r in rows)} Läufe.",
             f"Ungültige Entscheidungen: {sum(r['invalid_decisions'] or 0 for r in rows)} von "
             f"{len(rows) * rows[0]['rounds'] * 5}; Laufzeit Ø "
             f"{np.mean([r['duration_s'] for r in rows]):.0f} s.",
             f"Wirksamer Schock (D19): {n_eff} von {len(rows)} Läufen.", "",
             "| Kennzahl | n | Mittelwert | SD | Median | 95-%-KI (Bootstrap) | Min | Max |",
             "|---|---:|---:|---:|---:|---|---:|---:|"]
    for (key, label, f), d in zip(REPORT, summ):
        if d["n"] == 0:
            lines.append(f"| {label} | 0 | – | – | – | – | – | – |")
            continue
        lines.append(f"| {label} | {d['n']} | {fmt(d['mean'], f)} | {fmt(d['sd'], f)} | "
                     f"{fmt(d['median'], f)} | [{fmt(d['ci_low'], f)}; {fmt(d['ci_high'], f)}] | "
                     f"{fmt(d['min'], f)} | {fmt(d['max'], f)} |")
    (OUT / f"k{k}_summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return rows


def comparison(r1, r10):
    tests = []
    for h, key, _ in HYPOTHESES:
        a, c = values(r10, key), values(r1, key)
        if len(a) < 2 or len(c) < 2:
            tests.append((h, key, None))
            continue
        tests.append((h, key, compare(a, c)))
    valid = [t for t in tests if t[2]]
    adj = holm([t[2]["p"] for t in valid])
    lines = ["# Vergleich k = 10 vs. k = 1 (Mann-Whitney U, zweiseitig, Holm; D12)", "",
             "| Hypothese | Kennzahl | erwartete Richtung δ | n (k=10 / k=1) | U | p | p (Holm) | Cliff's δ |",
             "|---|---|:-:|---|---:|---:|---:|---:|"]
    sign = {h: s for h, _, s in HYPOTHESES}
    i = 0
    for h, key, res in tests:
        if res is None:
            lines.append(f"| {h} | {key} | {sign[h]} | zu wenige Läufe | – | – | – | – |")
            continue
        lines.append(f"| {h} | {key} | {sign[h]} | {res['n_a']} / {res['n_b']} | {res['U']:.0f} | "
                     f"{res['p']:.4f} | {adj[i]:.4f} | {res['cliffs_delta']:+.2f} |")
        i += 1
    (OUT / "comparison.md").write_text("\n".join(lines) + "\n")
    print("\n" + "\n".join(lines))


def main(argv=None):
    ks = [int(x) for x in (argv if argv is not None else sys.argv[1:])] or [1]
    m = MarketParams()
    b = compute(m)
    res = {k: summarize(k, m, b) for k in ks}
    if res.get(1) and res.get(10):
        comparison(res[1], res[10])


if __name__ == "__main__":
    main()
