"""Missing requested facets, strict IDs, and unchanged non-teacher source limits."""
import json
from unittest.mock import patch
from evidence_answer import prepare,render,add_supporting_facts

question='持续多云条件下，如何结合灾前灾后SAR与已有土地覆盖资料制图新增洪水范围？请说明预处理、原有水体排除、城市与植被区困难以及独立验证和面积不确定性。'
p=prepare(question,kind='综合题')
chosen=[next(f['id'] for f in p['facts'] if f['card_id']==card) for card in ['change-area','flood-response']]
supported,extra=add_supporting_facts(json.dumps({'fact_ids':chosen}),p,question)
text,facts=render(supported,p)
assert extra and '灾前建立常年/季节水体' in text and '地图面积' in text
assert '独立' in text and '验证' in text
for fact in facts:assert fact in p['facts'] and fact['text'] in text
# An unrelated candidate must not restore flood facts merely because validation is requested.
with patch('evidence_answer.select',return_value=p['cards']):
    _,unused=add_supporting_facts(json.dumps({'fact_ids':[chosen[0]]}),p,'如何计算变化面积及其不确定性？')
    assert all(next(f['card_id'] for f in p['facts'] if f['id']==ident)!='flood-response' for ident in unused)
q='某项目想把不同时刻的RGB无人机影像、Sentinel-2光学数据和被插值到更细网格的热红外温度产品混合使用。怎样分别核对NDBI计算、温度来源、时间匹配与真实空间信息，并设计独立验证？'
full=prepare(q,kind='综合题');short=prepare(q,kind='简答题')
assert full['fact_limit']==16 and short['fact_limit']==10
ids=[f['id'] for f in full['facts'][:16]];assert len(ids)==16
assert len(render(json.dumps({'fact_ids':ids}),full)[1])==16
try:render(json.dumps({'fact_ids':ids}),short)
except ValueError:pass
else:raise AssertionError('Short selection must still reject excessive facts')
source={'source_only':True,'fact_limit':4}
with patch('evidence_answer.select',return_value=[]),patch('source_evidence.prepare',return_value=source):
    assert prepare('解释图像配准的基本概念。',[{'text':'原文'}],kind='综合题')['fact_limit']==4
print('Requested flood/area evidence restored, candidate isolation, comprehensive budget and source limit passed.')
