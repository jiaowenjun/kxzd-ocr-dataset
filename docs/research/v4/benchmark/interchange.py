from common import *
from xml.etree import ElementTree as E
p=next(r for r in rows('split.csv') if r['page']=='362')
d=label(p)
root=E.Element('TEI',xmlns='http://www.tei-c.org/ns/1.0')
file=E.SubElement(E.SubElement(root,'teiHeader'),'fileDesc')
for a,b,v in [('titleStmt','title','KXZD 362, framed sequence'),('publicationStmt','p','Research example'),('sourceDesc','p','KXZD v0.0.2, kwyd-00362')]:
    E.SubElement(E.SubElement(file,a),b).text=v
sf=E.SubElement(E.SubElement(root,'facsimile'),'surface',{'xml:id':'p362'})
E.SubElement(sf,'graphic',url=d['image']['path'])
para=E.SubElement(E.SubElement(E.SubElement(root,'text'),'body'),'p')
for m in d['marks']:
    if m.get('source_overlay_id')!='o6':continue
    z=m['id']
    E.SubElement(sf,'zone',{'xml:id':z,**dict(zip(('ulx','uly','lrx','lry'),map(str,map(round,m['bbox_xyxy']))))})
    seg=E.SubElement(para,'seg',type='framed',n='o6',facs='#'+z,rend='open-'+m['open_edges'][0])
    seg.text=''.join(next(g['text'] for g in d['glyphs'] if g['id']==k) for k in m['target_glyph_ids'])
E.indent(root)
E.ElementTree(root).write(R/'p362-tei.xml',encoding='utf-8',xml_declaration=True)
doc=E.parse(R/'p362-tei.xml')
assert ''.join(s.text for s in doc.findall('.//{*}seg'))=='詩小雅'
