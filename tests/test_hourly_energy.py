"""Public reward-ratio checks and R17 lifecycle/notebook regressions."""

import json
import math
import numpy as np
import pandas as pd
import pytest

from smart_buildings.smart_control.reward.electricity_energy_cost import ElectricityEnergyCost
from smart_buildings.smart_control.reward.natural_gas_energy_cost import NaturalGasEnergyCost
from smart_buildings.smart_control.utils.conversion_utils import is_work_day
from team.research.nmindui_20261209.hourly_energy import Team3HourlyEnergyPolicy, gas_equivalent_electric_weight
from team.research.nmindui_20261209.recovered_pulse import Team3RecoveredPulsePolicy
from team_tools import build_r04_milestone as builder
from test_nmindui_pressure_trim import _layout
from test_recovered_pulse import _same_action, _same_model


def _clock_layout():
    meta, obs, _ = _layout([[1, 2, 3]], different_normalizers=True)
    meta["observation_field_names"] += ["hod_sin_000", "hod_cos_000", "dow_sin_000", "dow_cos_000"]
    return meta, np.r_[obs, 0., 1., 0., 1.]


def test_ratio_matches_real_public_cost_carbon_models_with_mean_month_price():
    electricity, gas = ElectricityEnergyCost(), NaturalGasEnergyCost()
    for day in (0, 5):
        for hour in range(24):
            dates = []
            for month in range(1, 13):
                date = pd.Timestamp(2023, month, 1, hour)
                date += pd.Timedelta(days=(day-date.dayofweek) % 7)
                while day < 5 and not is_work_day(date):
                    date += pd.Timedelta(days=7)
                dates.append(date)
            end = [date + pd.Timedelta(seconds=300) for date in dates]
            gas_cost = np.mean([gas.cost(a,b,1.) for a,b in zip(dates,end)])
            gas_carbon = gas.carbon(dates[0],end[0],1.)
            electric_cost = electricity.cost(dates[0],end[0],1.)
            electric_carbon = electricity.carbon(dates[0],end[0],1.)
            cost_scale = 80000.*electric_cost + 205000.*gas_cost
            carbon_scale = 80000.*electric_carbon + 205000.*gas_carbon
            expected = (electric_cost/cost_scale + electric_carbon/carbon_scale) / (gas_cost/cost_scale + gas_carbon/carbon_scale)
            assert gas_equivalent_electric_weight(hour,day) == pytest.approx(expected,rel=1e-12)
    assert gas_equivalent_electric_weight(12,0) > gas_equivalent_electric_weight(12,5)
    for args in ((float("nan"),0),(-1.,0),(24.,0),(1.,7),(1.,None)):
        with pytest.raises(ValueError): gas_equivalent_electric_weight(*args)


def test_disabled_or_missing_clock_matches_r15_over_resets():
    for clock in (False, True):
        if clock: meta, obs = _clock_layout()
        else: meta, obs, _ = _layout([[1,2,3]])
        base = Team3RecoveredPulsePolicy(meta)
        candidate = Team3HourlyEnergyPolicy(meta,hourly_energy_enabled=not clock)
        for _ in range(2):
            base.reset(); candidate.reset()
            for step in range(32):
                obs[base.temp_col] = 289.+step*.1
                _same_action(base.get_action(obs),candidate.get_action(obs))
                _same_model(base,candidate)
            assert candidate.hourly_energy_changed_steps == 0
            assert candidate.hourly_energy_min_weight is None


def test_scoped_weight_observes_once_and_restores_on_failure(monkeypatch):
    meta, obs = _clock_layout()
    policy = Team3HourlyEnergyPolicy(meta)
    observe = policy._observe
    calls = []
    def counted(reading):
        calls.append(1)
        return observe(reading)
    monkeypatch.setattr(policy,"_observe",counted)
    policy.get_action(obs)
    assert len(calls) == 1 and policy.k == 1
    assert policy.ELECTRIC_WEIGHT == 1.9
    assert policy.hourly_energy_changed_steps == 1
    expected = gas_equivalent_electric_weight(0.,0)
    assert policy.hourly_energy_min_weight == pytest.approx(expected)
    def fail(self, reading):
        assert self.ELECTRIC_WEIGHT == pytest.approx(expected)
        raise RuntimeError("injected")
    monkeypatch.setattr(Team3RecoveredPulsePolicy,"_decide",fail)
    with pytest.raises(RuntimeError,match="injected"): policy._decide(obs)
    assert policy.ELECTRIC_WEIGHT == 1.9


