import json, sys, time
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from smart_buildings import evaluate
from team_tools.dataset import digest

nb, checksum, runtime = map(Path, sys.argv[1:4])
assert digest(nb) == str(checksum)
doc=json.loads(nb.read_bytes())
class Policy:
    def __init__(self,*args):
        pass
scope=dict(np=np, smart_buildings_inference_server=SimpleNamespace(Policy=Policy))
cells=[c for c in doc["cells"] if c["cell_type"]=="code"]
for c in cells[1:-1]:
    exec(compile("".join(c["source"]),nb.name,"exec"),scope)
evaluate.POLICY_MAP["member_a"]=scope["TransferPolicy"]
started=time.process_time()
try:
    evaluate.main(sys.argv[4:])
finally:
    runtime.write_text(json.dumps({"cpu_s":time.process_time()-started}))
