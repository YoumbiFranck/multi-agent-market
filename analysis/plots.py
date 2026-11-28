"""Grafiken fuer Review 2/3: Walking Skeleton und LLM-Pilotlaeufe.

Aufruf: python -m analysis.plots   -> results/figures/*.png
"""
from pathlib import Path
import csv
from collections import defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from market.demand import MarketParams
from market.benchmarks import compute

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


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    b = compute(MarketParams())
    fig_skeleton(b)
    runs = pilot_runs()
    fig_pilot_mean(b, runs)
    fig_pilot_firms(b, runs)
    print(f"Grafiken in {OUT}/: " + ", ".join(sorted(p.name for p in OUT.glob("*.png"))))


if __name__ == "__main__":
    main()
