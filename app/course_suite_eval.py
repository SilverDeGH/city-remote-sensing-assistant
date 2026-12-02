"""Run frozen course questions through the real local API. Rubrics never enter prompts."""
from pathlib import Path
import hashlib,json,time,statistics,requests,sys,platform
from core import ROOT

SUITE=ROOT/'benchmarks/suites/course-v1.json'

def main():
    suite_name=next((x.split('=',1)[1] for x in sys.argv[2:] if x.startswith('--suite=')),SUITE.name)
    if Path(suite_name).name!=suite_name or not suite_name.endswith('.json'):raise ValueError('Use a suite filename in benchmarks/suites.')
    suite_path=SUITE.parent/suite_name
    raw=suite_path.read_bytes();suite=json.loads(raw)
    label=sys.argv[1] if len(sys.argv)>1 else time.strftime('%Y%m%d-%H%M%S')
    if not label.replace('-','').replace('_','').isalnum():raise ValueError('Invalid run label')
    output=ROOT/'benchmarks'/('course-suite-'+label+'.json')
    if output.exists():raise RuntimeError('Preserve earlier results: choose a new run label.')
    chosen={x for x in sys.argv[2:] if not x.startswith(('--mode=','--suite='))}
    mode=next((x.split('=',1)[1] for x in sys.argv[2:] if x.startswith('--mode=')),'标准参考')
    if mode not in ['标准参考','资料要点','深入推理']:raise ValueError('Unknown answer mode')
    if chosen-set(c['id'] for c in suite['cases']):raise ValueError('Unknown question id')
    cases=[c for c in suite['cases'] if not chosen or c['id'] in chosen]
    s=requests.Session();s.trust_env=False
    state=s.get('http://127.0.0.1:8765/api/status',timeout=5).json()
    deadline=time.monotonic()+60
    while not state.get('warmed') and not state.get('busy') and not state.get('warm_error') and time.monotonic()<deadline:
        time.sleep(1);state=s.get('http://127.0.0.1:8765/api/status',timeout=5).json()
    if state.get('busy') or not state.get('warmed'):raise RuntimeError('Backend busy or not warmed; do not compete with user work.')
    report={'suite_sha256':hashlib.sha256(raw).hexdigest(),'suite':str(suite_path),'teacher':state['teacher'],'model':state['model'],'started':time.strftime('%Y-%m-%d %H:%M:%S'),'rubrics_sent_to_model':False,'code_sha256':{f:hashlib.sha256((ROOT/'app'/f).read_bytes()).hexdigest() for f in ['core.py','teaching.py','server.py']},'results':[],'assessment':'Development checks, not an independently graded examination; factual rubrics require review.'}
    report['loaded_models']=state.get('models',[])
    report['documents_manifest_sha256']=hashlib.sha256((ROOT/'index/documents.json').read_bytes()).hexdigest()
    report['runtime']={'python':sys.version,'platform':platform.platform()}
    report['mode']=mode
    for name in ['evidence_text.py','evidence_answer.py','source_evidence.py','question_parts.py','concept_review.py','calibrated_math.py','quantization_math.py','prerequisite_answer.py','answer_engine.py','composite_answer.py']:report['code_sha256'][name]=hashlib.sha256((ROOT/'app'/name).read_bytes()).hexdigest()
    report['selected_ids']=[c['id'] for c in cases]
    for case in cases:
        state=s.get('http://127.0.0.1:8765/api/status',timeout=5).json()
        if state.get('busy'):raise RuntimeError('A user answer is running; stop the evaluation.')
        started=time.perf_counter();answer='';events={};done={};error=None
        try:
            with s.post('http://127.0.0.1:8765/api/answer',json={'question':case['question'],'kind':case['kind'],'mode':mode,'length':'标准'},stream=True,timeout=(10,180)) as response:
                response.raise_for_status()
                for line in response.iter_lines(chunk_size=1):
                    if not line:continue
                    event=json.loads(line)
                    if event['type']=='token':answer+=event['text']
                    elif event['type']=='done':done=event
                    elif event['type']=='error':raise RuntimeError(event['message'])
                    else:events[event['type']]=event
        except Exception as exc:error=str(exc)
        row={'id':case['id'],'question':case['question'],'kind':case['kind'],'answer':answer,'wall_seconds':round(time.perf_counter()-started,2),'error':error,'done':done,'events':events,'review_status':'pending'}
        report['results'].append(row)
        report['summary']={'answered':sum(bool(x['answer']) and bool(x['done']) and not x['error'] for x in report['results']),'total':len(cases),'median_seconds':round(statistics.median(x['wall_seconds'] for x in report['results']),2),'factual_accuracy':'requires rubric review; no automatic score'}
        output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({k:row[k] for k in ['id','wall_seconds','error','answer']},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
