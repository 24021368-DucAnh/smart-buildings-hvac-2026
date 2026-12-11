"""Register R04/R18 without editing official evaluator or R08."""
import atexit
import os
from pathlib import Path
from team import evaluate_nmindui as diagnostics
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from team.research.nmindui_20261209.occupancy_rearm import Team3OccupancyRearmPolicy

HELPER='team.evaluate_nmindui_r18'
POLICY_MAP={p.name:diagnostics._instrument(p) for p in (Team3FlowPreservingPressurePolicy,Team3OccupancyRearmPolicy)}

def _write(path):
    old=diagnostics.HELPER
    try:
        diagnostics.HELPER=HELPER;diagnostics._write_diagnostics(path)
    finally:diagnostics.HELPER=old

def main():
    path=Path(os.environ[diagnostics.DIAGNOSTICS_ENV])
    if path.exists() or (path.parent/'results').exists():raise FileExistsError('fresh output required')
    diagnostics._instances.clear();atexit.register(_write,path)
    old=diagnostics.evaluate.POLICY_MAP
    try:
        diagnostics.evaluate.POLICY_MAP=POLICY_MAP;diagnostics.evaluate.main()
    finally:diagnostics.evaluate.POLICY_MAP=old

if __name__=='__main__':main()
