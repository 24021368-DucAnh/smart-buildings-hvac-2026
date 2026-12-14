"""Verify all five notebooks or rebuild the exact R38 hand-in in a new directory."""
import argparse
import ast
import json
from pathlib import Path

from team_tools.m50 import ROOT, digest, fill_sources, rebuild, require, serialize

ARCHIVE = ROOT / "research_notebooks"
NOTEBOOKS = {
    "R38": ROOT / "notebook" / "Team3_R38_HourlyHeat.ipynb",
    "M46": ARCHIVE / "Team3_R26_M46_20261212.ipynb",
    "M50": ARCHIVE / "Team3_R30_M50_20261212.ipynb",
    "R41": ARCHIVE / "Team3_R41_ThermalMPC.ipynb",
    "R42": ARCHIVE / "Team3_R42_TrustDecision.ipynb",
}
R38_SHA = "e2bee26a45baa67bedd4b948c43d2d2e02f217ae5f5f5bd198f82d11d2a269f0"
M46_SHA = "da1eeb0fc4cef271b87a8e90ae8e00660e7c049b1d66a9bd4023ed829f8fe4fe"

# Preserve the original Markdown cells, including their line breaks.
INTRO = {
    "R38": """# Team 3 R38 | Hourly heat forecast

Online ridge predicts the mean share of zones with modelled reheat over
the next twelve steps. At the end of a shift, predictions issued an hour
earlier can enable the R27 closing step. This signal does not predict comfort.
State resets between episodes. CPU only, Internet off.

""",
    "R41": """# Team 3 R41 | Thermal MPC

Online per-zone Huber-RLS corrects a one-step heat balance. Contextual
exponential weights combine the original and corrected predictions.
Directional pinball quantiles are empirical estimates with no guaranteed
coverage. R41 tests pre-cooling delays and end-of-shift decisions per AHU.
Heating recovery uses R26C. CPU only, Internet off. State resets per episode.

""",
    "R42": """# Team 3 R42 | Trust-weighted decisions

R41 learns a temperature correction and directional error quantiles online.
R42 compares M50 and R41 service decisions at the same observed state.
Recent errors weight model costs. A per-zone worst-case check can veto a change.
Heating recovery follows R26C. CPU only, Internet off. State resets per episode.

""",
}


def package(version):
    if version == "M46":
        # M46 predates the M50 layout. Keep only its verified wrapper and metadata.
        raw = NOTEBOOKS[version].read_bytes()
        require(digest(raw) == M46_SHA, "M46 file SHA-256")
        nb = json.loads(raw)
        cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
        fill_sources(ROOT, cells, nb["metadata"]["team3"])
        return serialize(nb)

    manifest, payload = rebuild()
    if version == "M50":
        return payload
    nb = json.loads(payload)
    cells, sources = nb["cells"], manifest["sources"]
    if version == "R38":
        omit = {"r28-confidence", "r30-heat"}
        cells = nb["cells"] = [c for c in cells if c["id"] not in omit]
        sources = [s for s in sources if s["cell_id"] not in omit]
        modules = [("r38-ridge", "heat_forecast", "service_cycle", "Team3ServiceCyclePolicy")]
        selected = "Team3HeatForecastPolicy"
    else:
        require(version in ("R41", "R42"), "unknown version")
        modules = [("r41-thermal", "conformal_thermal_mpc", "heated_release", "Team3HeatedReleasePolicy")]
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
    count = {"R38": 10, "R41": 12, "R42": 13}[version]
    require(len(sources) == count and len(cells) == count + 4, "unexpected cell count")
    for cell, spec in zip(cells[2:-2], sources, strict=True):
        require(cell['id'] == spec['cell_id'], 'cell order')
        require(digest(''.join(cell['source']).encode()) == spec['embedded_sha256'], cell['id'])
    code = [''.join(c['source']) for c in cells[1:-1]]
    for text in code:
        ast.parse(text)
    control = digest(serialize(code))
    nb['metadata']['team3'] = dict(milestone=version, selected_policy=selected,
        notebook=NOTEBOOKS[version].name, sources=sources, control_sha256=control,
        control_sha256_scope=manifest['control_sha256_scope'])
    credit = "R26C and R27 via R28C" if version == "R38" else "adaptation of R30/M50"
    cells[0]["source"] = (INTRO[version] + f"""Team 3 {credit}. AI-assisted. Based on nmindui V2 and
the CtrlX margin idea (MorS1337/sb26-stop-heating), Apache-2.0.
Ordered code SHA-256: {control}.
""").splitlines(True)
    raw = serialize(nb)
    if version == "R38":
        require(digest(raw) == R38_SHA, "R38 differs from Kaggle submission 382435368")
    return raw


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="write only R38 into a new directory")
    output = parser.parse_args().output
    for version, path in NOTEBOOKS.items():
        payload = package(version)
        require(path.read_bytes() == payload, f"{version} notebook differs")
        print(path.name, digest(payload))
    if output is not None:
        output.mkdir(parents=True, exist_ok=False)
        (output / NOTEBOOKS["R38"].name).write_bytes(package("R38"))
