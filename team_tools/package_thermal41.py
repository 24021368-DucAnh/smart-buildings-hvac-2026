"""Package the R41 experiment from the verified M50 source layout."""
import ast
import json
from team_tools.m50 import ROOT, digest, rebuild, require, serialize

OUTPUT = ROOT / 'research_notebooks' / 'Team3_R41_ThermalMPC.ipynb'


def package():
    manifest, payload = rebuild()
    nb = json.loads(payload)
    sources = manifest['sources']
    cells = nb['cells']
    path = 'team/research/nmindui_20261209/conformal_thermal_mpc.py'
    raw = (ROOT / path).read_bytes()
    lines = raw.decode().splitlines(True)
    statement = 'from .heated_release import Team3HeatedReleasePolicy'
    lines.remove(statement + '\n')
    sources.append(dict(cell_id='r41-thermal', path=path, removed_imports=[statement],
                        canonical_original_sha256=digest(raw),
                        embedded_sha256=digest(''.join(lines).encode())))
    cells.insert(-2, dict(id='r41-thermal', cell_type='code', metadata={}, outputs=[],
                          execution_count=None, source=lines))
    selected = 'Team3ConformalThermalMPCPolicy'
    adapter = ''.join(cells[-2]['source'])
    require(adapter.count('Team3HeatedReleasePolicy') == 1, 'unexpected adapter')
    cells[-2]['source'] = adapter.replace('Team3HeatedReleasePolicy', selected).splitlines(True)
    require(len(sources) == 12 and len(cells) == 16, 'unexpected cell count')
    for cell, spec in zip(cells[2:-2], sources, strict=True):
        require(cell['id'] == spec['cell_id'], 'cell order')
        require(digest(''.join(cell['source']).encode()) == spec['embedded_sha256'], cell['id'])
    code = [''.join(c['source']) for c in cells[1:-1]]
    for text in code:
        ast.parse(text)
    control = digest(serialize(code))
    nb['metadata']['team3'] = dict(milestone='R41', selected_policy=selected,
        notebook=OUTPUT.name, sources=sources, control_sha256=control,
        control_sha256_scope=manifest['control_sha256_scope'])
    cells[0]['source'] = f"""# Team 3 R41 | Thermal MPC

Online per-zone Huber-RLS corrects a one-step heat balance. Contextual
exponential weights combine the original and corrected predictions.
Directional pinball quantiles are empirical estimates with no guaranteed
coverage. R41 tests pre-cooling delays and end-of-shift decisions per AHU.
Heating recovery uses R26C. CPU only, Internet off. State resets per episode.

Team 3 adaptation of R30/M50. AI-assisted. Based on nmindui V2 and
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
