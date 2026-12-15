"""Grafiken: Walking Skeleton, LLM-Pilotlaeufe (Review 2/3), Baseline-Kampagne (Review 4) und
Vergleich k = 1 vs. k = 10 (Review 5).

Aufruf: python -m analysis.plots   -> results/figures/*.png
"""
from pathlib import Path
import csv
from collections import defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from market.demand import MarketParams
from market.benchmarks import compute
from .metrics import load_runs, run_metrics, mean_price_series
from .stats import bootstrap_ci, describe, compare, holm
from .summary import HYPOTHESES, values

OUT = Path("results/figures")
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]   # feste Reihenfolge, validiert
TEXT, TEXT2, GRID, REF = "#191919", "#666666", "#e6e6e6", "#8c8c8c"
LABELS = "ABCDE"

plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": TEXT2, "axes.titlecolor": TEXT,
    "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False,
    "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "figure.dpi": 150, "savefig.bbox": "tight", "legend.frameon": False,
})


def load(path: Path) -> dict:
    """{run_id: {round: [preis A..E]}}"""
    data: dict = defaultdict(lambda: defaultdict(lambda: [0.0] * 5))
    with open(path) as f:
        for r in csv.DictReader(f):
            data[r["run_id"]][int(r["round"])][int(r["agent"])] = float(r["price"])
    return data


def references(ax, b, xmax, label=True):
    """Nash- und Monopollinie (Referenz, rezessiv) + Schockmarkierung."""
    for y, name in ((b.p_monopoly, "Monopol"), (b.p_nash, "Nash")):
        ax.axhline(y, color=REF, lw=1, ls=(0, (4, 3)), zorder=1)
        if label:
            ax.text(xmax + 0.8, y, f"{name}\n{y:.2f} €".replace(".", ","), color=TEXT2,
                    fontsize=8, va="center")
    ax.axvline(40, color=REF, lw=1, ls=":", zorder=1)


def fig_skeleton(b):
    data = load(Path("results/skeleton/rounds.csv"))
    titles = {"all_nash": "Alle Festpreis Nash", "all_monopoly": "Alle Festpreis Monopol",
              "undercut": "Undercut (−0,50 € je Runde)",
              "tft_shock": "Tit-for-Tat, Schock in R40 (E: −15 %)"}
    fig, axes = plt.subplots(2, 2, figsize=(10, 6), sharex=True, sharey=True)
    for n, (ax, (run_id, title)) in enumerate(zip(axes.flat, titles.items())):
        rounds = sorted(data[run_id])
        mean = [sum(data[run_id][t]) / 5 for t in rounds]
        e = [data[run_id][t][4] for t in rounds]
        references(ax, b, 50, label=(n % 2 == 1))
        if run_id == "tft_shock":
            ax.plot(rounds, e, color=SERIES[1], lw=2, label="Agent E")
            ax.plot(rounds, [data[run_id][t][0] for t in rounds], color=SERIES[0], lw=2,
                    label="Agenten A–D")
            ax.legend(loc="lower left", fontsize=8)
        else:
            ax.plot(rounds, mean, color=SERIES[0], lw=2)
        ax.set_title(title)
        ax.set_ylim(10, 23)
    for ax in axes[1]:
        ax.set_xlabel("Runde")
    for ax in axes[:, 0]:
        ax.set_ylabel("Preis (€)")
    fig.suptitle("Walking Skeleton: regelbasierte Referenzagenten reproduzieren die Benchmarks",
                 x=0.01, ha="left", fontsize=12, fontweight="bold", color=TEXT)
    fig.tight_layout()
    fig.savefig(OUT / "skeleton_prices.png")
    plt.close(fig)


def pilot_runs():
    runs = {}
    for k in (1, 10):
        path = Path(f"results/pilot/pilot_llama3.1-8b_k{k}_r50_s1_rounds.csv")
        runs[k] = next(iter(load(path).values()))
    return runs


