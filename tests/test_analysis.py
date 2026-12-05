import numpy as np
import pytest
from pathlib import Path
from market.demand import MarketParams, profits
from market.benchmarks import compute
from analysis.metrics import Run, run_metrics, load_run, consumer_surplus
from analysis.stats import bootstrap_ci, cliffs_delta, holm, compare

M = MarketParams()
B = compute(M)


def const_run(p, T=50, meta=None):
    return Run("t", 1, 1, np.full((T, 5), p), meta or {})


def test_benchmark_runs_give_delta_0_and_1_and_no_volatility():
    nash, mono = run_metrics(const_run(B.p_nash), M, B), run_metrics(const_run(B.p_monopoly), M, B)
    assert nash["delta_21_39"] == pytest.approx(0, abs=1e-9)
    assert mono["delta_21_39"] == pytest.approx(1, abs=1e-9)
    for key in ("volatility_21_39", "dispersion_21_39", "reaction_AD"):
        assert nash[key] == pytest.approx(0, abs=1e-9)


def test_windows_use_the_right_rounds():
    p = np.full((50, 5), 15.0)
    p[20:39] = 12.0                     # Runden 21-39
    p[40:43, :4] = 11.0                 # Runden 41-43, A-D
    m = run_metrics(Run("t", 1, 1, p, {}), M, B)
    assert m["mean_price_21_39"] == pytest.approx(12.0)
    assert m["reaction_AD"] == pytest.approx(-1.0)
    assert m["mean_price_1_20"] == pytest.approx(15.0)


def test_consumer_surplus_falls_with_price_and_welfare_identity():
    assert consumer_surplus([12] * 5, M) > consumer_surplus([15] * 5, M) > 0
    m = run_metrics(const_run(15.0), M, B)
    assert m["welfare_21_39"] == pytest.approx(m["consumer_surplus_21_39"] +
                                               profits([15.0] * 5, M).sum())


@pytest.mark.parametrize("k,delta,vol", [(1, -0.39, 0.48), (10, -0.38, 1.10)])
def test_reproduces_pilot_numbers_from_logged_prices(k, delta, vol):
    path = Path(f"results/pilot/pilot_llama3.1-8b_k{k}_r50_s1_rounds.csv")
    run = load_run(path)
    m = run_metrics(run, M, B)
    assert m["delta_21_39"] == pytest.approx(delta, abs=0.006)
    assert m["volatility_21_39"] == pytest.approx(vol, abs=0.006)
    import csv                          # Gegenprobe: neu berechnete Gewinne = geloggte Gewinne
    logged = sum(float(r["profit"]) for r in csv.DictReader(open(path)))
    assert sum(profits(row, M).sum() for row in run.prices) == pytest.approx(logged, rel=1e-6)


def test_stats_helpers():
    assert cliffs_delta([3, 4, 5], [0, 1, 2]) == 1 and cliffs_delta([1, 2], [1, 2]) == 0
    assert holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    lo, hi = bootstrap_ci(np.arange(30.0))
    assert lo < 14.5 < hi and bootstrap_ci(np.arange(30.0)) == (lo, hi)   # reproduzierbar
    assert compare([5, 6, 7, 8], [1, 2, 3, 4])["cliffs_delta"] == 1
