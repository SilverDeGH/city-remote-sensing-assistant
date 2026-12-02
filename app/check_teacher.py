from pathlib import Path
import json,re,hashlib
from core import checked_calculation,checked_ndvi,review_answer
from teaching import select,context,bank
from verbatim import VerbatimIndex
ROOT=Path(__file__).resolve().parent.parent

q='Landsat Collection 2 Level-2的ST_B10像元DN值为45000，应如何转换为摄氏温度？说明填充值和质量掩膜应如何处理。'
assert '29.6609' in checked_calculation(q)
assert '填充值' in checked_calculation(q.replace('45000','0'))
for extra in ['另外解释城市热岛成因。','并解释水体污染。','换算为华氏温度。','若DN是亮温应该如何处理？']:
    assert checked_calculation(q+extra) is None,extra
assert checked_calculation(q.replace('45000','45000.5')) is None
assert checked_calculation(q.replace('Collection 2','Collection 1')) is None
assert '本题程序计算提示' in context(q)
assert '本题程序计算提示' in context('Landsat C2 Level-2 ST_B10的DN=45000，请计算温度并解释产品定义。')
for unknown in [
    '像元DN=30000，未说明产品信息，能否直接套用Landsat C2公式？',
    '不知道是否为Landsat Collection 2 Level-2 ST_B10，DN=30000能计算温度吗？',
    '不是Landsat Collection 2 Level-2 ST_B10的像元DN=30000，可以套公式吗？',
    'Landsat C2的ST_B10是否属于Level-2产品，任意DN=30000都能套吗？']:
    assert checked_calculation(unknown) is None
    assert '本题程序计算提示' not in context(unknown),unknown
multi='近红外反射率为0.62、红光反射率为0.18，计算NDVI；若DN有非零偏移，能否直接代入？'
assert checked_ndvi(multi) is None
assert '0.55000000' in context(multi)
assert checked_ndvi('近红外反射率为0.5，红光反射率为0.2，计算NDVI。')
assert select('总体精度95%能代表少数类别准确吗？')[0]['id']=='accuracy-validation'
assert select('DMSP与VIIRS夜间灯光DN能直接拼接吗？')[0]['id']=='nightlights'
assert not any(c['id']=='impervious' for c in select('VIIRS夜间灯光的跨传感器定标比较。'))
assert select('叶绿素a模型能否推广到所有浑浊水体，如何验证？')[0]['id']=='water-optics'
assert not any(c['id']=='accuracy-validation' for c in select('一个湖泊训练出的叶绿素模型如何推广到浑浊水体并验证？'))
assert review_answer('如何判断是否由绿化造成地表降温？','使用Sentinel-2影像提取NDVI与LST变化。仅能确认绿化有显著影响。')
assert '46.751' in checked_calculation('Landsat Collection 2 Level-2 ST_B10像元DN=50000，请换算为摄氏温度，并说明质量掩膜如何处理。')
assert not review_answer('地表温度验证','不能用气温验证LST。')
assert review_answer('地表温度验证','采用气温验证地表温度。')
direct=VerbatimIndex(ROOT/'index/pages.jsonl')
for question in ['解释城市绿视率。','解释不透水面。','什么是混合像元？']:
    match=direct.lookup(question,'名词解释');assert match,question
    page=next(json.loads(line) for line in (ROOT/'index/pages.jsonl').open(encoding='utf-8') if (lambda p:p['file']==match['file'] and p['page']==match['page'])(json.loads(line)))
    assert page['text'][match['start']:match['end']]==match['answer']
for card in bank()['cards']:
    for ref in card['external_refs']:
        path=ROOT/'teacher/references'/(ref['id']+'.txt')
        assert hashlib.sha256(path.read_text(encoding='utf-8').encode()).hexdigest()==ref['sha256']
report={'teacher_cards':len(bank()['cards']),'source_hashes_valid':True,'verbatim_stays_source_substring':True,'multi_question_not_truncated_by_shortcut':True,'deterministic_temperature':True,'unsafe_calculation_scope_rejected':True,'topic_selection_regressions':True,'negative_validation_statement_not_flagged':True}
(ROOT/'benchmarks/teacher-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
