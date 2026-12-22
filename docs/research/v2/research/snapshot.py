"""Optional comparison of working-copy JSON to the release. Excludes all extras from study."""

import gzip
import json
import sys
from pathlib import Path

root, labels = map(Path, sys.argv[1:3])
pub = {e["page"]: e for e in json.loads((root / "manifest.json").read_bytes())["pages"]}
extra = []
changed = []
ng = nc = 0
for p in sorted(labels.glob("kwyd-*.json")):
    n = int(p.stem.split("-")[1])
    b = p.read_bytes()
    if n in pub:
        a = gzip.decompress((root / pub[n]["annotation"]).read_bytes())
        if a != b and json.loads(a) != json.loads(b):
            changed.append(n)
    else:
        d = json.loads(b)
        extra.append(n)
        ng += len(d["glyphs"])
        nc += len(d["cells"])
missing = [n for n in pub if not (labels / f"kwyd-{n:05}.json").exists()]
Path("snapshot.json").write_text(
    json.dumps(
        {
            "release": len(pub),
            "missing": missing,
            "changed": changed,
            "additional_pages": extra,
            "additional_glyphs": ng,
            "additional_cells": nc,
        },
        indent=2,
    )
    + "\n"
)
