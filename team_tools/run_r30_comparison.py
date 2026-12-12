"""R30 ablation on the full five-case roster. Team 3, AI-assisted."""
from contextlib import contextmanager

from team_tools import run_r27_comparison as engine

core = engine.core
R04, R20 = engine.R04, engine.R20
R26C = "team3_recovery_mpc_r26"
R28C = "team3_service_cycle_r28c"
R30 = "team3_heated_release_r30"
POLICIES = (R04, R20, R26C, R28C, R30)


@contextmanager
def configured():
    with engine.configured():
        core.POLICIES = POLICIES
        core.CANDIDATE = R30
        core.BASELINE = R28C
        core.HELPER = "team.evaluate_nmindui_r30"
        core.BOOTSTRAP = engine.pair.BOOTSTRAP.replace(engine.pair.HELPER, core.HELPER)
        core.EXTRA_SOURCE += ("team/evaluate_nmindui_r30.py", "team_tools/run_r30_comparison.py")
        yield


def jobs(stage):
    # Put larger scenarios first. Isolate the registry for each B02 invocation.
    order = (1, 3, 2, 0, 4)
    return [core.Job(stage / f'arm-{i}-{j}' / f'{stage.name}-{i}{j}',
                     core.ROSTER[i], policy, core.FULL_STEPS)
            for i in order for j, policy in enumerate(POLICIES)]


def contrast(rows, baseline):
    def mean(policy):
        return sum(rows[case, policy]['loss'] for case in core.ROSTER) / len(core.ROSTER)
    gain = (mean(baseline) - mean(R30)) / mean(baseline)
    deltas = {}
    for case in core.ROSTER:
        base, test = rows[case, baseline], rows[case, R30]
        deltas[case] = {k: test[k] - base[k] for k in
                        ('loss', 'weighted_comfort_loss', 'weighted_cost_loss', 'weighted_carbon_loss')}
        deltas[case]['relative_gain'] = (base['loss'] - test['loss']) / base['loss']
    gates = dict(mean_gain=gain >= .001,
                 loss=all(d['loss'] <= 1e-7 for d in deltas.values()),
                 comfort=all(d['weighted_comfort_loss'] <= 1e-6 for d in deltas.values()),
                 activation=any(rows[k, R30]['diagnostics']['protected_zone_steps'] > 0 for k in core.ROSTER))
    return dict(baseline=baseline, relative_gain=gain, delta=deltas, gates=gates)


def verify(stage, frozen, pins):
    tasks = jobs(stage)
    core._require(len(tasks) == len(pins) == 25, 'expected twenty-five arms')
    frozen.verify()
    rows = {}
    for job in tasks:
        _, row = core._verified_arm(job, frozen, previous=pins[job.directory.name])
        rows[job.scenario, job.policy] = row
    assembly = core.assemble([job.directory for job in tasks], frozen.pairs, POLICIES,
                             frozen.manifest_sha, frozen.sha, core.SUITE, frozen.canonical_configs)
    frozen.verify()
    for job in tasks:
        core._require(core._artifact_pins(job) == pins[job.directory.name], 'changed artifact')
    contrasts = [contrast(rows, b) for b in POLICIES[:-1]]
    return dict(status=assembly['status'], source_sha=frozen.sha, steps=core.FULL_STEPS,
                suite=core.SUITE, manifest_sha256=frozen.manifest_sha,
                recommendation=decision(contrasts),
                means={p: assembly['policies'][p]['mean_loss'] for p in POLICIES},
                contrasts=contrasts, pins=pins,
                metrics={s: {p: rows[s, p] for p in POLICIES} for s in core.ROSTER})



def decision(contrasts):
    # Require gain vs project and public controls. For direct parents require
    # non-regression, since the new protection need not activate in every case.
    core._require([c["baseline"] for c in contrasts] == list(POLICIES[:-1]), "wrong contrasts")
    for c in contrasts:
        if not all(v for k, v in c["gates"].items()
                   if k != "mean_gain" or c["baseline"] in (R04, R20)):
            return "KEEP_R04"
        if c["relative_gain"] < 0:
            return "KEEP_R04"
    return "ELIGIBLE_FOR_REVIEW"


if __name__ == "__main__":
    engine.execute(configured, jobs, verify, __doc__)
