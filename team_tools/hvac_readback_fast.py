"""Compiled backend for the DEV readback controller."""

from team_tools.hvac_adaptive_readback import DispatchTuning, ReadbackDispatchPolicy
from team_tools.hvac_dispatch_kernel import fast_plan_ahu
from team_tools.hvac_response_kernel import FastLagResponse


class FastReadbackPolicy(ReadbackDispatchPolicy):
    def __init__(self, meta, spec, *, tuning=DispatchTuning()):
        super().__init__(meta, spec, tuning=tuning, planner=fast_plan_ahu,
                         model_factory=FastLagResponse)
