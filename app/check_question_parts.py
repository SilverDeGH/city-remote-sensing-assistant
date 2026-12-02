"""Explicit-part coverage, fact isolation, malformed JSON and ordinary-list controls."""
import json
from core import ROOT,checked_calculation
from question_parts import explicit_parts
from teaching import select,public
from evidence_answer import prepare,render,add_supporting_facts

suite=json.loads((ROOT/'benchmarks/suites/course-concepts-v1.json').read_text(encoding='utf-8'))
q=next(c['question'] for c in suite['cases'] if c['id']=='four-topic-short-questions')
assert len(explicit_parts(q))==4
assert len(explicit_parts(q.replace('（','(').replace('）',')')))==4
assert len(explicit_parts('1. 解释NDBI的定义？\n2. 解释NDVI的定义？'))==2
assert len(explicit_parts('请回答下列问题：（1）什么是NDBI？（2）什么是NDVI？'))==2
assert len(explicit_parts('（1）只有RGB能否计算NDBI？（2）CHM是什么？'))==2
for ordinary in ['列举三个特征：（1）光谱（2）纹理（3）空间。','1.5是数值。\n2.5也是数值。','1. 光谱\n2. 纹理','请分别回答：（2）问题甲？（3）问题乙？','请分别回答：（1）问题甲？（1）问题乙？','请分别回答：（1）问题甲？（2）']:
    assert not explicit_parts(ordinary),ordinary
expected=['impervious','ndvi-calibration','lidar-height','uhi-types']
assert [c['id'] for c in select(q)]==expected,[c['id'] for c in select(q)]
assert select('只有RGB能否直接计算NDBI？')[0]['id']=='impervious'
p=prepare(q);assert len(p['parts'])==4 and p['cards']==select(q)
choices={f'part_{part["number"]}':[part['fact_ids'][0]] for part in p['parts']}
raw=json.dumps(choices);text,facts=render(raw,p)
for i,card_id in enumerate(expected,1):
    assert f'（{i}）' in text
    assert next(f for f in facts if f['card_id']==card_id)['text'] in text
assert 'NDBI=' in render(json.dumps({**choices,'part_1':[f['id'] for f in p['facts'] if f['card_id']=='impervious' and 'NDBI=' in f['text']]}),p)[0]
for bad in [{**choices,'part_1':choices['part_2']},{k:v for k,v in choices.items() if k!='part_4'},{**choices,'answer':'生成的事实'},{**choices,'part_2':'T2F1'}]:
    try:render(json.dumps(bad),p)
    except (ValueError,TypeError):pass
    else:raise AssertionError(bad)
updated,added=add_supporting_facts(raw,p,q)
render(updated,p)
empty={**choices,'part_3':[]};missing,_=render(json.dumps(empty),p)
assert '这小问没有选出足够相关' in missing
unknown='请分别回答两个独立小问：（1）什么是绿视率？（2）火星未知矿物的确切组成是什么？'
up=prepare(unknown);assert up['parts'][1]['fact_ids']==[]
out,_=render(json.dumps({'part_1':[up['parts'][0]['fact_ids'][0]],'part_2':[]}),up)
assert '尚未完成作答' in out
assert checked_calculation(q) is None
assert len(select('解释NDBI的通常定义及裸土混淆。'))<=2
report={'four_topics_selected_in_question_order':True,'numbering_and_ordinary_list_controls':True,
  'cross_part_fact_injection_rejected':True,'missing_part_or_extra_generated_text_rejected':True,
  'unanswered_subquestion_explicit':True,'original_simple_question_limit_preserved':True,
  'full_question_coverage_not_claimed':True}
(ROOT/'benchmarks/question-parts-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
