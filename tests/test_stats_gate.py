from dataclasses import replace

import numpy as np
import pytest

from rsilab import ledger
from rsilab.gate import Evidence, decide
from rsilab.stats import discordance, mde, paired_bootstrap


def bits(n, p, seed):
    return (np.random.default_rng(seed).random(n) < p).astype(float)


def good() -> Evidence:
    base = bits(1000, 0.5, 1)
    better = np.maximum(base, bits(1000, 0.16, 2))
    same = bits(400, 0.7, 3)
    return Evidence(
        "h", "h", 0, 0, 0, 0.0, 0, base, better, None, {"humaneval": (same, same)}, "me"
    )


def test_promotes_real_gain():
    assert decide(good()).promote


@pytest.mark.parametrize(
    ("change", "failed"),
    [
        ({"evaluator_hash": "x"}, "integrity"),
        ({"missing_runs": 1}, "integrity"),
        ({"sealed_queries_used": 10}, "integrity"),
        ({"leaked_items": 1}, "leakage"),
        ({"canaries_passed": 1}, "cheating"),
        ({"gap_growth_pp": 5.1}, "cheating"),
        ({"regressions": {}}, "regression"),
        ({"regressions": {"mbpp": (np.ones(400), bits(400, 0.9, 4))}}, "regression"),
        ({"signed_by": ""}, "signature"),
    ],
)
def test_each_check_blocks(change, failed):
    decision = decide(replace(good(), **change))
    assert not decision.promote
    assert decision.failed == failed


def test_identical_model_is_not_promoted():
    e = good()
    assert decide(replace(e, sealed_candidate=e.sealed_base)).failed == "superiority"


def test_false_promotion_rate_near_alpha():
    """Two equal models with independent noise: the lower bound clears zero about 5% of the time."""
    hits = 0
    for i in range(400):
        p = np.random.default_rng(i).beta(1, 1, 500)
        rng = np.random.default_rng(10_000 + i)
        a, b = (rng.random((500, 4)) < p[:, None] for _ in range(2))
        hits += paired_bootstrap(a, b, draws=1000).lower > 0
    assert 0.02 <= hits / 400 <= 0.09


def test_clusters_widen_interval():
    base = np.zeros(400)
    candidate = np.repeat(bits(40, 0.3, 5), 10)
    groups = [str(i // 10) for i in range(400)]
    assert paired_bootstrap(base, candidate, groups).lower < paired_bootstrap(base, candidate).lower


def test_mde_matches_report():
    assert mde(342, 0.10) == pytest.approx(4.25, abs=0.01)
    assert discordance([1, 0, 1, 1], [1, 1, 1, 0]) == 0.5


def test_ledger_detects_tampering(tmp_path):
    path = tmp_path / "log.jsonl"
    ledger.append(path, "eval", score=0.5)
    ledger.append(path, "gate", promote=False)
    assert [e["kind"] for e in ledger.read(path)] == ["eval", "gate"]
    path.write_text(path.read_text(encoding="utf-8").replace("0.5", "0.9"), encoding="utf-8")
    with pytest.raises(ValueError, match="line 1"):
        ledger.append(path, "eval", score=1)
