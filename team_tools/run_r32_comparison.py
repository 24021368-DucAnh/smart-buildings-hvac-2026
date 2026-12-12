"""R32 factorial directional reserve screen vs R30 on DEV-SMALL. AI-assisted."""
from contextlib import contextmanager

from team_tools import run_r27_comparison as engine

core = engine.core
R30 = "team3_heated_release_r30"
R31 = "team3_directional_reserve_r31"
R32 = "team3_relax_only_r32"
R32T = "team3_tighten_only_r32t"
POLICIES = (R30, R31, R32, R32T)


@contextmanager
def configured():
    with engine.configured():
        core.POLICIES = POLICIES
        core.BASELINE, core.CANDIDATE = R30, R32
        core.HELPER = "team.evaluate_nmindui_r32"
        core.BOOTSTRAP = engine.pair.BOOTSTRAP.replace(engine.pair.HELPER, core.HELPER)
        core.EXTRA_SOURCE += ("team/evaluate_nmindui_r32.py", "team_tools/run_r32_comparison.py")
        yield


def jobs(stage):
    return [core.Job(stage / f'arm-{i}-{j}' / f'{stage.name}-{i}{j}',
                     core.ROSTER[i], policy, core.FULL_STEPS)
            for i in (1, 2, 3, 0, 4) for j, policy in enumerate(POLICIES)]


def compare(rows):
    fields = ("loss", "weighted_comfort_loss", "weighted_cost_loss", "weighted_carbon_loss")
    means = {p: sum(rows[s][p]["loss"] for s in core.ROSTER)/len(core.ROSTER) for p in POLICIES}
    contrasts = {}
    for p, active, suppressed in ((R32, "reserve_relaxed", "reserve_tightened"),
                                  (R32T, "reserve_tightened", "reserve_relaxed")):
        delta = {s: {k: rows[s][p][k]-rows[s][R30][k] for k in fields} for s in core.ROSTER}
        gain = 1 - means[p]/means[R30]
        gates = dict(mean_gain=gain >= .001,
                     loss=all(d["loss"] <= 1e-7 for d in delta.values()),
                     comfort=all(d["weighted_comfort_loss"] <= 1e-6 for d in delta.values()),
                     active=any(rows[s][p]["diagnostics"][active] > 0 for s in core.ROSTER),
                     isolated=all(rows[s][p]["diagnostics"][suppressed] == 0 for s in core.ROSTER))
        contrasts[p] = dict(relative_gain=gain, delta=delta, gates=gates)
    interaction = {s: {k: m[R31][k]-m[R32][k]-m[R32T][k]+m[R30][k] for k in fields}
                   for s, m in rows.items()}
    review = [p for p, c in contrasts.items() if all(c["gates"].values())]
    return dict(means=means, contrasts=contrasts, interaction=interaction, review=review,
                recommendation="REVIEW_VS_R04_R20" if review else "KEEP_R04")


def verify(stage, frozen, pins):
    tasks = jobs(stage)
    core._require(len(tasks) == len(pins) == 20, "expected twenty arms")
    frozen.verify()
    rows = {s: {} for s in core.ROSTER}
    for job in tasks:
        _, row = core._verified_arm(job, frozen, previous=pins[job.directory.name])
        rows[job.scenario][job.policy] = row
    assembly = core.assemble([job.directory for job in tasks], frozen.pairs, POLICIES,
                             frozen.manifest_sha, frozen.sha, core.SUITE, frozen.canonical_configs)
    frozen.verify()
    for job in tasks:
        core._require(core._artifact_pins(job) == pins[job.directory.name], "changed artifact")
    return dict(status=assembly["status"], source_sha=frozen.sha, steps=core.FULL_STEPS,
                suite=core.SUITE, manifest_sha256=frozen.manifest_sha, pins=pins,
                metrics=rows, **compare(rows))


if __name__ == "__main__":
    engine.execute(configured, jobs, verify, __doc__)