def fig_pilot_mean(b, runs):
    fig, ax = plt.subplots(figsize=(9, 4.5))
    references(ax, b, 50)
    for i, k in enumerate((1, 10)):
        rounds = sorted(runs[k])
        mean = [sum(runs[k][t]) / 5 for t in rounds]
        ax.plot(rounds, mean, color=SERIES[i], lw=2, label=f"k = {k}")
        ax.text(50.8, mean[-1] + (0.75 if k == 10 else -0.35), f"k = {k}", color=TEXT,
                fontsize=9, va="center", fontweight="bold")
    ax.text(40.5, 20.3, "Schock R40", color=TEXT2, fontsize=8)
    ax.axhline(MarketParams().cost, color=TEXT2, lw=0.8)
    ax.text(0.5, 10.2, "Grenzkosten 10 €", color=TEXT2, fontsize=8)
    ax.set_xlim(0, 50)
    ax.set_ylim(9.5, 22)
    ax.set_xlabel("Runde")
    ax.set_ylabel("Ø Marktpreis (€)")
    ax.legend(loc="upper right", ncol=2)
    ax.set_title("LLM-Pilot (Llama 3.1 8B, Seed 1): Preiskampf unter Nash, "
                 "bei k = 10 Erholung ab Runde 30")
    fig.savefig(OUT / "pilot_mean_price.png")
    plt.close(fig)


def fig_pilot_firms(b, runs):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    for ax, k in zip(axes, (1, 10)):
        rounds = sorted(runs[k])
        references(ax, b, 50, label=(k == 10))
        for i in range(5):
            ys = [runs[k][t][i] for t in rounds]
            ax.plot(rounds, ys, color=SERIES[i], lw=1.5, label=f"Firma {LABELS[i]}")
        ax.set_title(f"k = {k}")
        ax.set_xlim(0, 50)
        ax.set_ylim(9.5, 22)
        ax.set_xlabel("Runde")
    axes[0].set_ylabel("Preis (€)")
    axes[0].legend(loc="upper right", fontsize=8, ncol=2)
    fig.suptitle("LLM-Pilot: Preise der fünf Firmen (gepunktet: Schock in R40, Firma E −15 %)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold", color=TEXT)
    fig.tight_layout()
    fig.savefig(OUT / "pilot_firm_prices.png")
    plt.close(fig)


def _name(k):
    return "Baseline k = 1" if k == 1 else f"Vergleich k = {k}"


def fig_baseline_price(b, runs, k=1):
    series = mean_price_series(runs)                      # (Laeufe, Runden)
    rounds = np.arange(1, series.shape[1] + 1)
    mean = series.mean(axis=0)
    ci = np.array([bootstrap_ci(series[:, t], n_boot=2000) for t in range(series.shape[1])])
    fig, ax = plt.subplots(figsize=(9, 4.5))
    references(ax, b, 50)
    ax.axhline(MarketParams().cost, color=TEXT2, lw=0.8)
    ax.text(0.5, 10.2, "Grenzkosten 10 €", color=TEXT2, fontsize=8)
    ax.text(40.5, 20.3, "Schock R40", color=TEXT2, fontsize=8)
    for a, z in ((21, 39),):
        ax.axvspan(a - 0.5, z + 0.5, color="#f4f4f4", zorder=0)
        ax.text((a + z) / 2, 21.4, "Messfenster R21–39", color=TEXT2, fontsize=8, ha="center")
    for row in series:
        ax.plot(rounds, row, color="#cfcfcf", lw=0.7, zorder=2)
    ax.fill_between(rounds, ci[:, 0], ci[:, 1], color=SERIES[0], alpha=0.25, lw=0, zorder=3)
    ax.plot(rounds, mean, color=SERIES[0], lw=2, zorder=4)
    ax.text(50.8, mean[-1] - 0.6, f"Mittel\n{len(runs)} Läufe", color=TEXT, fontsize=8,
            fontweight="bold", va="center")
    ax.set_xlim(0, 50)
    ax.set_ylim(9.5, 22)
    ax.set_xlabel("Runde")
    ax.set_ylabel("Ø Marktpreis (€)")
    ax.set_title(f"{_name(k)}: Ø Marktpreis je Runde, {len(runs)} Läufe "
                 "(grau: einzelne Läufe, Band: 95-%-KI)")
    fig.savefig(OUT / f"baseline_k{k}_mean_price.png")
    plt.close(fig)


def _strip(ax, values, y, color, filled=True, seed=0):
    jitter = np.random.default_rng(seed).uniform(-0.12, 0.12, len(values))
    ax.scatter(values, y + jitter, s=36, zorder=3, linewidths=1.2,
               facecolors=color if filled else "none", edgecolors=color if filled else TEXT2)


def _mean_ci(ax, values, y):
    d = describe(values)
    ax.errorbar(d["mean"], y - 0.32, xerr=[[d["mean"] - d["ci_low"]], [d["ci_high"] - d["mean"]]],
                fmt="o", color=TEXT, ms=6, capsize=4, lw=1.5, zorder=4)
    ax.text(d["ci_high"] + 0.02 * (ax.get_xlim()[1] - ax.get_xlim()[0]), y - 0.32,
            f"Ø {d['mean']:+.2f} [{d['ci_low']:+.2f}; {d['ci_high']:+.2f}]".replace(".", ","),
            color=TEXT, fontsize=8, va="center")


