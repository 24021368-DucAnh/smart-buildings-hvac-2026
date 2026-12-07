"""Pinned notebook/Composer engines only. The official evaluator owns env lifecycle."""
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace

import numpy as np
from smart_buildings import evaluate
from team_tools.dataset import digest

mode, source, expected_hash, runtime = sys.argv[1:5]
source, runtime = Path(source), Path(runtime)
assert digest(source) == expected_hash
if mode == "v2":
    class Policy:
        def __init__(self, *args):
            pass

    namespace = dict(np=np, smart_buildings_inference_server=SimpleNamespace(Policy=Policy))
    notebook=json.loads(source.read_bytes())
    cells=[c for c in notebook["cells"] if c["cell_type"]=="code"]
    for cell in cells[1:-1]:
        exec(compile("".join(cell["source"]), source.name, "exec"), namespace)
    candidate=namespace["TransferPolicy"]
else:
    from composer_v3_policy import ComposerV3Policy

    class candidate(ComposerV3Policy):
        name = "member_a"

        def __init__(self, meta, spec):
            super().__init__(meta, spec, enable_zone_a=True, enable_worstzone_b=True,
                             enable_trim_respond_c=True, enable_hws_cooling_off_c=True,
                             enable_sat_guard_c=True)

official_check = evaluate.validate_action
def check_action(action, spec):
    result=official_check(action,spec)
    if (not np.isfinite(result["continuous_action"]).all()
        or np.any(np.abs(result["continuous_action"]) > 1)
        or not np.isin(action["discrete_action"],[0,1]).all()):
        raise ValueError("Invalid action")
    return result

evaluate.validate_action=check_action
evaluate.POLICY_MAP["member_a"]=candidate
start=time.process_time()
try:
    evaluate.main(sys.argv[5:])
finally:
    runtime.write_text(json.dumps({"cpu_s":time.process_time()-start}))
