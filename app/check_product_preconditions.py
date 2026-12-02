"""Regression: missing product information must not become fabricated temperature."""
import hashlib,json
from core import ROOT,checked_calculation
from teaching import select,context
from evidence_answer import prepare,render,add_supporting_facts

questions=[
    '只有热红外DN=30000，未说明卫星和产品级别，能否算地表温度？请说明所需信息。',
    '热红外DN=18000，未知产品，能否套Landsat C2公式？',
    '不知道热红外DN=32000是什么产品，如何确定温度？',
    '没有给出传感器和处理级别，热红外数字量化值能否唯一换成温度？',
]
records=[]
for question in questions:
    assert select(question)[0]['id']=='thermal-product-preconditions',question
    assert checked_calculation(question) is None
    assert '本题程序计算提示' not in context(question)
    p=prepare(question)
    first=next(f for f in p['facts'] if f['card_id']=='thermal-product-preconditions')
    initial=json.dumps({'fact_ids':[first['id']]})
    selection,added=add_supporting_facts(initial,p,question)
    text,facts=render(selection,p)
    for phrase in ['卫星与传感器','处理级别','缩放系数','加性偏移','物理单位','填充值','质量','若为原始观测','地表发射率','大气影响','不报告确定的摄氏温度']:
        assert phrase in text,(question,phrase,text)
    for f in facts:
        assert hashlib.sha256(f['text'].encode()).hexdigest()==f['sha256']
        assert f['text'] in text
    records.append({'question':question,'selected':len(facts),'added':added})

known='Landsat Collection 2 Level-2 ST_B10像元DN=50000，请换算为摄氏温度，并说明质量掩膜如何处理。'
assert '46.751' in checked_calculation(known)
assert select(known)[0]['id']=='landsat-c2'
assert not any(c['id']=='thermal-product-preconditions' for c in select('近红外DN=1200、红光DN=600，如何计算NDVI？'))
assert not any(c['id']=='thermal-product-preconditions' for c in select('只有近红外DN=1200和红光DN=600，未说明产品、增益和偏移，能否算真实NDVI？'))
iq='工业热异常用统一阈值监测工厂产量，如何设计独立验证方案？'
ip=prepare(iq)
industrial=next(f for f in ip['facts'] if f['card_id']=='industrial-thermal')
supplemented,_=add_supporting_facts(json.dumps({'fact_ids':[industrial['id']]}),ip,iq)
_,ifs=render(supplemented,ip)
assert all(f['card_id']=='industrial-thermal' for f in ifs),ifs
known_meta='地表温度成品元数据scale=0.01，offset=0，单位K，DN=30000。如何解码并换摄氏温度？'
kp=prepare(known_meta)
kf=next(f for f in kp['facts'] if f['card_id']=='thermal-product-preconditions' and f['text'].startswith('若为已反演'))
_,kadded=add_supporting_facts(json.dumps({'fact_ids':[kf['id']]}),kp,known_meta)
assert not kadded,'Given metadata must not be treated as missing metadata.'
report={'missing_product_cases':records,'known_product_calculation_preserved':True,'ndvi_not_routed_to_thermal':True,'fact_wording_hashes_valid':True,'scope':'Targeted prerequisite coverage, not whole examination accuracy.'}
(ROOT/'benchmarks/product-preconditions-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
