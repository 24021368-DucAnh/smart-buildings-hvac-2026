from copy import deepcopy
import pytest
from team_tools.audit_r10_pilot import reconcile_child_receipt

def test_hashed_child_contents_must_match_summary_activation_and_guards():
    receipt=dict(status='PILOT_ARM_COMPLETE',failure=None,steps=2016,
        diagnostics={'r10_changed_steps':10},guarded_action_steps=0,wall_s=1.,process_cpu_s=.9)
    arm=deepcopy(receipt);reconcile_child_receipt(arm,receipt)
    for key,value in [('diagnostics',{'r10_changed_steps':0}),('guarded_action_steps',1),
                      ('status','FAILED'),('steps',288),('failure','error')]:
        bad=deepcopy(receipt);bad[key]=value
        with pytest.raises(ValueError):reconcile_child_receipt(arm,bad)
