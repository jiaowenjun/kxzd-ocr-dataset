"""Read the v0.0.3 manifest, annotations and Unicode 18.0 data. No scan downloads."""
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[2]
OUT = HERE / 'results'
FROZEN = HERE.parent / 'v5/results'
UCD = Path(sys.argv[1])
OUT.mkdir(exist_ok=True)
assert (ROOT / 'VERSION').read_text().strip() == 'v0.0.3'


def read(p):
    return json.loads(p.read_bytes())


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def ranges(name):
    lines = (UCD / name).read_text().splitlines()
    assert '18.0.0' in lines[0]
    for raw in lines:
        text = raw.split('#')[0].strip()
        if text:
            bounds, key = map(str.strip, text.split(';'))
            ends = bounds.split('..')
            yield set(range(int(ends[0], 16), int(ends[-1], 16)+1)), key


def write(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')


hashes = {name: digest(UCD / name) for name in ['PropList.txt', 'Blocks.txt']}
assert hashes == read(HERE.parent/'v3/research/summary.json')['ucd']
han = set().union(*(c for c, k in ranges('PropList.txt') if k == 'Unified_Ideograph'))
counts, freq = Counter(), Counter()
statuses = defaultdict(Counter)
verified, annotated, seen = set(), set(), set()
drafts, coverage = [], []
for coll in read(ROOT/'data/catalog.json')['collections']:
    manifest = ROOT/'data'/coll['manifest']
    folder = manifest.parent
    skipped = {e['page']: e['status'] for e in read(folder/'labels/coverage.json')['pages']}
    totals = Counter()
    entries = read(manifest)['pages']
    assert set(skipped) <= {p['page'] for p in entries}
    for p in entries:
        n = p['page']
        assert n not in seen and p['page_id'] == f'kwyd-{n:05}'
        seen.add(n)
        totals['catalog'] += 1
        img = p['image']
        label = folder/'labels/annotations'/(p['page_id']+'.json')
        assert bool(img) == (p['image_status'] == 'available')
        if img:
            assert (folder/img['path']).is_file()
            totals['scans'] += 1
        if n in skipped:
            assert not label.exists()
            totals[('scan_' if img else 'missing_') + skipped[n]] += 1
            continue
        d = read(label)
        totals['annotations'] += 1
        annotated.add(n)
        assert d['page_id'] == p['page_id'] and d['source']['source_page'] == n
        assert all(d['image'][k] == img[k] for k in ['path', 'sha256', 'width', 'height'])
        for k, v in d['annotation_status'].items():
            statuses[k][v] += 1
        if d['annotation_status']['transcription'] == 'draft':
            drafts.append(n)
        if d['annotation_status']['frame_edges'] == 'human_verified':
            assert d['frame_annotation']['status'] == 'human_derived'
            verified.add(n)
        glyphs = {g['id']: g for g in d['glyphs']}
        assert set(d['reading_order']) == set(glyphs)
        assert len(d['reading_order']) == len(glyphs) == len(d['glyphs'])
        cells = {c['id']: c for c in d['cells']}
        assert len(cells) == len(d['cells'])
        assert sum(not c['empty'] for c in cells.values()) == len(glyphs)
        body = ''.join(d['transcription'].split())
        pos = 0
        for gid in d['reading_order']:
            g = glyphs[gid]
            c = cells[g['cell_id']]
            assert c['glyph_id'] == gid and not c['empty']
            end = pos + len(g['text'])
            assert end > pos and g['text_span_cp'] == [pos, end] and body[pos:end] == g['text']
            pos = end
            counts[g['size_class']] += 1
            counts['multi'] += len(g['text']) > 1
            counts['ink_present'] += g.get('ink_bbox_xyxy') is not None
        assert pos == len(body)
        freq.update(map(ord, body))
        counts['blanks'] += len(cells) - len(glyphs)
        counts['body_columns'] += len(d['columns']) - 1
        counts['small_runs'] += sum(x['class'] == 'small-text-run' for x in d['regions'])
        counts['nonempty_fold'] += bool(d['layout_detection']['fish_tail_column']['source_register'])
        boxes = defaultdict(set)
        for mark in d['marks']:
            assert all(g in glyphs for g in mark['target_glyph_ids'])
            if mark['class'] == 'book-title-box':
                boxes[mark['source_overlay_id']].add(mark['column_id'])
                counts['fragments'] += 1
            elif mark['class'] == 'circle':
                counts['circles'] += 1
                counts['circles_with_box'] += bool(mark['bbox_xyxy'])
        counts['groups'] += len(boxes)
        counts['cross_column_groups'] += sum(len(cols)>1 for cols in boxes.values())
    assert totals['annotations'] == len(list((folder/'labels/annotations').glob('kwyd-*.json')))
    coverage.append(dict(collection=coll['name'], **totals))
    print(coll['name'], totals, flush=True)
split = FROZEN/'split.csv'
assert digest(split) == '93d7f0f62f111ba4f273afe074e9a802b372f114b3bcac60d3d39f49fba09fd3'
with split.open() as f:
    rows = list(csv.DictReader(f))
assert annotated - set(drafts) == {int(r['page']) for r in rows if r['split'] != 'excluded'}
assert verified == {int(r['page']) for r in rows if r['human'] == '1'}
test = {int(r['page']) for r in rows if r['panel'] == '1' and r['split'] == 'test'}
pua = {v for v in freq if 0xe000 <= v <= 0xf8ff or 0xf0000 <= v <= 0xffffd or 0x100000 <= v <= 0x10fffd}
categories = [('all', han)] + [(f'plane-{i}', {v for v in han if v>>16 == i}) for i in [0,2,3]]
categories += [(k, c & han) for c, k in ranges('Blocks.txt') if c & han]
write('release-audit.json', dict(version='v0.0.3', collections=coverage,
      totals={k:sum(t.get(k, 0) for t in coverage) for k in sorted(set().union(*coverage)-{'collection'})},
      status=statuses, drafts=drafts, counts=counts, split_sha256=digest(split),
      verified_frame_pages=sorted(verified), panel_overlap=sorted(verified & test),
      body_types=len(freq), body_scalars=freq.total(), pua_types=len(pua), pua_uses=sum(freq[x] for x in pua),
      ucd_18_sha256=hashes, unified_ideograph={k:dict(denominator=len(c), body=len(c & freq.keys()),
      percent=round(100*len(c & freq.keys())/len(c),4)) for k,c in categories}))
