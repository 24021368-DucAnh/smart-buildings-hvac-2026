"""Package the R38 experiment from the verified M50 source layout."""
import ast
import json
from team_tools.m50 import ROOT, digest, rebuild, require, serialize

OUTPUT = ROOT / 'research_notebooks' / 'Team3_R38_HourlyHeat.ipynb'


def package():
    manifest, payload = rebuild()
    nb = json.loads(payload)
    omit = {'r28-confidence', 'r30-heat'}
    sources = [s for s in manifest['sources'] if s['cell_id'] not in omit]
    cells = nb['cells'] = [c for c in nb['cells'] if c['id'] not in omit]
    path = 'team/research/nmindui_20261209/heat_forecast.py'
    raw = (ROOT / path).read_bytes()
    lines = raw.decode().splitlines(True)
    statement = 'from .service_cycle import Team3ServiceCyclePolicy'
    lines.remove(statement + '\n')
    sources.append(dict(cell_id='r38-ridge', path=path, removed_imports=[statement],
                        canonical_original_sha256=digest(raw),
                        embedded_sha256=digest(''.join(lines).encode())))
    cells.insert(-2, dict(id='r38-ridge', cell_type='code', metadata={}, outputs=[],
                          execution_count=None, source=lines))
    selected = 'Team3HeatForecastPolicy'
    adapter = ''.join(cells[-2]['source'])
    require(adapter.count('Team3HeatedReleasePolicy') == 1, 'unexpected adapter')
    cells[-2]['source'] = adapter.replace('Team3HeatedReleasePolicy', selected).splitlines(True)
    require(len(sources) == 10 and len(cells) == 14, 'unexpected cell count')
    for cell, spec in zip(cells[2:-2], sources, strict=True):
        require(cell['id'] == spec['cell_id'], 'cell order')
        require(digest(''.join(cell['source']).encode()) == spec['embedded_sha256'], cell['id'])
    code = [''.join(c['source']) for c in cells[1:-1]]
    for text in code:
        ast.parse(text)
    control = digest(serialize(code))
    nb['metadata']['team3'] = dict(milestone='R38', selected_policy=selected,
        notebook=OUTPUT.name, sources=sources, control_sha256=control,
        control_sha256_scope=manifest['control_sha256_scope'])
    cells[0]['source'] = f"""# Team 3 R38 | Hourly heat forecast

Online ridge predicts the mean share of zones with modelled reheat over
the next twelve steps. At the end of a shift, predictions issued an hour
earlier can enable the R27 closing step. This signal does not predict comfort.
State resets between episodes. CPU only, Internet off.

Team 3 R26C and R27 via R28C. AI-assisted. Based on nmindui V2 and
the CtrlX margin idea (MorS1337/sb26-stop-heating), Apache-2.0.
Ordered code SHA-256: {control}.
""".splitlines(True)
    return serialize(nb)


if __name__ == '__main__':
    payload = package()
    OUTPUT.parent.mkdir(exist_ok=True)
    if not OUTPUT.exists():
        with OUTPUT.open('xb') as stream:
            stream.write(payload)
    require(OUTPUT.read_bytes() == payload, 'existing notebook differs')
    print(OUTPUT.name, digest(payload))
