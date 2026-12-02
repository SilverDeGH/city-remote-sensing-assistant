"""Paired generation-only source-context trial; identical model/cards/options/rows.

This deliberately bypasses production quotation/calculation routing to isolate
context construction. It is not an end-to-end exam score or a production change.
"""
import json,hashlib,time,sys,re,statistics,requests
from core import ROOT,MODEL,OLLAMA,prompt_for
from teaching import summary,prompt_excerpt
from focused_context import candidate_prompt

def main():
    label=sys.argv[1] if len(sys.argv)>1 else 'stage12'
    if not label.replace('-','').isalnum():raise ValueError('Invalid label')
    target=ROOT/'benchmarks'/('focused-context-'+label+'.json')
    if target.exists():raise RuntimeError('Preserve previous trials')
    path=ROOT/'benchmarks/suites/course-wide-v1.json';raw=path.read_bytes();suite=json.loads(raw)
    wanted={'urban-park-research','green-network-equity','industrial-thermal-controls','flood-map-validation','earthquake-anomaly-design','fusion-generalization-design','water-transfer-design','multisensor-index-limits'}
    session=requests.Session();session.trust_env=False
    report={'experimental_only':True,'generation_only':True,'teacher':summary(),'model':MODEL,'suite_sha256':hashlib.sha256(raw).hexdigest(),'rubrics_sent_to_model':False,'code_sha256':{n:hashlib.sha256((ROOT/'app'/n).read_bytes()).hexdigest() for n in ['focused_context.py','core.py','teaching.py']},'results':[]}
    for case in suite['cases']:
        if case['id'] not in wanted:continue
        assert not session.get('http://127.0.0.1:8765/api/status',timeout=5).json()['busy'],'User answer running'
        response=session.post('http://127.0.0.1:8765/api/search',json={'question':case['question'],'kind':case['kind']},timeout=60);response.raise_for_status();rows=response.json()['sources']
        record={'id':case['id'],'question':case['question'],'rows':rows,'variants':[]}
        for variant in ['baseline','focused']:
            if variant=='baseline':messages,budget=prompt_for(case['question'],case['kind'],rows);evidence=[];allowed=[f'S{i}' for i,r in enumerate(rows,1) if prompt_excerpt(r,case['question']) is not None]
            else:messages,budget,evidence=candidate_prompt(case['question'],case['kind'],rows);allowed=list(dict.fromkeys(e['label'] for e in evidence))
            options={'num_ctx':6144,'num_predict':budget,'temperature':0,'seed':42,'repeat_penalty':1.0}
            text='';done=None;first=None;started=time.perf_counter()
            with session.post(OLLAMA+'/api/chat',json={'model':MODEL,'messages':messages,'think':False,'stream':True,'keep_alive':'60m','options':options},stream=True,timeout=(10,180)) as response:
                response.raise_for_status()
                for line in response.iter_lines(chunk_size=1):
                    if not line:continue
                    event=json.loads(line)
                    if event.get('error'):raise RuntimeError(event['error'])
                    token=event.get('message',{}).get('content','')
                    if token and first is None:first=round(time.perf_counter()-started,2)
                    text+=token
                    if event.get('done'):done={k:v for k,v in event.items() if k!='message'}
            assert done
            citations=set('S'+v for v in re.findall(r'\[\s*S\s*(\d+)\s*\]',text))
            item={'variant':variant,'answer':text,'seconds':round(time.perf_counter()-started,2),'first_token_seconds':first,'messages':messages,'options':options,'selected_context':evidence,'allowed_source_labels':allowed,'invalid_source_labels':sorted(citations-set(allowed)),'done':done,'content_review_status':'pending'}
            record['variants'].append(item)
            report['results']=[r for r in report['results'] if r['id']!=case['id']]+[record]
            target.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
            print(json.dumps({'id':case['id'],'variant':variant,'seconds':item['seconds'],'invalid_source_labels':item['invalid_source_labels'],'answer':text},ensure_ascii=False),flush=True)
    report['median_seconds']={name:round(statistics.median(v['seconds'] for r in report['results'] for v in r['variants'] if v['variant']==name),2) for name in ['baseline','focused']}
    target.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')

if __name__=='__main__':main()
