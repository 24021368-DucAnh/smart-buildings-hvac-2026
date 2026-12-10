"""Export an R04/R06 report from a complete audited record, without simulation.

The input auditor is responsible for raw ZIP provenance. This module checks the
record's consistency; it cannot authenticate an arbitrary JSON's claims alone.
Scoped reuse of the R05 reporter is sequential CLI-only, not thread-safe.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import csv
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from team_tools import report_r05_results as previous
from team_tools.run_nmindui_r06 import GATE_KEYS, INCREASE_KEYS, valid_guard

ReportError = previous.ReportError
BASELINE = 'team3_flow_pressure_r04'
CANDIDATE = 'team3_component_guard_r06'
AUDIT_SCHEMA = 'r06-results-audit-v1'
EXTRA_COUNT_KEYS = ('r06_accepted', 'r06_unrestricted_changes', 'r06_rejected_proposals',
                    'r06_off_kept', 'r06_eligible_alternatives')
CSV_KEYS = ('rank_evaluations', 'rank_changed', 'off_to_on', *EXTRA_COUNT_KEYS, *INCREASE_KEYS)
_ORIGINAL_DIAGNOSTICS = previous.validate_diagnostics
_ORIGINAL_DRAW = previous.draw_delta_bars


def validate_diagnostics(value, candidate):
    result = _ORIGINAL_DIAGNOSTICS(value, candidate)
    if candidate:
        try:
            guard_ok = valid_guard(value)
        except (OverflowError, TypeError, ValueError):
            guard_ok = False
        previous.require(guard_ok, 'invalid R06 component_guard diagnostics')
        result.update({key: previous.count(value[key], key) for key in EXTRA_COUNT_KEYS})
        result.update({key: previous.number(value[key], key, 0) for key in INCREASE_KEYS})
    return result


def draw_delta_bars(axis, *args, **kwargs):
    _ORIGINAL_DRAW(axis, *args, **kwargs)
    axis.set_xlabel('R06 − R04 per step')


@contextmanager
def configured_reporter():
    """Restore every inherited setting, including after rejected input/rendering."""
    settings = dict(CANDIDATE=CANDIDATE, AUDIT_SCHEMA=AUDIT_SCHEMA,
                    REQUIRED_POLICY_FILES=(*previous.REQUIRED_POLICY_FILES, 'guarded_rank.py'),
                    validate_diagnostics=validate_diagnostics, draw_delta_bars=draw_delta_bars)
    old = {key: getattr(previous, key) for key in settings}
    try:
        vars(previous).update(settings)
        yield
    finally:
        vars(previous).update(old)


def validate_audit(value):
    audit = previous.record(value, 'R06 audit')
    previous.require(audit.get('schema') == AUDIT_SCHEMA, 'expected r06-results-audit-v1')
    gates = previous.record(audit.get('gates'), 'R06 gates')
    previous.require(set(gates) == GATE_KEYS and all(type(v) is bool for v in gates.values()),
                     'expected exactly seven boolean R06 gates')
    previous.require(gates['component_guard'], 'VERIFIED R06 audit must satisfy component_guard')
    # Shared validator recomputes the six inherited gates; candidate diagnostics
    # independently enforce the seventh. Copying avoids mutation of the input.
    inherited = dict(audit, gates={key: val for key, val in gates.items() if key != 'component_guard'})
    with configured_reporter():
        result = previous.validate_audit(inherited)
    result['schema'] = 'r06-results-report-v1'
    result['gates'] = dict(gates)
    diagnostics = [case['candidate']['diagnostics'] for case in result['cases']]
    evaluations = sum(d['rank_evaluations'] for d in diagnostics)
    accepted = sum(d['r06_accepted'] for d in diagnostics)
    result['guard_summary'] = {
        'evaluations': evaluations, 'accepted': accepted,
        'acceptance_rate': accepted/evaluations if evaluations else None,
        'unrestricted_changes': sum(d['r06_unrestricted_changes'] for d in diagnostics),
        'rejected_proposals': sum(d['r06_rejected_proposals'] for d in diagnostics),
        'off_kept': sum(d['r06_off_kept'] for d in diagnostics),
        'eligible_alternatives': sum(d['r06_eligible_alternatives'] for d in diagnostics),
        'maximum_increases': {key: max(d[key] for d in diagnostics) for key in INCREASE_KEYS},
    }
    return result


def read_audit(path):
    def unique(pairs):
        data = dict(pairs)
        previous.require(len(data) == len(pairs), 'duplicate audit JSON key')
        return data
    def finite(value):
        return previous.number(float(value), 'audit JSON number')
    with path.open('rb') as stream:
        raw = stream.read(previous.MAX_AUDIT_BYTES+1)
    previous.require(len(raw) <= previous.MAX_AUDIT_BYTES, 'audit exceeds size limit')
    audit = json.loads(raw, object_pairs_hook=unique, parse_float=finite, parse_constant=finite)
    result = validate_audit(audit)
    result['input_audit_sha256'] = hashlib.sha256(raw).hexdigest()
    return result


def render_markdown(data):
    with configured_reporter():
        text = previous.render_markdown(data).replace('R05', 'R06')
    rows = []
    for case in data['cases']:
        d = case['candidate']['diagnostics']
        rows.append((f"`{case['scenario']}`", d['rank_evaluations'], d['r06_accepted'],
                     d['r06_unrestricted_changes'], d['r06_rejected_proposals'], d['r06_off_kept']))
    extra = [
        '', '## Bộ lọc thành phần R06', '',
        '**component_guard**: đã đối chiếu counters và max increase với audit; '
        'đây là quan hệ proxy ở cùng trạng thái, không là bảo đảm return hoặc safety.', '',
        *previous.table(('Kịch bản','Lần xếp hạng','Nhận row mới','Đề xuất R05 đổi row',
                         'Đề xuất bị loại','Giữ OFF'),rows), '',
        'Cột đề xuất R05 được tính tại trạng thái mà R06 đi qua, không phải replay '
        'quỹ đạo của lượt R05 cũ. Số nhận và số loại không tạo một partition: '
        'có thể loại winner không ràng buộc rồi nhận một row hợp lệ khác.', '',
        'Tỷ lệ nhận trên tổng lần xếp hạng: '+str(data['guard_summary']['acceptance_rate'])+'. '
        'Nếu không có lần xếp hạng thì tỷ lệ để null. Full không đổi row là no-op, giữ R04.', '',
        'Bốn max increase được giữ trong JSON/CSV; không được dùng tolerance dương để '
        'gọi component_guard đạt. Các counter là diagnostics của controller, không thay phép đo meter.', '',
        'Report kiểm tính nhất quán audit.json. Raw ZIP/source/input provenance phải được '
        'auditor xác minh trước. Đây là development set đã dùng thiết kế, chưa là holdout độc lập.', '',
    ]
    return text+'\n'+'\n'.join(extra)


def render_figures(cases, output):
    with configured_reporter():
        previous.render_figures(cases, output)


def export(data, output):
    previous.require(not output.exists() and not output.is_symlink(), 'output directory must be new')
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='.r06-report-', dir=output.parent) as temporary:
        stage = Path(temporary)
        (stage/'R06_RESULTS.md').write_text(render_markdown(data),encoding='utf-8')
        previous.write_json(stage/'R06_RESULTS.json',data)
        with (stage/'guard_diagnostics.csv').open('w',encoding='utf-8',newline='') as stream:
            writer=csv.writer(stream); writer.writerow(('scenario',*CSV_KEYS))
            for case in data['cases']:
                writer.writerow((case['scenario'],*(case['candidate']['diagnostics'][k] for k in CSV_KEYS)))
        render_figures(data['cases'],stage)
        files=sorted(stage.iterdir())
        previous.write_json(stage/'export_manifest.json',{
            'schema':'r06-results-export-v1','status':data['status'],'decision':data['decision'],
            'input_audit_sha256':data['input_audit_sha256'],
            'source_hashes':{key:data['provenance'][key] for key in (
                'source_sha','snapshot_sha','policy_source_sha256',*previous.SOURCE_HASHES)},
            'files_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        })
        # Claim the destination exclusively only after all rendering succeeded.
        output.mkdir(exist_ok=False)
        owned = [*files,stage/'export_manifest.json']
        try:
            for path in owned: path.rename(output/path.name)
        except OSError:
            # Only remove this exporter’s known files in its newly claimed dir.
            for path in owned: (output/path.name).unlink(missing_ok=True)
            output.rmdir()
            raise


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audit',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(argv)
    try:
        data=read_audit(args.audit)
        export(data,args.output)
    except (OSError,ValueError,TypeError,KeyError,OverflowError,ImportError,RuntimeError) as error:
        print(f'R06 report rejected or export failed ({type(error).__name__}): {error}',file=sys.stderr)
        return 1
    print(f"{data['status']} | {data['decision']} | {args.output/'R06_RESULTS.md'}")
    return 0


if __name__=='__main__':
    raise SystemExit(main())
