"""Reconstruct the archived M50 package without executing its Kaggle server."""
import argparse
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK_SHA = "52d12356384fa17dbea8fc1a0a2707cf4927f2438f7cc0240268f8ac3a7a59fd"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def serialize(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode()


def require(ok, label):
    if not ok:
        raise ValueError(label)


def fill_sources(root, cells, manifest):
    """Rebuild controller cells from the source list of a verified notebook."""
    sources = manifest["sources"]
    for cell, spec in zip(cells[1:-1], sources, strict=True):
        require(cell["id"] == spec["cell_id"], "unexpected cell order")
        path = spec["path"]
        text = (root/path).read_text(encoding="utf8")
        require(digest(text.encode()) == spec["canonical_original_sha256"], path)
        lines = text.splitlines(keepends=True)
        for statement in spec["removed_imports"]:
            require(statement.startswith("from .") and lines.count(statement+"\n") == 1, path)
            lines.remove(statement+"\n")
        require(digest("".join(lines).encode()) == spec["embedded_sha256"], path)
        cell["source"] = lines
    code = ["".join(cell["source"]) for cell in cells]
    for cell, text in zip(cells, code, strict=True):
        ast.parse(text, filename=cell["id"])
    require(digest(serialize(code)) == manifest["control_sha256"], "control SHA-256")


def rebuild(root=ROOT):
    manifest = json.loads((root/"evidence/M50.manifest.json").read_bytes())
    layout = json.loads((root/"team_tools/m50_assets/layout.json").read_bytes())
    cells = [c for c in layout["cells"] if c["cell_type"] == "code"]
    sources = manifest["sources"]
    require(len(cells) == 13 and len(sources) == 11, "unexpected M50 cell count")
    fill_sources(root, cells, manifest)
    require("class SubmissionPolicy(Team3HeatedReleasePolicy," in "".join(cells[-1]["source"]), "wrong adapter")
    payload = serialize(layout)
    require(digest(payload) == manifest["notebook_sha256"] == NOTEBOOK_SHA, "M50 file SHA-256")
    require({**layout["metadata"]["team3"], "notebook_sha256": NOTEBOOK_SHA} == manifest,
            "external manifest differs from notebook")
    return manifest, payload


def build(output=None):
    manifest, payload = rebuild()
    name = manifest["notebook"]
    require((ROOT/"research_notebooks"/name).read_bytes() == payload, "archived notebook differs")
    if output is not None:
        output.mkdir(parents=True, exist_ok=False)
        (output/name).write_bytes(payload)
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="write a verified copy into a new directory")
    args = parser.parse_args()
    print("Verified:", build(args.output)["notebook"], NOTEBOOK_SHA)
