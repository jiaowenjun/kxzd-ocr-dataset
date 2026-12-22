"""Describe KXZD v0.0.2. Arguments: repository, Unicode 18 UCD directory, output."""
import csv
import hashlib
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

from fontTools.ttLib import TTFont

repo, ucd, out = map(Path, sys.argv[1:])
out.mkdir(parents=True, exist_ok=True)
assert (repo / 'VERSION').read_text().strip() == 'v0.0.2'


def read(p):
    return json.loads(p.read_bytes())


def save(p, rows):
    with (out / p).open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def private(c):
    return 0xe000 <= c <= 0xf8ff or 0xf0000 <= c <= 0xffffd or 0x100000 <= c <= 0x10fffd


def label(c):
    return f'U+{c:04X}'


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


counts, statuses, codes, widths = [], defaultdict(Counter), defaultdict(Counter), defaultdict(list)
sites, dimensions, collections = [], [], []
tags = Counter()
for coll in read(repo / 'data/catalog.json')['collections']:
    manifest = repo / 'data' / coll['manifest']
    directory = manifest.parent
    entries = read(manifest)['pages']
    excluded = {e['page']: e['status'] for e in read(directory/'labels/coverage.json')['pages']}
    annotated = 0
    for e in entries:
        n, img = e['page'], e['image']
        file = directory/'labels/annotations'/(e['page_id']+'.json')
        if n in excluded:
            assert not file.exists()
            tags[excluded[n]] += 1
            continue
        d = read(file)
        assert d['page_id'] == e['page_id'] and d['source']['source_page'] == n
        assert all(d['image'][k] == img[k] for k in ['path', 'width', 'height', 'sha256'])
        dimensions.append((img['width'], img['height']))
        annotated += 1
        for k, v in d['annotation_status'].items():
            statuses[k][v] += 1
        cells = {x['id']: x for x in d['cells']}
        gs = {x['id']: x for x in d['glyphs']}
        seq = d['reading_order']
        assert len(gs) == len(d['glyphs']) == len(set(seq)) == len(seq) and set(gs) == set(seq)
        assert len(cells) == len(d['cells']) and len(gs) == sum(not x['empty'] for x in cells.values())
        assert d['frame_annotation']['bbox_xyxy']
        assert all(z['bbox_xyxy'] for field in ('regions','columns','cells') for z in d[field])
        tail, = [x for x in d['columns'] if x['class']=='fish-tail-column']
        reg = d['layout_detection']['fish_tail_column']['source_register']
        if reg:
            statuses['register_side'][tail['side']] += 1
        pos = 0
        body = ''.join(d['transcription'].split())
        size = Counter()
        for i, key in enumerate(seq):
            g = gs[key]
            cell = cells[g['cell_id']]
            t, s = g['text'], g['size_class']
            assert cell['glyph_id'] == key and cell['grid_bbox'] and not cell['empty']
            assert g['ink_bbox_xyxy'] is None and s in ('large','small')
            assert g['text_span_cp'] == [pos,pos+len(t)] and body[pos:pos+len(t)] == t, (n,i,t,body[pos:pos+len(t)])
            pos += len(t)
            size[s] += 1
            box = cell['bbox_xyxy']
            widths[s].append(box[2]-box[0])
            for c in map(ord,t):
                codes[s][c] += 1
                if private(c):
                    sites.append(dict(code=label(c), page=n, index=i, size=s, column=g['column_id'], bbox=' '.join(map(str,box))))
        assert pos == len(body)
        pieces, cols, circled, titles = Counter(), defaultdict(set), set(), set()
        for m in d['marks']:
            ids = m['target_glyph_ids']
            if m['class']=='circle':
                assert len(ids)==1 and gs[ids[0]]['size_class']=='large'
                circled.update(ids)
            else:
                assert m['class']=='book-title-box' and m['bbox_xyxy']
                assert all(gs[k]['size_class']=='small' and k not in titles for k in ids)
                titles.update(ids)
                group = m['source_overlay_id']
                pieces[group] += 1
                cols[group].add(m['column_id'])
        assert circled == {k for k in seq if gs[k]['circled']}
        circle_boxes = sum(m['class']=='circle' and bool(m['bbox_xyxy']) for m in d['marks'])
        counts.append(dict(page=n, frame=1, fold=1, register=int(bool(reg)), body=int(bool(seq)),
             columns=len(d['columns'])-1, runs=sum(r['class']=='small-text-run' for r in d['regions']),
             large=size['large'], small=size['small'], occupied=len(seq), blank=len(cells)-len(seq),
             multi=sum(len(g['text'])>1 for g in gs.values()), scalar=pos, circled=len(circled),
             circle_boxes=circle_boxes, titles=len(pieces), fragments=pieces.total(), in_title=len(titles),
             split=sum(x>1 for x in pieces.values()), cross=sum(len(x)>1 for x in cols.values()),
             all_layers=int(all([reg, size['large'], size['small'], circle_boxes, titles]))))
    assert annotated == len(list((directory/'labels/annotations').glob('kwyd-*.json')))
    collections.append(dict(collection=coll['name'],pages=len(entries), scans=sum(bool(e['image']) for e in entries), annotated=annotated))
    print(coll['name'], annotated, flush=True)
