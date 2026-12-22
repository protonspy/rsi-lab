import json
from argparse import Namespace

import pytest

from rsilab import ledger, loop


@pytest.fixture
def lab(tmp_path, monkeypatch):
    monkeypatch.setattr(loop, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(loop, "LEDGER", tmp_path / "runs" / "ledger.jsonl")
    calls = []

    def fake(module, log, *arguments):
        options = [str(a) for a in arguments]
        calls.append((module, options))
        if module in ("generate", "evolve"):
            outs = options[options.index("--out") + 1 : options.index("--n")]
            for out in map(loop.Path, outs):
                out.parent.mkdir(parents=True, exist_ok=True)
                out.touch()
                out.with_suffix(".stats.json").touch()
        elif module == "evaluate":
            samples = loop.Path(options[-1])
            samples.with_suffix(".scores.jsonl").write_text('{"id": "a", "passed": [1, 0]}\n')
            samples.with_suffix(".summary.json").touch()
        elif module == "select":
            loop.Path(options[options.index("--out") + 1]).write_text('{"x": 1}\n')
        elif module == "train_sft":
            out = loop.Path(options[options.index("--out") + 1])
            out.mkdir()
            data = loop.Path(options[options.index("--data") + 1])
            (out / "stats.json").write_text(json.dumps({"examples": len(data.open().readlines())}))

    return calls, fake


def settings(**change):
    base = dict(name="t", arm="tests", rounds=2, per_round=10, per_problem=4, n=8, temperature=0.8,
                seed=0, skip=0, epochs=1.0, lr=1e-4, model="m", domain="code",
                extra_data=[], start_adapter=None, generations=1, batch=4,
                chain=False, frozen_generator=False)  # fmt: skip
    return Namespace(**{**base, **change})


def options_of(calls, module):
    return [o for m, o in calls if m == module]


def test_rounds_use_new_problems_the_new_adapter_and_all_data(lab):
    calls, fake = lab
    loop.run_loop(settings(), fake)
    first, _, second, _ = options_of(calls, "generate")
    assert first[first.index("--skip") + 1] == "0"
    assert "--adapter" not in first
    assert second[second.index("--skip") + 1] == "10"
    assert second[second.index("--adapter") + 1].endswith("adapter")
    assert [e["examples"] for e in ledger.read(loop.LEDGER)] == [1, 2]


def test_never_touches_the_sealed_set(lab):
    calls, fake = lab
    loop.run_loop(settings(), fake)
    assert not any(o.endswith("ace_sealed.jsonl") for _, options in calls for o in options)


def test_resumes_without_repeating_work(lab):
    calls, fake = lab
    loop.run_loop(settings(rounds=1), fake)
    before = len(calls)
    loop.run_loop(settings(rounds=1), fake)
    assert len(calls) == before
    with pytest.raises(SystemExit):
        loop.run_loop(settings(arm="random"), fake)


def test_frozen_generator_and_chain(lab):
    calls, fake = lab
    loop.run_loop(settings(name="f", frozen_generator=True), fake)
    assert "--adapter" not in options_of(calls, "generate")[2]
    loop.run_loop(settings(name="c", chain=True), fake)
    assert "--resume-adapter" in options_of(calls, "train_sft")[-1]


def test_evolution_keeps_the_sample_budget(lab):
    calls, fake = lab
    loop.run_loop(settings(name="e", generations=4), fake)
    first = options_of(calls, "evolve")[0]
    assert first[first.index("--n") + 1] == "2"
    assert first[first.index("--generations") + 1] == "4"
    assert len(options_of(calls, "evolve")) == 2


def test_start_adapter_samples_the_first_round(lab, tmp_path):
    calls, fake = lab
    loop.run_loop(settings(name="s", rounds=1, start_adapter=tmp_path / "old"), fake)
    first = options_of(calls, "generate")[0]
    assert first[first.index("--adapter") + 1].endswith("old")
    assert "--resume-adapter" not in options_of(calls, "train_sft")[0]
