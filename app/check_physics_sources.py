"""Record exact official passages supporting the teacher's band/scattering update."""
import json,hashlib
from core import ROOT
from teaching import bank

specs=[
 ('esa-msi','Sentinel-2 10 m bands','Figure 14: Sentinel-2 10 m spatial resolution bands: B2 (490 nm), B3 (560 nm), B4 (665 nm) and B8 (842 nm)'),
 ('esa-msi','Sentinel-2 20 m bands','Figure 15: Sentinel-2 20 m spatial resolution bands: B5 (705 nm), B6 (740 nm), B7 (783 nm), B8a (865 nm), B11 (1610 nm) and B12 (2190 nm)'),
 ('nasa-sar','Volume scattering','Volume scattering caused by the leaves and branches in a forest canopy is most sensitive to cross-polarized data like VH or HV'),
 ('nasa-sar','Double bounce','Double bounce scattering is caused by buildings, tree trunks, or inundated vegetation and is most sensitive to an HH polarized signal'),
 ('nasa-sar','Geometry limitation','Depending on the characteristics of the illuminated terrain, areas of layover and shadow may occur in SAR imagery.'),
]
records=[]
for key,claim,quote in specs:
    source=ROOT/'teacher/references'/(key+'.txt');raw=source.read_bytes();text=raw.decode('utf-8');start=text.find(quote)
    assert start>=0,(key,claim)
    records.append({'source':key,'claim_scope':claim,'text':quote,'start':start,'end':start+len(quote),'source_sha256':hashlib.sha256(raw).hexdigest(),'quote_sha256':hashlib.sha256(quote.encode()).hexdigest()})
teacher=bank();flood=next(c for c in teacher['cards'] if c['id']=='flood-response');sensor=next(c for c in teacher['cards'] if c['id']=='sensor-scale')
assert any(r['id']=='nasa-sar' for r in flood['external_refs'])
assert 'B11是SWIR1，B12是SWIR2' in sensor['lesson']
report={'teacher_version':teacher['version'],'review':'AI review of literal official source passages; preserves raw evidence, not a claim of independent expert endorsement. Building-water double-bounce wording is explanatory teacher synthesis, not a verbatim NASA quote.','passages':records}
(ROOT/'teacher/references/physics-passage-verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'official_passages':len(records),'hashes_and_offsets_valid':True,'teacher_version':teacher['version']}))