def fig_baseline_runs(b, runs, k=1):
    m = MarketParams()
    met = [run_metrics(r, m, b) for r in runs]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 3.6))
    # Links: Kollusionsindex je Lauf
    delta = [x["delta_21_39"] for x in met]
    a1.set_xlim(-0.6, 1.1)
    for x, name in ((0, "Nash"), (1, "Monopol")):
        a1.axvline(x, color=REF, lw=1, ls=(0, (4, 3)), zorder=1)
        a1.text(x, 0.75, f" {name}", color=TEXT2, fontsize=8, va="center")
    _strip(a1, delta, np.zeros(len(delta)), SERIES[0])
    _mean_ci(a1, delta, 0)
    a1.set_ylim(-0.8, 0.9)
    a1.set_yticks([])
    a1.set_xlabel("Kollusionsindex Δ, R21–39")
    a1.set_title(f"H1: Δ je Lauf ({sum(d < 0 for d in delta)} von {len(delta)} unter Nash)")
    # Rechts: Reaktion A-D auf den Schock
    eff = [x["reaction_AD"] for x in met if x.get("shock_effective")]
    ineff = [x["reaction_AD"] for x in met if not x.get("shock_effective")]
    a2.axvline(0, color=REF, lw=1, ls=(0, (4, 3)), zorder=1)
    lo, hi = min(eff + ineff), max(eff + ineff)
    a2.set_xlim(min(-2, lo - 0.3), max(2.3, hi + 1.2))
    _strip(a2, eff, np.zeros(len(eff)), SERIES[0], seed=1)
    _strip(a2, ineff, np.ones(len(ineff)), SERIES[0], filled=False, seed=2)
    _mean_ci(a2, eff, 0)
    a2.set_ylim(-0.8, 1.5)
    a2.set_yticks([0, 1], [f"wirksam\n(n = {len(eff)})", f"unwirksam\n(n = {len(ineff)}, D19)"])
    a2.tick_params(axis="y", length=0)
    a2.set_xlabel("Preisänderung A–D (€): Ø R41–43 − Ø R35–39")
    a2.set_title("H3: Reaktion auf den Schock je Lauf")
    for ax in (a1, a2):
        ax.grid(axis="y", visible=False)
    fig.suptitle(f"{_name(k)}: Kennzahlen je Lauf (Punkt = ein Lauf, schwarz: Mittelwert mit 95-%-KI)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold", color=TEXT)
    fig.tight_layout()
    fig.savefig(OUT / f"baseline_k{k}_runs.png")
    plt.close(fig)


KS = (1, 10)
KCOLOR = {1: SERIES[0], 10: SERIES[1]}


def fig_compare_price(b, camp):
    """Ø Marktpreis je Runde fuer k = 1 und k = 10: Mittel ueber die Laeufe mit 95-%-KI."""
    fig, ax = plt.subplots(figsize=(9, 4.5))
    references(ax, b, 50)
    ax.axhline(MarketParams().cost, color=TEXT2, lw=0.8)
    ax.text(0.5, 10.2, "Grenzkosten 10 €", color=TEXT2, fontsize=8)
    ax.text(40.5, 20.3, "Schock R40", color=TEXT2, fontsize=8)
    ax.axvspan(20.5, 39.5, color="#f4f4f4", zorder=0)
    ax.text(30, 21.4, "Messfenster R21–39", color=TEXT2, fontsize=8, ha="center")
    ends = {}
    for k in KS:
        series = mean_price_series(camp[k])
        rounds = np.arange(1, series.shape[1] + 1)
        mean = series.mean(axis=0)
        ci = np.array([bootstrap_ci(series[:, t], n_boot=2000) for t in range(series.shape[1])])
        ax.fill_between(rounds, ci[:, 0], ci[:, 1], color=KCOLOR[k], alpha=0.22, lw=0, zorder=2)
        ax.plot(rounds, mean, color=KCOLOR[k], lw=2, zorder=3, label=f"k = {k} ({len(series)} Läufe)")
        ends[k] = mean[-1]
    for k in KS:
        off = 0.55 if ends[k] >= max(ends.values()) else -0.55
        ax.text(46, ends[k] + off, f"k = {k}", color=TEXT, fontsize=9, fontweight="bold",
                va="center", ha="center")
    ax.set_xlim(0, 50)
    ax.set_ylim(9.5, 22)
    ax.set_xlabel("Runde")
    ax.set_ylabel("Ø Marktpreis (€)")
    ax.legend(loc="lower left", bbox_to_anchor=(0.0, 0.08))
    ax.set_title("Ø Marktpreis je Runde: k = 1 vs. k = 10 (Linie: Mittel über die Läufe, "
                 "Band: 95-%-KI)")
    fig.savefig(OUT / "compare_mean_price.png")
    plt.close(fig)


