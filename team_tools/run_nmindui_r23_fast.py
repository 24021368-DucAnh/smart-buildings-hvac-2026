"""Source-frozen R04/accelerated R23 comparison, original R23 checked lockstep."""
from contextlib import contextmanager
from functools import partial

from team_tools import run_nmindui_pressure as core
from team_tools.run_nmindui_r23 import _report as r23_report

BASELINE = 'team3_flow_pressure_r04'
CANDIDATE = 'team3_expected_regret_fast_r23'
POLICIES = (BASELINE, CANDIDATE)
HELPER = 'team.evaluate_nmindui_r23_fast'
BOOTSTRAP = core.rb.EVALUATOR_BOOTSTRAP.replace(
    "runpy.run_module('smart_buildings.evaluate', run_name='__main__')",
    f"runpy.run_module('{HELPER}', run_name='__main__')",
)
EXTRA_SOURCE = ('team/evaluate_nmindui_r23_fast.py', 'team_tools/run_nmindui_r23_fast.py',
                'team_tools/run_nmindui_r23.py')


def _report(parent, driver, complete, selected, assembled):
    report = r23_report(parent, driver, complete, selected, assembled)
    if report['rows']:
        counters = [row['candidate']['diagnostics'] for row in report['rows']]
        report['runtime_validation'] = {
            'original_R23_lockstep': all(
                c.get('runtime_action_steps') == driver['steps']
                and c.get('runtime_action_mismatches') == 0
                and c.get('runtime_rng_mismatches') == 0 for c in counters),
            'hidden_runtime_verified': False,
            'warm_profile_identity': all(c.get('runtime_warm_mismatches') == 0 for c in counters),
            'learner_and_applied_identity': all(c.get('runtime_learner_mismatches') == 0
                                               and c.get('runtime_applied_mismatches') == 0 for c in counters),
        }
        if report['gates'] is not None:
            report['gates']['original_R23_action_identity'] = report['runtime_validation']['original_R23_lockstep']
            report['gates']['original_R23_internal_state_identity'] = (
                report['runtime_validation']['warm_profile_identity']
                and report['runtime_validation']['learner_and_applied_identity'])
            if not all(report['gates'].values()):
                report['status'] = 'KEEP_R04'
    return report


@contextmanager
def configured_core():
    settings = dict(BASELINE=BASELINE, CANDIDATE=CANDIDATE, POLICIES=POLICIES,
        HELPER=HELPER, BOOTSTRAP=BOOTSTRAP, EXTRA_SOURCE=core.EXTRA_SOURCE+EXTRA_SOURCE,
        MAX_TIMEOUT=3600,
        _report=partial(_report, core._report), __doc__=__doc__)
    previous = {key: getattr(core, key) for key in settings}
    try:
        vars(core).update(settings)
        yield
    finally:
        vars(core).update(previous)


def main(argv=None):
    with configured_core():
        return core.main(argv)


if __name__ == '__main__':
    raise SystemExit(main())