save('pages.csv',counts)
save('collections.csv',collections)
save('private.csv',sites)
codes['body'] = codes['small'] + codes['large']
summary = dict(totals={k:sum(r[k] for r in counts) for k in list(counts[0])[1:]},
               pages={k:sum(bool(r[k]) for r in counts) for k in list(counts[0])[1:]},
               status=statuses, excluded=tags, median_scan=list(map(statistics.median,zip(*dimensions))),
               median_cell_width={k:round(statistics.median(w),3) for k,w in widths.items()})


def ranges(name):
    lines = (ucd / name).read_text().splitlines()
    assert '18.0.0' in lines[0]
    for raw in lines:
        line = raw.split('#')[0].strip()
        if line:
            bounds, key = map(str.strip,line.split(';'))
            ends = bounds.split('..')
            yield set(range(int(ends[0],16), int(ends[-1],16)+1)), key


han = set().union(*(c for c,k in ranges('PropList.txt') if k=='Unified_Ideograph'))
summary['ucd'] = {name:digest(ucd/name) for name in ('PropList.txt','Blocks.txt')}
families = defaultdict(set)
font_data = {}
for line in (repo/'fonts/SHA256SUMS').read_text().splitlines():
    sha, name = line.split()
    path = repo/'fonts'/name
    assert digest(path)==sha
    with TTFont(path,lazy=True) as font:
        cmap = {k for k,v in font.getBestCmap().items() if v!='.notdef'}
        family = 'large' if 'large' in name else 'wuyingdian' if 'wuyingdian' in name else 'song'
        families[family].update(cmap)
        font_data[name] = dict(sha256=sha, mapped=len(cmap))
summary['fonts'] = font_data
families['edition'] = families['large'] | families['wuyingdian']
families['all'] = families['edition'] | families['song']
coverage = []
for kind, chars in [('total', han), *((f'plane-{i}', {c for c in han if c>>16==i}) for i in [0,2,3]),
                    *((k, c & han) for c,k in ranges('Blocks.txt') if c & han)]:
    body = chars & codes['body'].keys()
    coverage.append(dict(category=kind, denominator=len(chars), body=len(body),
        percent=round(100*len(body)/len(chars),4), large_text=len(chars & codes['large'].keys()),
        small_text=len(chars & codes['small'].keys()), edition_cmap=len(chars & families['edition']),
        body_mapped=len(body & families['edition'])))
save('coverage.csv',coverage)
for size, freq in codes.items():
    match = families[{'large':'large','small':'wuyingdian','body':'edition'}[size]]
    unmapped = set(freq)-match
    pua = {c for c in freq if private(c)}
    summary[size] = dict(types=len(freq), uses=freq.total(), private_types=len(pua),
        private_uses=sum(freq[c] for c in pua), private_not_mapped=sorted(map(label,pua-match)),
        private_by_plane=Counter(c>>16 for c in pua), other_types=len(set(freq)-han-pua),
        mapped=len(set(freq)&match), unmapped=sorted(map(label,unmapped)),
        missing_uses=sum(freq[c] for c in unmapped), fallback_mapped=len(unmapped & families['all']))
summary['pua_ranges'] = {}
for a,b in [(0xe000,0xe6ff),(0xe700,0xe7ff),(0xe800,0xf8ff),(0xf0000,0xffffd),(0x100000,0x10fffd)]:
    part = {c:n for c,n in codes['body'].items() if a<=c<=b}
    summary['pua_ranges'][label(a)+'..'+label(b)] = [len(part),sum(part.values())]
(out/'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2)+'\n')