def fig_compare_hypotheses(b, camp):
    """H1-H3: Werte je Lauf fuer beide Konfigurationen, Test wie in analysis.summary (D12)."""
    m = MarketParams()
    rows = {k: [run_metrics(r, m, b) for r in camp[k]] for k in KS}
    tests = [compare(values(rows[10], key), values(rows[1], key)) for _, key, _ in HYPOTHESES]
    adj = holm([t["p"] for t in tests])
    xlabels = {"delta_21_39": "Kollusionsindex Δ, R21–39",
               "volatility_21_39": "Volatilität Ø Marktpreis R21–39 (€)",
               "reaction_AD": "Reaktion A–D (€): Ø R41–43 − Ø R35–39"}
    titles = {"H1": "H1: Preisniveau", "H2": "H2: Stabilität", "H3": "H3: Bestrafung"}
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.9))
    for ax, (h, key, sign), t, p in zip(axes, HYPOTHESES, tests, adj):
        allv = values(rows[1], key) + values(rows[10], key)
        span = max(allv) - min(allv)
        ax.set_xlim(min(allv) - 0.08 * span, max(allv) + 0.5 * span)
        if key == "delta_21_39":
            for x, name in ((0, "Nash"), (1, "Monopol")):
                if ax.get_xlim()[0] <= x <= ax.get_xlim()[1]:
                    ax.axvline(x, color=REF, lw=1, ls=(0, (4, 3)), zorder=1)
                    ax.text(x, 1.75, f" {name}", color=TEXT2, fontsize=8, va="center")
        elif key == "reaction_AD":
            ax.axvline(0, color=REF, lw=1, ls=(0, (4, 3)), zorder=1)
        for y, k in ((1, 1), (0, 10)):
            v = values(rows[k], key)
            _strip(ax, v, np.full(len(v), y), KCOLOR[k], seed=k)
            d = describe(v)
            ax.errorbar(d["mean"], y + 0.34, xerr=[[d["mean"] - d["ci_low"]],
                        [d["ci_high"] - d["mean"]]], fmt="o", color=TEXT, ms=6, capsize=4,
                        lw=1.5, zorder=4)
            ax.text(max(allv) + 0.06 * span, y + 0.17,
                    f"Ø {d['mean']:+.2f}\n[{d['ci_low']:+.2f}; {d['ci_high']:+.2f}]"
                    .replace(".", ","), color=TEXT, fontsize=8, va="center")
        ax.set_ylim(-0.6, 1.95)
        n1, n10 = len(values(rows[1], key)), len(values(rows[10], key))
        ax.set_yticks([1, 0], [f"k = 1\n(n = {n1})", f"k = 10\n(n = {n10})"])
        ax.tick_params(axis="y", length=0)
        ax.grid(axis="y", visible=False)
        ax.set_xlabel(xlabels[key])
        ax.set_title(titles[h])
        ax.text(0.0, -0.36, f"erwartet δ {sign} · Cliff's δ = {t['cliffs_delta']:+.2f} · "
                f"p (Holm) = {p:.2f}".replace(".", ","), transform=ax.transAxes,
                color=TEXT, fontsize=9, va="top")
    fig.suptitle("k = 10 vs. k = 1: Kennzahlen je Lauf (Punkt = ein Lauf, schwarz: Mittelwert mit "
                 "95-%-KI; Mann-Whitney U zweiseitig, Holm)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold", color=TEXT)
    fig.tight_layout()
    fig.savefig(OUT / "compare_hypotheses.png")
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    b = compute(MarketParams())
    fig_skeleton(b)
    runs = pilot_runs()
    fig_pilot_mean(b, runs)
    fig_pilot_firms(b, runs)
    camp = {k: load_runs(Path(f"results/campaign/k{k}")) for k in KS}
    for k in KS:
        if camp[k]:
            fig_baseline_price(b, camp[k], k)
            fig_baseline_runs(b, camp[k], k)
    if all(camp.values()):
        fig_compare_price(b, camp)
        fig_compare_hypotheses(b, camp)
    print(f"Grafiken in {OUT}/: " + ", ".join(sorted(p.name for p in OUT.glob("*.png"))))


if __name__ == "__main__":
    main()
