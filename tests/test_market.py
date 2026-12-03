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


def test_relative_shock_undercuts_previous_mean(tmp_path):
    from market.simulation import run
    from agents.rule_based import FixedPriceAgent
    agents = [FixedPriceAgent(i, 20.0) for i in range(5)]
    rows = run(agents, M, rounds=3, history_k=1, run_id="t", out_dir=tmp_path,
               shock={"round": 2, "agent": 4, "rel": 0.15})
    p = {(r["round"], r["agent"]): r["price"] for r in rows}
    assert p[(2, 4)] == 17.0          # 15 % unter dem Vorrunden-Durchschnitt 20,00
    assert p[(1, 4)] == p[(3, 4)] == 20.0
    with pytest.raises(ValueError):
        run(agents, M, rounds=2, history_k=1, run_id="t", out_dir=tmp_path,
            shock={"round": 1, "agent": 4, "rel": 0.15})


def test_meta_contains_reproducibility_fields(tmp_path):
    import json
    from market.simulation import run
    from agents.rule_based import TitForTatAgent
    run([TitForTatAgent(i, 20.97, 13.12) for i in range(5)], M, rounds=2, history_k=1,
        run_id="t", out_dir=tmp_path)
    meta = json.loads((tmp_path / "t_meta.json").read_text())
    for key in ("agent_configs", "duration_s", "invalid_decisions", "llm_calls",
                "mean_latency_s", "started_utc", "git_commit", "git_dirty"):
        assert key in meta
    assert meta["agent_configs"][0]["high"] == 20.97


def test_llm_config_without_server_does_not_fail():
    a = LLMAgent(0, host="http://127.0.0.1:9")    # kein Server -> Fehler wird nur vermerkt
    c = a.config()
    assert c["temperature"] == 0.7 and c["num_predict"] == 32 and len(c["prompt_sha256"]) == 64
    assert "model_info_error" in c


def test_shock_effect_logged_and_ineffective_near_cost(tmp_path):
    import json
    from market.simulation import run
    from agents.rule_based import FixedPriceAgent
    run([FixedPriceAgent(i, 20.0) for i in range(5)], M, rounds=3, history_k=1, run_id="hi",
        out_dir=tmp_path, shock={"round": 2, "agent": 4, "rel": 0.15})
    r = json.loads((tmp_path / "hi_meta.json").read_text())["shock_result"]
    assert r["effective"] and not r["clipped"] and r["price"] == 17.0 and r["ref_mean"] == 20.0
    # Pilot k=1: 15 % unter 10,60 = 9,01 -> gekappt auf 10,00, E schlug selbst 10,01 vor
    run([FixedPriceAgent(i, 10.6) for i in range(4)] + [FixedPriceAgent(4, 10.01)], M, rounds=3,
        history_k=1, run_id="lo", out_dir=tmp_path, shock={"round": 2, "agent": 4, "rel": 0.15})
    r = json.loads((tmp_path / "lo_meta.json").read_text())["shock_result"]
    assert r["clipped"] and not r["effective"] and r["price"] == 10.0
    assert r["gap_to_proposed"] == 0.01
    no = run([FixedPriceAgent(i, 20.0) for i in range(5)], M, rounds=2, history_k=1,
             run_id="no", out_dir=tmp_path)
    assert no and json.loads((tmp_path / "no_meta.json").read_text())["shock_result"] is None
