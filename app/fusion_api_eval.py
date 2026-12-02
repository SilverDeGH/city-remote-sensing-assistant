"""Evaluate live task isolation and date-aligned validation after the update.

Protocol assertions do not grade factual correctness; answers are saved for review.
"""
import json,time,hashlib
from core import ROOT
from desktop_services import status,session
from evidence_scope import assess

CASES=[
 ('truth-date','简答题','时空融合验证中，为保证独立性，是否必须选取与预测目标日期不同的真值影像？请说明真值日期、输入和训练数据应如何区分。'),
 ('change-heldout','综合题','评价STARFM对城市拆迁和新建地块的预测，训练样本内RMSE很小。如何避免泄漏并检验未见日期，稳定区和变化区是否应分别报告？'),
 ('task-comparison','综合题','为什么不能用全色锐化跨传感器实验直接证明时空融合模型预测未见日期可靠？比较两者输入、输出和验证重点。'),
 ('temporal-source','综合题','一个时空融合模型在训练日期重建效果很好。如何检验它对城市快速变化区域和未见日期的有效性，避免以训练日期拟合证明泛化？'),
]

def main():
    path=ROOT/'benchmarks/fusion-api-stage13.json'
    if path.exists():raise RuntimeError('Preserve prior evaluation')
    s=session();out={'live_api':True,'factual_accuracy_score':None,'rubrics_sent_to_model':False,
                     'code_sha256':{n:hashlib.sha256((ROOT/'app'/n).read_bytes()).hexdigest() for n in ['core.py','teaching.py','evidence_scope.py']},
                     'teacher_bank_sha256':hashlib.sha256((ROOT/'teacher/cards.json').read_bytes()).hexdigest(),'results':[]}
    for id,kind,question in CASES:
        modes=['标准参考','资料要点'] if id in ['truth-date','change-heldout'] else ['标准参考']
        for mode in modes:
            assert status() and status().get('warmed') and not status().get('busy')
            started=time.perf_counter();events=[]
            with s.post('http://127.0.0.1:8765/api/answer',json={'question':question,'kind':kind,'mode':mode},stream=True,timeout=(10,180)) as response:
                response.raise_for_status()
                for line in response.iter_lines(chunk_size=1):
                    if line:events.append(json.loads(line))
            assert events[-1]['type']=='done',events[-1]
            done=events[-1];text=''.join(e['text'] for e in events if e['type']=='token')
            cards=next(e['cards'] for e in events if e['type']=='teacher')
            assert 'fusion-validation' in [c['id'] for c in cards]
            if id=='change-heldout':assert 'classification-basics' not in [c['id'] for c in cards]
            sources=next(e['sources'] for e in events if e['type']=='sources')
            incompatible=[{'label':r['label'],**assess(question,r['text'])} for r in sources if not assess(question,r['text'])['compatible']]
            if mode=='标准参考':
                assert all(int(r['label'][1:]) not in done['allowed_source_labels'] for r in incompatible)
            else:
                for fact in done['selected_facts']:
                    assert fact['text'] in text and hashlib.sha256(fact['text'].encode()).hexdigest()==fact['sha256']
            item={'id':id,'question':question,'kind':kind,'mode':mode,'answer':text,'seconds':round(time.perf_counter()-started,2),
                  'done':done,'sources':sources,'incompatible_source_scopes':incompatible,'review_status':'pending'}
            out['results'].append(item);path.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
            print(json.dumps({'id':id,'mode':mode,'seconds':item['seconds'],'answer':text},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
