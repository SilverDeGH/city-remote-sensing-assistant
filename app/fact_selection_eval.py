"""Evaluate evidence selection separately from normal generation; do not inflate exam accuracy."""
import json,time,sys,requests
from core import ROOT,MODEL
from evidence_answer import prepare,render

def main():
    label=sys.argv[1];chosen=set(sys.argv[2:]);output=ROOT/'benchmarks'/('facts-'+label+'.json')
    if output.exists():raise RuntimeError('Use a new label.')
    cases=json.loads((ROOT/'benchmarks/suites/course-v1.json').read_text(encoding='utf-8'))['cases']
    cases=[c for c in cases if not chosen or c['id'] in chosen]
    s=requests.Session();s.trust_env=False;results=[]
    for c in cases:
        if s.get('http://127.0.0.1:8765/api/status',timeout=5).json().get('busy'):raise RuntimeError('User answer running.')
        prepared=prepare(c['question']);started=time.perf_counter()
        if prepared:
            payload={'model':MODEL,'messages':prepared['messages'],'format':prepared['schema'],'stream':False,'think':False,'keep_alive':'60m','options':{'num_ctx':6144,'num_predict':240,'temperature':0,'repeat_penalty':1.0}}
            r=s.post('http://127.0.0.1:11439/api/chat',json=payload,timeout=180);r.raise_for_status();data=r.json()
            if data.get('error'):raise RuntimeError(data['error'])
            raw=data['message']['content'];answer,selected=render(raw,prepared)
        else:raw='';answer='无匹配教师资料。';selected=[];data={}
        row={'id':c['id'],'question':c['question'],'kind':c['kind'],'answer':answer,'selected':selected,'raw_selection':raw,'wall_seconds':round(time.perf_counter()-started,2),'teacher':prepared['teacher'] if prepared else None,'done':{k:v for k,v in data.items() if k!='message'},'scope':'exact teacher statements, not course verbatim; completeness needs question-level review','experimental_only':True}
        results.append(row);output.write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({k:row[k] for k in ['id','wall_seconds','answer']},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
