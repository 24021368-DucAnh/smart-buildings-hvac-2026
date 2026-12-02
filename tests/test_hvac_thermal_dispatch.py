import numpy as np
import pytest

from team_tools.hvac_thermal_dispatch import plan_air_handler


def test_idle_has_no_plant_request():
    plan = plan_air_handler([294, 297], [0, 0], [1, 1], 280)
    assert not plan.run
    assert not plan.reheat.any()
    assert not plan.delivered_kw.any()


def test_shared_air_can_cool_one_room_and_heat_the_other():
    plan = plan_air_handler([298, 292], [-2, 2], [1.2, 1.2], 292)
    assert plan.run
    assert 200 <= plan.pressure_pa <= 2000
    assert 285 <= plan.supply_setpoint_k <= 305
    assert plan.delivered_kw == pytest.approx([-2, 2], abs=.15)
    assert plan.reheat[0] == 0 < plan.reheat[1]
    assert np.all((plan.damper >= 0.1) & (plan.damper <= 1))


def test_infeasible_cooling_never_reports_heat_as_cooling():
    plan = plan_air_handler([286], [-50], [.2], 315)
    assert plan.delivered_kw[0] > -1
    assert plan.reheat[0] == 0
