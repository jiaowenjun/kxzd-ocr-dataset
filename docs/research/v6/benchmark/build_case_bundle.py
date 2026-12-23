"""Reproduce three page links. Supply GUJI to check the pinned source blob as well."""
import hashlib
import json
import os
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[2]
OUT = HERE/'results'
OUT.mkdir(exist_ok=True)
REV = 'f486dcfee0f5e22f86c79d84ac879a6de250a5c6'
PATH = 'datasets/kangxi-gold/annotations/0362.gj'
BLOB = '451fac7b462763753a866de6643fd92e77a69345'
LAST = 'd10f0f3b84fbf9f62a0357a87d96040fb27bf58d'
EXCERPT = '【書·大禹謨】三事正德利用後生。*又【詩·'


def save(name, record):
    (OUT/name).write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n')


def read_page(n):
    folder = ROOT/'data/子集'
    path = folder/'labels/annotations'/f'kwyd-{n:05}.json'
    d = json.loads(path.read_bytes())
    im = d['image']
    assert hashlib.sha256((folder/im['path']).read_bytes()).hexdigest() == im['sha256']
    origin = dict(dataset='KXZD v0.0.3', page_id=d['page_id'], source=d['source'],
                  annotation_path=str(path.relative_to(ROOT)), image=im)
    return d, origin


def lookup(body, readings, query):
    # Each alias returns the source span. Never index a rewritten transcription.
    return [dict(channel=channel, span_cp=span) for channel, text, span in readings
            if query == text and 0 <= span[0] < span[1] <= len(body)]


d, origin = read_page(362)
if os.environ.get('GUJI'):
    def git(*args):
        return subprocess.check_output(['git', '-C', os.environ['GUJI'], *args])
    assert git('rev-parse', REV+':'+PATH).decode().strip() == BLOB
    assert git('log', '-1', '--format=%H', REV, '--', PATH).decode().strip() == LAST
    src = git('show', REV+':'+PATH)
    assert hashlib.sha256(src).hexdigest() == d['provenance']['source_text_sha256']
    assert EXCERPT in src.decode()
glyphs = {g['id']: g for g in d['glyphs']}
cells = {c['id']: c for c in d['cells']}
body = ''.join(d['transcription'].split())
old, new = '三事正德利用後生', '六府三事允治'
assert body.count(old) == 1 and body.count(new) == 0
start = body.index(old)
stop = start + len(old)
assert (start,stop) == (74,82)


def span(a,b):
    hits = []
    for i,gid in enumerate(d['reading_order']):
        g = glyphs[gid]
        lo,hi = g['text_span_cp']
        if lo < b and hi > a:
            c = cells[g['cell_id']]
            hits.append(dict(order=i, text=g['text'], span_cp=[lo,hi], occurrence_id=gid,
                             cell_id=c['id'], grid_bbox=c['grid_bbox'], bbox_xyxy=c['bbox_xyxy'],
                             geometry_status=c['geometry_status'], ink_bbox_xyxy=g['ink_bbox_xyxy']))
    assert ''.join(x['text'] for x in hits) == body[a:b]
    return hits


following = span(83,86)
assert body[82:86] == '又詩小雅'
flat = body[:start]+new+body[stop:]
assert flat[81:84] == '詩小雅' and flat[83] == '雅'
readings = [('printed', old, [start,stop])]
readings.append(('illustrative_alias', new, [start,stop]))
hits = {}
for query in (old,new):
    match, = lookup(body, readings, query)
    found = span(*match['span_cp'])
    hits[query] = dict(exact_body_hits=body.count(query), **match, cell_ids=[x['cell_id'] for x in found])
assert hits[old]['cell_ids'] == hits[new]['cell_ids']
after = span(83,86)
assert following == after
assert all(cells[x['cell_id']]['glyph_id'] == x['occurrence_id'] for x in following)
mark = [m for m in d['marks'] if m.get('source_overlay_id') == 'o6']
assert [g for m in mark for g in m['target_glyph_ids']] == [x['occurrence_id'] for x in following]
save('case-362.json', dict(
    case_type='web reading attached as a demonstration alias, no change to the dataset',
    original_witness=origin, original_sequence=old, original_occurrences=span(start,stop),
    gj_source=dict(repository='guji-ocr', revision=REV, path=PATH, blob_sha1=BLOB,
                   latest_path_commit=LAST, excerpt=EXCERPT),
    external_reading=dict(text=new, url='https://kangxizidian.com/kxhans/%E4%BA%8B',
        source='康熙字典在线版，事字条，書·大禹謨引文及考證', accessed='2026-12-22',
        note_excerpt='謹按後字誤刊。三事與下文六字亦不連。謹照原文改爲六府三事允治。',
        editor=None, revision_date=None, independently_collated_print_witness=False),
    link_semantics=dict(stored_in_release=False, scope='page-local exact lookup on two indexed readings',
                        offsets='zero-based half-open scalar intervals in original body',
                        alias_unit='whole span, no scalar-to-cell alignment for the replacement'),
    retrieval=hits, flat_replacement_control=dict(original_offset=83, new_offset=81,
        original_at_83=body[83], replacement_at_83=flat[83]), following_group='o6', following_occurrences=following,
    following_cell_ids_before=[x['cell_id'] for x in following],
    following_cell_ids_after=[x['cell_id'] for x in after]))
gid = d['reading_order'][75]
g = glyphs[gid]
save('minimal-page-362.json', {**{k:d[k] for k in ['schema_version','page_id','image','source','annotation_status']},
    'reading_order':[gid], 'glyphs':[g], 'cells':[cells[g['cell_id']]]})

pua, origin = read_page(349)
special, = [g for g in pua['glyphs'] if g['text'] == '\ue701']
registry = json.loads((HERE.parent/'v5/results/pua.json').read_bytes())
entry, = [r for r in registry if r['code']=='U+E701']
cell = next(c for c in pua['cells'] if c['id'] == special['cell_id'])
assert entry['sites'][0][2] == cell['id'] and cell['bbox_xyxy'] == entry['sites'][0][-1]
save('case-349-pua.json', dict(**origin, glyph=special, cell=cell, local_registry=entry,
     font='fonts/guji-wuyingdian-plane0.ttf', scope='local convention, no universal identity asserted'))
d, origin = read_page(312)
by_id = {g['id']:g['text'] for g in d['glyphs']}
examples = {}
for key in ['o0','o1','o10']:
    pieces = [m for m in d['marks'] if m.get('source_overlay_id') == key]
    examples[key] = dict(text=''.join(by_id[k] for m in pieces for k in m['target_glyph_ids']), fragments=pieces)
assert [x['text'] for x in examples.values()] == ['唐韻','韻會','史記儒林傳']
save('case-312.json', dict(**origin, groups=examples))
print(hits, following)
