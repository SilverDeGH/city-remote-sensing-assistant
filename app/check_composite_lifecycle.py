"""Partial cancellation on live service and no-model Flask routing."""
import json,time
from unittest.mock import patch
from core import ROOT
from desktop_services import session,status

s=session();assert status() and not status()['busy']
q='请分别回答三个独立小问：（1）什么是绿视率？（2）设计利用多源遥感评价城市绿地降温作用的详细研究方案。（3）什么是不透水面？'
events=[];started=time.monotonic()
with s.post('http://127.0.0.1:8765/api/answer',json={'question':q,'kind':'综合题','mode':'标准参考'},stream=True,timeout=(8,100)) as r:
    r.raise_for_status()
    for line in r.iter_lines(chunk_size=1):
        if not line:continue
        e=json.loads(line);events.append(e)
        if e['type']=='part_start' and e['number']==2:
            stop_started=time.monotonic();s.post('http://127.0.0.1:8765/api/cancel',timeout=3).raise_for_status()
cancelled=next(e for e in events if e['type']=='cancelled')
assert cancelled['partial'] and len(cancelled['answer_parts'])==1
assert not any(e['type']=='part_start' and e['number']==3 for e in events)
deadline=time.monotonic()+15
while status()['busy'] and time.monotonic()<deadline:time.sleep(.1)
assert not status()['busy']
cancellation_seconds=round(time.monotonic()-stop_started,2)
# Separate Flask instance: force model unavailable, forbid all HTTP generation.
import server
server.state['warmed']=False
suite=json.loads((ROOT/'benchmarks/suites/course-transfer-v1.json').read_text(encoding='utf-8'))['cases']
calc=next(c['question'] for c in suite if c['id']=='ndvi-offset-values')
q='请分别回答四个独立小问：（1）什么是绿视率？（2）'+calc+'（3）论述城市研究方案。（4）什么是不透水面？'
with patch.object(server.http,'post',side_effect=AssertionError('model call forbidden')):
    response=server.app.test_client().post('/api/answer',json={'question':q,'kind':'综合题','mode':'标准参考'})
    assert response.status_code==200
    events=[json.loads(line) for line in response.data.decode('utf-8').splitlines()]
done=next(e for e in events if e['type']=='done')
assert [p['method'] for p in done['answer_parts']]==['verbatim','calculation','unanswered','verbatim']
assert done['tokens']==0 and not server.generation_lock.locked()
report={'real_api_cancel_completed_part_retained':True,'later_parts_not_started':True,'cancellation_seconds':cancellation_seconds,'generation_lock_released':True,'model_unavailable_quote_math_and_later_quote_work':True}
(ROOT/'benchmarks/composite-lifecycle-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
