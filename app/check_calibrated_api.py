"""Real API: all three answer modes share checked arithmetic and verbatim precedence."""
import json,time,hashlib
from core import ROOT
from desktop_services import session,status
from verbatim import VerbatimIndex

s=session();state=status()
assert state and not state['busy']
cases=json.loads((ROOT/'benchmarks/suites/course-transfer-v1.json').read_text(encoding='utf-8'))['cases']
selected=[c for c in cases if c['id'] in ['net-change-not-new','ndvi-offset-values','thermal-finish-vs-raw']]
expected={'net-change-not-new':'5；8','ndvi-offset-values':'NDVI = 0.2。','thermal-finish-vs-raw':'300 K = 26.85℃。'}

def answer(question,kind,mode):
    started=time.perf_counter();text='';done={}
    with s.post('http://127.0.0.1:8765/api/answer',json={'question':question,'kind':kind,'mode':mode},stream=True,timeout=90) as response:
        response.raise_for_status()
        for line in response.iter_lines(chunk_size=1):
            if not line:continue
            event=json.loads(line)
            if event['type']=='token':text+=event['text']
            elif event['type']=='done':done=event
            elif event['type']=='error':raise RuntimeError(event['message'])
    assert done and text
    return text,done,round(time.perf_counter()-started,3)

records=[]
for mode in ['标准参考','资料要点','深入推理']:
    for case in selected:
        text,done,seconds=answer(case['question'],case['kind'],mode)
        assert text.startswith(expected[case['id']]),text
        assert done.get('calculation_checked') and done['tokens']==0,done
        if case['id']=='ndvi-offset-values':assert '0.16666667' in text and '偏移非零' in text
        if case['id']=='net-change-not-new':assert '尚未自动消除分类误差' in text
        if case['id']=='thermal-finish-vs-raw':assert '不应把存储DN当原始' in text
        records.append({'mode':mode,'id':case['id'],'seconds':seconds,'answer_sha256':hashlib.sha256(text.encode()).hexdigest(),'done':done})
for case in selected:
    assert len({r['answer_sha256'] for r in records if r['id']==case['id']})==1
text,done,seconds=answer('什么是绿视率？','名词解释','资料要点')
assert done['verbatim'] and text==VerbatimIndex(ROOT/'index/pages.jsonl').lookup('什么是绿视率？','名词解释')['answer']
report={'all_three_modes_same_checked_results':True,'no_model_tokens_for_checked_calculation':True,
  'verbatim_unchanged':True,'verbatim_seconds':seconds,'records':records}
(ROOT/'benchmarks/calibrated-api-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'calculation_requests':len(records),'max_seconds':max(r['seconds'] for r in records),'verbatim_seconds':seconds,'all_passed':True},ensure_ascii=False))
