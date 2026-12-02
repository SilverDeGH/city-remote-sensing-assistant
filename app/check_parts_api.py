"""Real constrained multi-part generation, missing evidence and source label consistency."""
import json,time
from core import ROOT
from desktop_services import session,status
from teaching import select

s=session();state=status();deadline=time.monotonic()+60
while not state['warmed']:
    assert not state.get('warm_error')
    if time.monotonic()>deadline:raise RuntimeError('Warm-up timeout')
    time.sleep(.2);state=status()
assert not state['busy']
suite=json.loads((ROOT/'benchmarks/suites/course-concepts-v1.json').read_text(encoding='utf-8'))
q=next(c['question'] for c in suite['cases'] if c['id']=='four-topic-short-questions')

def answer(question):
    text='';done={};teacher=[];started=time.perf_counter()
    with s.post('http://127.0.0.1:8765/api/answer',json={'question':question,'kind':'综合题','mode':'资料要点'},stream=True,timeout=120) as r:
        r.raise_for_status()
        for line in r.iter_lines(chunk_size=1):
            if not line:continue
            event=json.loads(line)
            if event['type']=='token':text+=event['text']
            elif event['type']=='teacher':teacher=event['cards']
            elif event['type']=='done':done=event
            elif event['type']=='error':raise RuntimeError(event['message'])
    assert text and done
    return text,done,teacher,round(time.perf_counter()-started,2)

records=[]
variants=[q,'1. 只有RGB能否直接计算NDBI？\n2. NDVI有非零偏移时能否直接用DN？\n3. 同基准的CHM由哪两个模型相减？\n4. 冠层城市热岛温度是否是树冠表面温度？']
for question in variants:
    text,done,cards,seconds=answer(question)
    assert len(done['evidence_parts'])==4 and done['parts_have_selected_facts'],done['evidence_parts']
    assert not done['question_coverage_verified']
    assert [c['id'] for c in cards]==['impervious','ndvi-calibration','lidar-height','uhi-types']
    assert done['teacher_cards']==cards
    for f in done['selected_facts']:
        assert cards[int(f['label'][1:])-1]['id']==f['card_id']
        assert f['text'] in text
    for phrase in ['不能直接计算','非零偏移','DSM−DTM','空气温度']:
        assert phrase in text,(phrase,text)
    records.append({'question':question,'seconds':seconds,'parts':done['evidence_parts'],'answer':text})
unknown='请分别回答两个独立小问：（1）解释NDBI的通常定义。（2）火星未知矿物的确切组成是什么？'
text,done,cards,seconds=answer(unknown)
assert len(done['evidence_parts'])==2 and not done['parts_have_selected_facts']
assert done['evidence_parts'][1]['selected_fact_ids']==[]
assert '这小问没有选出足够相关' in text
assert any('有小问未找到' in x for x in done['warnings'])
records.append({'question':unknown,'seconds':seconds,'unknown_part_explicit':True,'answer':text})
report={'real_api_cases':records,'labels_match_current_teacher_cards':True,'all_parts_are_not_claimed_factually_verified':True,'unknown_subquestion_not_invented':True}
(ROOT/'benchmarks/question-parts-api-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'requests':len(records),'seconds':[r['seconds'] for r in records],'all_passed':True},ensure_ascii=False))