def test_embedded_local_equality_and_runner_registration(tmp_path):
    manifest = builder.build(tmp_path/"m31",policy="r17")
    notebook = json.loads((tmp_path/"m31"/manifest["notebook"]).read_text())
    scope = {}
    for cell in notebook["cells"]:
        if cell["cell_type"]=="code" and cell["id"] not in ("bootstrap","official-server"):
            exec(compile("".join(cell["source"]),cell["id"],"exec"),scope)
    meta, obs = _clock_layout()
    local, embedded = Team3HourlyEnergyPolicy(meta),scope["Team3HourlyEnergyPolicy"](meta)
    for step in range(48):
        hour=step*.5
        obs[-4:-2] = [math.sin(hour*math.pi/12.),math.cos(hour*math.pi/12.)]
        obs[local.temp_col] = 289.+step*.05
        _same_action(local.get_action(obs),embedded.get_action(obs))
        _same_model(local,embedded)
    assert local.hourly_energy_changed_steps == embedded.hourly_energy_changed_steps == 48
    assert manifest["dev_small_reference"] == {"status":"NOT_RUN","comparison":"R15/R17"}
    from team_tools import run_nmindui_r17 as runner
    previous=runner.core.BASELINE
    with runner.configured_core():
        assert runner.core.BASELINE == "team3_recovered_pulse_r15"
        assert runner.core.CANDIDATE == local.name
        assert runner.core.HELPER == "team.evaluate_nmindui_r17"
    assert runner.core.BASELINE == previous


def test_real_float32_clock_selects_current_hour_at_boundaries():
    from smart_buildings.smart_control.utils import conversion_utils, regression_building_utils
    meta, obs = _clock_layout()
    policy = Team3HourlyEnergyPolicy(meta)
    for day in range(7):
        for hour in range(24):
            for offset in (-5, 0, 5):
                date = pd.Timestamp("2023-01-02") + pd.Timedelta(days=day,hours=hour,minutes=offset)
                for label, interval in (("hod",conversion_utils.TimeIntervalEnum.HOUR_OF_DAY),
                                        ("dow",conversion_utils.TimeIntervalEnum.DAY_OF_WEEK)):
                    phase=conversion_utils.get_radian_time(date,interval)
                    for key,value in regression_building_utils.expand_time_features(1,phase,label).items():
                        obs[policy.col[f"{key[0]}_{key[1]}"]] = np.float32(value)
                decoded_hour, decoded_day = policy._clock(obs)
                assert gas_equivalent_electric_weight(decoded_hour,decoded_day) == pytest.approx(
                    gas_equivalent_electric_weight(float(date.hour),date.dayofweek),rel=1e-12)
    assert gas_equivalent_electric_weight(16.9999,0) == gas_equivalent_electric_weight(16.,0)
    assert gas_equivalent_electric_weight(17.0001,0) == gas_equivalent_electric_weight(17.,0)


def test_missing_clock_diagnostics_pass_the_actual_runner_validator(tmp_path,monkeypatch):
    from types import SimpleNamespace
    from team_tools import run_nmindui_r17 as runner
    from team import evaluate_nmindui as diagnostics
    meta, obs, _ = _layout([[1,2,3]])
    policy = Team3HourlyEnergyPolicy(meta)
    policy.get_action(obs)
    from team import evaluate_nmindui_r17 as producer
    monkeypatch.setattr(diagnostics,"_instances",[policy])
    target=tmp_path/"diagnostics.json"
    producer._write_diagnostics(target)
    payload=json.loads(target.read_text())
    with runner.configured_core():
        runner.core._diagnostics(payload,SimpleNamespace(policy=policy.name,steps=1),{})
    assert policy.ELECTRIC_WEIGHT == 1.9
    assert policy.hourly_energy_changed_steps == 0
