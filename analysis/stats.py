"""Statistik nach D12: Bootstrap-KI je Konfiguration, Mann-Whitney U, Cliff's delta, Holm."""
import numpy as np
from scipy.stats import mannwhitneyu

N_BOOT = 10_000
BOOT_SEED = 12345


def bootstrap_ci(x, stat=np.mean, n_boot: int = N_BOOT, level: float = 0.95,
                 seed: int = BOOT_SEED) -> tuple[float, float]:
    """Perzentil-Bootstrap ueber die Laeufe."""
    x = np.asarray(x, dtype=float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(x), size=(n_boot, len(x)))
    boot = stat(x[idx], axis=1)
    lo, hi = np.percentile(boot, [(1 - level) / 2 * 100, (1 + level) / 2 * 100])
    return float(lo), float(hi)


def describe(x) -> dict:
    x = np.asarray([v for v in x if v is not None and not np.isnan(v)], dtype=float)
    if len(x) == 0:
        return {"n": 0}
    lo, hi = bootstrap_ci(x) if len(x) > 1 else (np.nan, np.nan)
    return {"n": len(x), "mean": float(x.mean()), "sd": float(x.std(ddof=1)) if len(x) > 1 else np.nan,
            "median": float(np.median(x)), "min": float(x.min()), "max": float(x.max()),
            "ci_low": lo, "ci_high": hi}


def cliffs_delta(a, b) -> float:
    """P(A > B) - P(A < B); -1 .. 1."""
    a, b = np.asarray(a, dtype=float)[:, None], np.asarray(b, dtype=float)[None, :]
    return float((a > b).mean() - (a < b).mean())


def compare(a, b, alternative: str = "two-sided") -> dict:
    """Vergleich zweier Konfigurationen (z. B. k = 10 vs. k = 1)."""
    res = mannwhitneyu(a, b, alternative=alternative)
    return {"U": float(res.statistic), "p": float(res.pvalue), "cliffs_delta": cliffs_delta(a, b),
            "n_a": len(a), "n_b": len(b)}


def holm(pvalues: list[float]) -> list[float]:
    """Holm-Bonferroni-adjustierte p-Werte (monoton, max. 1)."""
    p = np.asarray(pvalues, dtype=float)
    order = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (m - rank) * p[i])
        adj[i] = min(1.0, running)
    return adj.tolist()
