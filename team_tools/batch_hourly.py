"""Run independent episodes with one numerical thread per process."""
import subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
script=Path(__file__).with_name('measure_hourly.py')
root=script.parents[1]/'artifacts'/'hourly'
root.mkdir(parents=True,exist_ok=True)
tag, steps, workers, *jobs=sys.argv[1:]
assert tag.isidentifier() and 1<=int(workers)<=4
def launch(job):
    arm,idx=job.split('-')
    assert arm in ('M46','R38','HOLD') and idx in '0123456' and len(idx)==1
    with (root/f'{tag}-{job}.log').open('x') as log:
        result=subprocess.run([sys.executable,'-B','-u',str(script),tag,arm,idx,steps],
                              stdout=log,stderr=subprocess.STDOUT,timeout=2400)
        print(job, result.returncode, flush=True)
        return result.returncode
with ThreadPoolExecutor(int(workers)) as pool:
    codes=list(pool.map(launch,jobs))
sys.exit(int(any(codes)))
