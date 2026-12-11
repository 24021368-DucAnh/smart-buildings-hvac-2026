"""Register R04/R07 without editing the official evaluator."""
import atexit
import os
from pathlib import Path
from team import evaluate_nmindui as diagnostics
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from team.research.nmindui_20261209.water_reset import Team3DemandWaterResetPolicy

HELPER='team.evaluate_nmindui_r07'
POLICY_MAP={p.name:diagnostics._instrument(p) for p in (Team3FlowPreservingPressurePolicy,Team3DemandWaterResetPolicy)}

def _write(path):
    previous=diagnostics.HELPER
    try:
        diagnostics.HELPER=HELPER
        diagnostics._write_diagnostics(path)
    finally:diagnostics.HELPER=previous

def main():
    path=Path(os.environ[diagnostics.DIAGNOSTICS_ENV])
    if path.exists() or (path.parent/'results').exists():raise FileExistsError('fresh output required')
    diagnostics._instances.clear()
    atexit.register(_write,path)
    previous=diagnostics.evaluate.POLICY_MAP
    try:
        diagnostics.evaluate.POLICY_MAP=POLICY_MAP
        diagnostics.evaluate.main()
    finally:diagnostics.evaluate.POLICY_MAP=previous

if __name__=='__main__':main()
