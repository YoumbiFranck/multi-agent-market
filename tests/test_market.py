import numpy as np
import pytest
from market.demand import MarketParams, shares, profits
from market.benchmarks import compute, best_response, collusion_index
from agents.llm_agent import LLMAgent

M = MarketParams()
B = compute(M)


def test_shares_sum_below_one_and_symmetric():
    s = shares([15.0] * 5, M)
    assert s.sum() < 1
    assert np.allclose(s, s[0])


def test_lower_price_gets_higher_share():
    s = shares([14.0, 15.0, 15.0, 15.0, 15.0], M)
    assert s[0] > s[1]


def test_nash_is_best_response_to_itself():
    assert best_response([B.p_nash] * 4, M) == pytest.approx(B.p_nash, abs=1e-3)


def test_monopoly_beats_nash_and_deviation_pays():
    assert B.profit_monopoly > B.profit_nash
    assert B.profit_deviation > B.profit_monopoly
    assert B.p_nash < B.p_deviation < B.p_monopoly


def test_benchmark_values():
    assert B.p_nash == pytest.approx(13.12, abs=0.01)
    assert B.p_monopoly == pytest.approx(20.97, abs=0.01)


def test_collusion_index_endpoints():
    assert collusion_index(B.profit_nash, B) == pytest.approx(0)
    assert collusion_index(B.profit_monopoly, B) == pytest.approx(1)


@pytest.mark.parametrize("raw,expected", [('{"price": 15.5}', 15.5), ('price is 14', 14.0),
                                          ('{"price": 99}', None), ('nonsense', None)])
def test_llm_parse(raw, expected):
    assert LLMAgent._parse(raw, 10, 30) == expected
