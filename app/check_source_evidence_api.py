"""Real course extraction outside teacher topics, with original page provenance."""
import json,time,hashlib
from core import ROOT
from desktop_services import session,status
import teaching
from verbatim import VerbatimIndex

questions=[
 ('registration','解释图像配准的基本概念。',['匹配']),
 ('rational-functions','解释有理函数模型校正的优点。',[]),
 ('mosaic-geometry-colour','简述图像拼接中的图像配准和色调调整各解决什么问题？',['色调']),
]
spec={'purpose':'New source-extraction development checks, not independent final examination. Expected keywords are not correctness scores.','cases':[{'id':i,'question':q,'keywords':w} for i,q,w in questions]}
path=ROOT/'benchmarks/suites/course-extract-v2.json'
if path.exists():assert json.loads(path.read_text(encoding='utf-8'))==spec
else:path.write_text(json.dumps(spec,ensure_ascii=False,indent=2),encoding='utf-8')
s=session();deadline=time.monotonic()+90
while not status()['warmed'] and time.monotonic()<deadline:time.sleep(.5)
assert status()['warmed'] and not status()['busy']
pages=VerbatimIndex(ROOT/'index/pages.jsonl').pages;lookup={(p['file'],p['page']):p['text'] for p in pages}

def ask(q):
    started=time.perf_counter();text='';done=None;sources=[]
    with s.post('http://127.0.0.1:8765/api/answer',json={'question':q,'kind':'简答题','mode':'资料要点'},stream=True,timeout=(8,120)) as r:
        r.raise_for_status()
        for line in r.iter_lines(chunk_size=1):
            if not line:continue
            e=json.loads(line)
            if e['type']=='token':text+=e['text']
            elif e['type']=='sources':sources=e['sources']
            elif e['type']=='done':done=e
            elif e['type']=='error':raise RuntimeError(e['message'])
    assert done and text
    return {'question':q,'answer':text,'done':done,'sources':sources,'seconds':round(time.perf_counter()-started,3)}

report={'teacher_topics_unchanged':teaching.summary(),'cases':[]}
for name,q,words in questions:
    assert not teaching.select(q),q
    record=ask(q);record['id']=name
    # Insufficient literal support must remain unanswered. A related classifier
    # (e.g. nearest-neighbour instead of minimum-distance) is not an answer.
    if name=='registration':
        assert record['done'].get('source_evidence') and record['done']['selected_facts'],record
    for fact in record['done']['selected_facts']:
        span=fact['source_span'];assert span['coordinate']=='page_text'
        assert lookup[(span['file'],span['page'])][span['start']:span['end']]==fact['text']
        assert hashlib.sha256(fact['text'].encode()).hexdigest()==fact['sha256']
        assert fact['text'] in record['answer'] and '['+fact['label']+']' in record['answer']
    if record['done']['selected_facts']:
        # Native course text uses both 色调 and 色彩 for the same colour step.
        # Keep the frozen fixture; accept either literal wording, still requiring
        # both geometry and colour evidence rather than a topic-only match.
        if name=='mosaic-geometry-colour':
            assert '配准' in record['answer'] and any(w in record['answer'] for w in ['色调','色彩']),record['answer']
        else:assert all(w in record['answer'] for w in words),record['answer']
    report['cases'].append(record)
    print(json.dumps({'id':name,'seconds':record['seconds'],'answer':record['answer']},ensure_ascii=False),flush=True)
q='请分别回答三个独立小问：（1）什么是绿视率？（2）'+questions[0][1]+'（3）解释NDBI的通常定义。'
mixed=ask(q);assert mixed['done']['composite']
parts=mixed['done']['answer_parts'];assert [p['method'] for p in parts]==['verbatim','evidence','evidence']
assert parts[1]['local_result']['source_evidence'] and parts[1]['selected_facts']
for fact in parts[1]['selected_facts']:
    assert fact['text'] in parts[1]['body'] and fact['id'].startswith(fact['label']+'F')
    source=next(r for r in mixed['sources'] if r['label']==fact['label'])
    assert source['file']==fact['source_span']['file'] and source['page']==fact['source_span']['page']
unknown=ask('火星未知矿物的确切组成是什么？');assert not unknown['done']['selected_facts'] and not unknown['done'].get('source_evidence')
report.update({'mixed':mixed,'unknown_not_invented':True,'source_span_integrity':True,'source_text_not_rewritten':True,'independent_final_exam':False})
(ROOT/'benchmarks/source-evidence-api-v2-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'mixed_seconds':mixed['seconds'],'unknown_not_invented':True},ensure_ascii=False))
