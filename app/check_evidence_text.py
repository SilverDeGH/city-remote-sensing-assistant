"""Checks for a real PDF extraction failure that previously produced invented equations."""
import json,hashlib
from core import ROOT,prompt_for
from teaching import context
from evidence_text import readable_excerpt,NOTICE,MATH_GLYPH

pages=ROOT/'index/pages.jsonl';before=hashlib.sha256(pages.read_bytes()).hexdigest()
rows=[json.loads(x) for x in pages.open(encoding='utf-8')]
row=next(x for x in rows if x['file']=='260925城市热环境中文-授课版-共享(1).pdf' and x['page']==349)
assert len(MATH_GLYPH.findall(row['text']))>20
safe=readable_excerpt(row['text'],480)
assert NOTICE in safe and '能源清单' in safe and '工业热' in safe
assert not MATH_GLYPH.search(safe)
valid='NDVI = (NIR − R)/(NIR + R)。NIR和R为反射率，分母不为零。'
assert readable_excerpt(valid)==valid
assert readable_excerpt('第一句是完整条件。第二句是不应被截断的长句。',12).startswith('第一句是完整条件。')
assert '后文略' in readable_excerpt('第一句是完整条件。第二句是不应被截断的长句。',12)
q='像元DN=30000，未给卫星产品级别，能否直接套用Landsat C2公式？'
assert '本题程序计算提示' not in context(q)
messages,_=prompt_for('人为热通量的能源清单法如何估算？','简答题',[row])
assert NOTICE in messages[1]['content'] and row['text'] not in messages[1]['content']
assert hashlib.sha256(pages.read_bytes()).hexdigest()==before
report={'damaged_math_font_suppressed_in_model_context':True,'source_pages_unchanged':True,'legible_ndvi_unchanged':True,'excerpt_ends_at_boundary':True,'unspecified_product_not_precomputed':True,'real_page':{'file':row['file'],'page':row['page']}}
(ROOT/'benchmarks/evidence-text-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
