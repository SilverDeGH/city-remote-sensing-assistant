"""Live all-mode routing plus model-unavailable and original-priority checks."""
import json,time,hashlib
from unittest.mock import patch
from core import ROOT
from desktop_services import session,status
from verbatim import VerbatimIndex

q='一幅未说明产品级别、单位及缩放参数的热红外影像，某像元DN为37281，其摄氏温度应填____。能否直接使用其他温度产品的缩放系数？'
quant='理想11位量化最多可以表示多少个灰度等级？'
original=VerbatimIndex(ROOT/'index/pages.jsonl').lookup('什么是绿视率？','名词解释')['answer']
s=session();assert status() and not status()['busy']
def ask(question,mode):
    events=[];started=time.perf_counter()
    with s.post('http://127.0.0.1:8765/api/answer',json={'question':question,'kind':'简答题','mode':mode},stream=True,timeout=(10,80)) as response:
        response.raise_for_status()
        for line in response.iter_lines(chunk_size=1):
            if not line:continue
            event=json.loads(line);events.append(event)
            if event['type']=='error':raise RuntimeError(event['message'])
    assert events[-1]['type']=='done',events[-1]
    return {'question':question,'mode':mode,'seconds':round(time.perf_counter()-started,3),'answer':''.join(e['text'] for e in events if e['type']=='token'),'done':events[-1]}
records=[]
for mode in ['标准参考','资料要点','深入推理']:
    for question in [q,quant]:
        result=ask(question,mode);done=result['done'];assert done['tokens']==0
        if question==q:
            assert done['prerequisite_checked'] and result['answer'].startswith('无法确定')
            cards=done['teacher_cards'];label=next(f'T{i}' for i,c in enumerate(cards,1) if c['id']=='thermal-product-preconditions')
            assert f'[{label}]' in result['answer']
        else:assert done['calculation_checked'] and '2^11=2048' in result['answer']
        records.append(result)
mixed='请分别回答三个独立小问：（1）什么是绿视率？（2）'+q+'（3）'+quant
for mode in ['标准参考','资料要点','深入推理']:
    result=ask(mixed,mode);parts=result['done']['answer_parts']
    assert [p['method'] for p in parts]==['verbatim','prerequisite','calculation']
    assert parts[0]['body']==original and hashlib.sha256(parts[0]['body'].encode()).hexdigest()==parts[0]['local_result']['source_span']['sha256']
    assert parts[1]['body'].startswith('无法确定') and '2^11=2048' in parts[2]['body']
    assert result['done']['tokens']==0;records.append(result)
import server
server.state['warmed']=False
with patch.object(server.http,'post',side_effect=AssertionError('Model must not be called')):
    response=server.app.test_client().post('/api/answer',json={'question':mixed,'kind':'简答题','mode':'标准参考'})
events=[json.loads(line) for line in response.data.decode('utf-8').splitlines()]
assert events[-1]['type']=='done' and [p['method'] for p in events[-1]['answer_parts']]==['verbatim','prerequisite','calculation']
assert not server.generation_lock.locked()
report={'records':records,'model_unavailable_no_generation':True,'original_priority_and_hash':True,'teacher_refs_remapped':True,'scope':'Only fully recognized quantization/missing-product questions; not a general factual verifier.'}
(ROOT/'benchmarks/condition-routes-api-v1-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'cases':len(records),'seconds':[r['seconds'] for r in records],'model_unavailable_no_generation':True,'all_modes_zero_tokens':True},ensure_ascii=False))
