"""Package the frozen HeatTrim policy and its dependencies for Kaggle."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from team_tools.build_kaggle_trial import (
    BOOTSTRAP, ROOT, SERVER, UPSTREAM, adapter_source, cell,
)

SOURCES = (
    "smart_buildings/baselines/pid.py",
    "smart_buildings/baselines/pid_plus.py",
    "team_tools/hvac_zone_response.py",
    "team_tools/hvac_thermal_dispatch.py",
    "team_tools/hvac_adaptive_policy.py",
    "team_tools/hvac_lag_dispatch.py",
    "team_tools/hvac_lag_response.py",
    "team_tools/hvac_adaptive_readback.py",
    "team_tools/hvac_dispatch_kernel.py",
    "team_tools/hvac_response_kernel.py",
    "team_tools/hvac_readback_fast.py",
    "team_tools/hvac_water_reset.py",
    "team_tools/hvac_unified_policy.py",
    "team_tools/hvac_heat_trim.py",
)
MODULE_IMPORT = re.compile(r"(?m)^from (?:smart_buildings\.baselines\.|team_tools\.)")
LOADER = '''import sys
from types import ModuleType

package = ModuleType('_team3_hvac')
package.__path__ = []
sys.modules[package.__name__] = package
for module_name, source in SOURCES.items():
    name = f'{package.__name__}.{module_name}'
    module = ModuleType(name)
    module.__package__ = package.__name__
    module.__file__ = f'<notebook:{name}>'
    sys.modules[name] = module
    setattr(package, module_name, module)
    exec(compile(source, module.__file__, 'exec'), module.__dict__)

from _team3_hvac.hvac_heat_trim import HeatTrimPolicy
'''
INTRO = """# Team 3 Smart Buildings · HeatTrim

Experimental candidate prepared 02 December 2026. The notebook has no recorded
Kaggle score. Local pilot losses do not establish the 0.015 public-score target.

Attach the official competition data, select CPU and turn Internet off.
Save Version with Save & Run All, then submit the successful run from Kaggle.

HeatTrim and the derived controllers are from the Team 3 repository. The
baseline code comes from the Apache-2.0 Smart Buildings starter kit. The server
bootstrap follows Ayush Rai's TransferPolicy notebook, version 1. Source hashes,
license, and notice are in notebook metadata. Codex/ChatGPT assisted in policy
experiments, packaging, and local verification. The policy source is embedded
with import paths redirected to a private notebook package.
"""


def build(output):
    sources = {}
    provenance = []
    for name in SOURCES:
        source = (ROOT / name).read_text(encoding="utf-8")
        embedded = MODULE_IMPORT.sub("from _team3_hvac.", source)
        sources[Path(name).stem] = embedded
        provenance.append({
            "path": name,
            "lf_sha256": sha256(source.encode()).hexdigest(),
            "embedded_sha256": sha256(embedded.encode()).hexdigest(),
        })
    payload = "SOURCES = " + json.dumps(sources, indent=4, ensure_ascii=False)
    notebook_sources = (
        ("markdown", INTRO),
        ("code", BOOTSTRAP),
        ("code", payload + "\n\n" + LOADER),
        ("code", adapter_source("safe").replace("PIDWaterResetPolicy", "HeatTrimPolicy")),
        ("code", SERVER),
    )
    notebook = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "cells": [cell(kind, source, index)
                  for index, (kind, source) in enumerate(notebook_sources)],
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"},
            "kaggle": {
                "accelerator": "none", "isGpuEnabled": False,
                "isInternetEnabled": False, "language": "python", "sourceType": "notebook",
                "dataSources": [{"sourceType": "competition", "sourceId": 157303}],
            },
            "project_provenance": {
                "mode": "heat_trim",
                "upstream_sha": UPSTREAM,
                "upstream_repository": "https://github.com/smart-buildings-2026/starter-kit",
                "team_repository": "https://github.com/24021368-DucAnh/smart-buildings-hvac-2026",
                "kaggle_template": "https://www.kaggle.com/code/ayushrai1114/transferpolicy-notebook",
                "local_dependencies": {"numpy": "2.0.2", "numba": "0.60.0"},
                "sources": provenance,
                "license": "Apache-2.0",
                "license_text": (ROOT / "LICENSE").read_text(encoding="utf-8"),
                "notice_text": (ROOT / "NOTICE").read_text(encoding="utf-8"),
            },
        },
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes((json.dumps(notebook, indent=2, ensure_ascii=False) + "\n").encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    build(parser.parse_args().output)


if __name__ == "__main__":
    main()
