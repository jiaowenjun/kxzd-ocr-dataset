"""Count small-type code points whose glyph geometry differs across the two supplied settings."""
import json
import sys
from pathlib import Path
from fontTools.ttLib import TTFont

repo, out = map(Path, sys.argv[1:])
counts = {}


def shape(font, name):
    glyf = font['glyf']
    points, ends, flags = glyf[name].getCoordinates(glyf)
    return list(points), list(ends), [b & 1 for b in flags]


for plane in ['plane0','plane2','planef']:
    with TTFont(repo/f'fonts/guji-{plane}.ttf',lazy=True) as s, TTFont(repo/f'fonts/guji-wuyingdian-{plane}.ttf',lazy=True) as w:
        assert s['head'].unitsPerEm == w['head'].unitsPerEm
        u,v = s.getBestCmap(),w.getBestCmap()
        assert set(u)==set(v)
        changed = {cp for cp in u if shape(s,u[cp]) != shape(w,v[cp])}
        counts[plane] = dict(mapped=len(v), distinct_mappings=len(changed),
            distinct_glyph_ids=len({v[c] for c in changed}),
            private_changes=sum(0xe000<=c<=0xf8ff or 0xf0000<=c<=0xffffd for c in changed),
            cases=[f'U+{c:04X}' for c in [0xe701,0xe704,0xe705,0x332b0] if c in changed])
        print(plane,counts[plane],flush=True)
(out/'outlines.json').write_text(json.dumps(counts,indent=2)+'\n')
