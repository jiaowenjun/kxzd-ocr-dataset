"""Compare all high-resolution archive labels with their compressed public counterparts."""

import gzip
import hashlib
import json
import sys
import zipfile
from pathlib import Path

site, hd = map(Path, sys.argv[1:3])
pages = json.loads((site / "manifest.json").read_bytes())["pages"]
by_key = {f"kwyd-{e['page']:05}": e for e in pages}
seen = set()
label_bytes = image_bytes = 0
archives = sorted(hd.glob("kxzd-v0.0.1-*.zip"))
for archive in archives:
    with zipfile.ZipFile(archive) as z:
        for fn in z.namelist():
            if not fn.endswith(".json"):
                continue
            key = Path(fn).stem
            assert key not in seen
            e = by_key[key]
            seen.add(key)
            label = z.read(fn)
            assert label == gzip.decompress((site / e["annotation"]).read_bytes()), key
            label_bytes += len(label)
            image = z.read(f"images/original/{e['page'] // 100:03}/{key}.jpg")
            assert hashlib.sha256(image).hexdigest() == e["sha256"], key
            image_bytes += len(image)
assert seen == set(by_key)
out = {
    "archives": len(archives),
    "matching_pairs": len(seen),
    "json_bytes": label_bytes,
    "jpeg_bytes": image_bytes,
}
Path("release.json").write_text(json.dumps(out, indent=2) + "\n")
print(out)
