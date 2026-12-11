"""R10 startup target identity and calibration-domain checks."""

import json

import numpy as np

from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from team.research.nmindui_20261209.startup_margin import Team3StartupMarginPolicy
from team_tools import build_r04_milestone as builder
from test_nmindui_pressure_trim import _layout


def test_startup_keeps_r04_targets_even_with_learned_asymmetric_quantiles():
    meta, obs, _ = _layout([[1, 2, 3]])
    base, candidate = Team3FlowPreservingPressurePolicy(meta), Team3StartupMarginPolicy(meta)
    candidate.margin_sample_counts[:] = 100
    candidate.margin_quantiles[0] = .01
    candidate.margin_quantiles[1] = .3
    temperature = np.full(3, 294.)
    a = base._targets(obs, temperature, 6.5, 0)
    b = candidate._targets(obs, temperature, 6.5, 0)
    np.testing.assert_array_equal(a[0], b[0])
    np.testing.assert_array_equal(a[1], b[1])
    assert a[2:] == b[2:]
    assert candidate.margin_used_steps == 0
    low, high, _, _ = candidate._targets(obs, temperature, 7.1, 0)
    np.testing.assert_allclose(low, candidate.comfort[0] + .07)
    np.testing.assert_allclose(high, candidate.comfort[1] - .36)
    assert candidate.margin_used_steps == 1


def test_calibration_excludes_startup_forecasts_with_fallback_clock():
    meta, obs, _ = _layout([[1, 2, 3]])
    candidate = Team3StartupMarginPolicy(meta)
    candidate.get_action(obs)
    assert not candidate.margin_forecasts[-1][2].any()
    candidate.k = 13
    candidate.get_action(obs)
    assert candidate.margin_forecasts[-1][2].all()
    assert candidate.stats.get("guarded_steps", 0) == 0


def test_r10_embedded_policy_matches_local_through_startup(tmp_path):
    manifest = builder.build(tmp_path / "package", policy="r10")
    notebook = json.loads((tmp_path / "package" / manifest["notebook"]).read_bytes())
    scope = {}
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code" and cell["id"] not in ("bootstrap", "official-server"):
            exec(compile("".join(cell["source"]), cell["id"], "exec"), scope)
    meta, obs, _ = _layout([[1, 2, 3]])
    local, embedded = Team3StartupMarginPolicy(meta), scope["Team3StartupMarginPolicy"](meta)
    for _ in range(76):
        a, b = local.get_action(obs), embedded.get_action(obs)
        for key in a:
            np.testing.assert_array_equal(a[key], b[key])
    assert local.margin_used_steps > 0
    assert manifest["selected_policy"] == "Team3StartupMarginPolicy"
