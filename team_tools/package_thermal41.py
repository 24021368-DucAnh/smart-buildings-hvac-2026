"""Package the R41 and R42 controllers from the verified M50 source layout."""
import ast
import json
from team_tools.m50 import ROOT, digest, rebuild, require, serialize

OUTPUT = ROOT / 'research_notebooks' / 'Team3_R41_ThermalMPC.ipynb'
OUTPUT42 = OUTPUT.with_name('Team3_R42_TrustDecision.ipynb')


def package(version="R41"):
    require(version in ("R41", "R42"), "unknown version")
    output = OUTPUT42 if version == "R42" else OUTPUT
    manifest, payload = rebuild()
    nb = json.loads(payload)
    sources = manifest['sources']
    cells = nb['cells']
    modules = [
        ("r41-thermal", "conformal_thermal_mpc", "heated_release", "Team3HeatedReleasePolicy")
    ]
    selected = "Team3ConformalThermalMPCPolicy"
    if version == "R42":
        modules.append(("r42-trust", "trust_decision", "conformal_thermal_mpc", selected))
        selected = "Team3TrustPolicy"
    for cell_id, module, parent, cls in modules:
        path = f"team/research/nmindui_20261209/{module}.py"
        raw = (ROOT / path).read_bytes()
        lines = raw.decode().splitlines(True)
        statement = f"from .{parent} import {cls}"
        lines.remove(statement + '\n')
        sources.append(dict(cell_id=cell_id, path=path, removed_imports=[statement],
                            canonical_original_sha256=digest(raw),
                            embedded_sha256=digest(''.join(lines).encode())))
        cells.insert(-2, dict(id=cell_id, cell_type='code', metadata={}, outputs=[],
                              execution_count=None, source=lines))
    adapter = ''.join(cells[-2]['source'])
    require(adapter.count('Team3HeatedReleasePolicy') == 1, 'unexpected adapter')
    cells[-2]['source'] = adapter.replace('Team3HeatedReleasePolicy', selected).splitlines(True)
    require(len(sources) == 11 + len(modules) and len(cells) == 15 + len(modules), 'unexpected cell count')
    for cell, spec in zip(cells[2:-2], sources, strict=True):
        require(cell['id'] == spec['cell_id'], 'cell order')
        require(digest(''.join(cell['source']).encode()) == spec['embedded_sha256'], cell['id'])
    code = [''.join(c['source']) for c in cells[1:-1]]
    for text in code:
        ast.parse(text)
    control = digest(serialize(code))
    nb['metadata']['team3'] = dict(milestone=version, selected_policy=selected,
        notebook=output.name, sources=sources, control_sha256=control,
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
    if version == "R42":
        cells[0]["source"] = f"""# Team 3 R42 | Trust-weighted decisions

R41 learns a temperature correction and directional error quantiles online.
R42 compares M50 and R41 service decisions at the same observed state.
Recent errors weight model costs. A per-zone worst-case check can veto a change.
Heating recovery follows R26C. CPU only, Internet off. State resets per episode.

Team 3 adaptation of R30/M50. AI-assisted. Based on nmindui V2 and
the CtrlX margin idea (MorS1337/sb26-stop-heating), Apache-2.0.
Ordered code SHA-256: {control}.
""".splitlines(True)
    return serialize(nb)


if __name__ == '__main__':
    for version, path in (("R41", OUTPUT), ("R42", OUTPUT42)):
        payload = package(version)
        path.parent.mkdir(exist_ok=True)
        if not path.exists():
            with path.open('xb') as stream:
                stream.write(payload)
        require(path.read_bytes() == payload, f'{version} notebook differs')
        print(path.name, digest(payload))
