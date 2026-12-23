"""Select an audit sample, without supplying answers to prospective annotators."""
import csv
import hashlib
import json
import random
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SPLIT = HERE.parent / "v5/results/split.csv"
OUT = HERE/"results"
SEED = 362061
assert hashlib.sha256(SPLIT.read_bytes()).hexdigest() == (
    "93d7f0f62f111ba4f273afe074e9a802b372f114b3bcac60d3d39f49fba09fd3")
audit = json.loads((OUT/"release-audit.json").read_bytes())
verified = set(audit["verified_frame_pages"])
strata = defaultdict(list)
with SPLIT.open() as f:
    for r in csv.DictReader(f):
        if r["split"] == "excluded":
            continue
        tier = "verified_edges" if int(r["page"]) in verified else "proposal"
        strata[r["collection"],tier].append(r)
assert sum(map(len, strata.values())) == 6823
rng = random.Random(SEED)
sample = []
for (collection, tier), pool in sorted(strata.items()):
    n = len(pool)
    # Include small strata in full, otherwise aim for about 1.5% per stratum.
    k = min(n, max(3, round(n * .015)))
    for r in rng.sample(sorted(pool, key=lambda x:int(x["page"])), k):
        sample.append(dict(page_id=f"kwyd-{int(r['page']):05}", collection=collection,
            image=f"data/{collection}/{r['path']}", sha256=r["hash"], tier=tier,
            N=n, n=k, inclusion_probability=k/n, weight=n/k, seed=SEED))
rng.shuffle(sample)
assert len(sample) == len({x["page_id"] for x in sample})
assert abs(sum(x["weight"] for x in sample) - 6823) < 1e-6
for name, fields in (("audit-design.csv",list(sample[0])),
                     ("audit-images.csv",["page_id","image","sha256"])):
    with (OUT/name).open("w",newline="") as f:
        w = csv.DictWriter(f,fields,extrasaction="ignore",lineterminator="\n")
        w.writeheader()
        w.writerows(sample)
print(len(strata),len(sample),sum(s["tier"] == "verified_edges" for s in sample))
