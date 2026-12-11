from copy import deepcopy
from unittest.mock import patch
import pytest
from team_tools.run_nmindui_r11 import valid_redispatch
from team_tools.audit_r11_pilot import reconcile_child_receipt,reconcile_summary

def counters():
    return dict(r11_flag_enabled=1,r11_group_count=3,r11_decisions=288,r11_dispatches=864,
        r11_eligible_plans=100,r11_refined_plans=20,r11_errors=0,r11_max_extra_grid_rows=1,
        r11_electric_w_before_sum=10000.,r11_electric_w_after_sum=9000.,
        r11_coil_w_before_sum=100000.,r11_coil_w_after_sum=99000.,
        r11_max_miss_increase_k=0.,r11_max_coil_increase_w=0.,
        r11_max_flow_increase_w_per_k=0.,r11_max_pressure_increase_pa=0.,trimmed_plans=100)

def test_counter_contract_and_zero_activation_semantics():
    d=counters();assert valid_redispatch(d,288)
    for key,value in [('r11_flag_enabled',0),('r11_errors',1),('r11_refined_plans',101),
        ('r11_dispatches',863),('r11_max_extra_grid_rows',2),('r11_max_coil_increase_w',1.),
        ('r11_electric_w_after_sum',10001.),('r11_coil_w_after_sum',100001.),('r11_decisions',True)]:
        x=d.copy();x[key]=value;assert not valid_redispatch(x,288),(key,value)
    d['r11_refined_plans']=0;d['r11_electric_w_after_sum']=d['r11_electric_w_before_sum']
    d['r11_coil_w_after_sum']=d['r11_coil_w_before_sum'];assert valid_redispatch(d,288)

def test_child_diagnostics_cannot_be_changed_only_in_summary():
    child=dict(status='PILOT_ARM_COMPLETE',failure=None,steps=2016,guarded_action_steps=0,
        diagnostics={'r11_refined_plans':0},wall_s=1.,process_cpu_s=.9)
    arm=deepcopy(child);reconcile_child_receipt(arm,child)
    arm['diagnostics']['r11_refined_plans']=1
    with pytest.raises(ValueError):reconcile_child_receipt(arm,child)
