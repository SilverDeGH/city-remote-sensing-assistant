"""Real local service: mixed question routing, source spans and all three modes."""
import json,time,hashlib
from core import ROOT
from desktop_services import session,status
from verbatim import VerbatimIndex

s=session();assert status() and not status()['busy']
suite=json.loads((ROOT/'benchmarks/suites/course-transfer-v1.json').read_text(encoding='utf-8'))['cases']
calculations=[c['question'] for name in ['ndvi-offset-values','thermal-finish-vs-raw','net-change-not-new'] for c in suite if c['id']==name]
parts=['什么是绿视率？',*calculations]
original=VerbatimIndex(ROOT/'index/pages.jsonl').lookup(parts[0],'名词解释')['answer']

def answer(question,mode):
    text='';done=None;events=[];started=time.perf_counter()
    with s.post('http://127.0.0.1:8765/api/answer',json={'question':question,'kind':'综合题','mode':mode},stream=True,timeout=(8,150)) as r:
        r.raise_for_status()
        for line in r.iter_lines(chunk_size=1):
            if not line:continue
            e=json.loads(line);events.append(e)
            if e['type']=='token':text+=e['text']
            elif e['type']=='done':done=e
            elif e['type']=='error':raise RuntimeError(e['message'])
    assert done and text
    return text,done,events,round(time.perf_counter()-started,3)

records=[]
for mode in ['标准参考','资料要点','深入推理']:
    for numbering in ['parentheses','lines']:
        q='请分别回答四个独立小问：'+(''.join(f'（{i}）{p}' for i,p in enumerate(parts,1)) if numbering=='parentheses' else '\n'+'\n'.join(f'{i}. {p}' for i,p in enumerate(parts,1)))
        text,done,events,seconds=answer(q,mode)
        assert done['composite'] and len(done['answer_parts'])==4 and done['parts_have_output']
        result=done['answer_parts'];assert [p['method'] for p in result]==['verbatim','calculation','calculation','calculation']
        assert result[0]['body']==original and original in text
        assert result[0]['local_result']['source_span']['sha256']==hashlib.sha256(original.encode()).hexdigest()
        for p,expected in zip(result[1:],['NDVI = 0.2。','300 K = 26.85℃。','5；8']):assert p['body'].startswith(expected),p['body']
        assert done['tokens']==0
        pool=next(e['sources'] for e in reversed(events) if e['type']=='sources')
        for p in result:
            for label in p['source_labels'].values():assert any(s['label']==label for s in pool)
        assert len([e for e in events if e['type']=='part_done'])==4
        records.append({'mode':mode,'numbering':numbering,'seconds':seconds,'source_count':len(pool),'tokens':done['tokens']})
q='请分别回答三个独立小问：（1）解释NDBI的通常定义。（2）火星未知矿物的确切组成是什么？（3）什么是绿视率？'
text,done,events,seconds=answer(q,'资料要点')
assert [p['method'] for p in done['answer_parts']]==['evidence','unanswered','verbatim']
assert 'NDBI' in text and '尚未' in text and done['answer_parts'][2]['body']==original
report={'all_modes_zero_model_mixed_calculations':True,'both_numbering_forms':True,'verbatim_bytes_preserved':True,'unanswered_does_not_hide_later_answer':True,'records':records,'evidence_unknown_mix_seconds':seconds,'evidence_unknown_mix':done}
(ROOT/'benchmarks/composite-api-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='evidence_unknown_mix'},ensure_ascii=False))
