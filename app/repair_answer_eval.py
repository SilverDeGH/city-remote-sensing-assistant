"""Experimental second-pass repair of saved failed drafts, never production routing.

Only original questions, saved drafts and current source-linked teacher cards are
sent. Frozen scoring criteria and review findings are deliberately excluded.
"""
import json,hashlib,time,requests,statistics,sys
from core import ROOT,MODEL,OLLAMA
from teaching import select,summary

SYSTEM='''你负责校正城市遥感参考答案。初稿可能含错误，不要因为初稿有引用或具体数字就认可它。
用题设事实和下列核实讲解逐句核对初稿。保留正确、相关的内容；删除资料不支持的具体参数、案例推广和不必要方法。不能新增资料没有支持的事实、波段号、采样频次、固定阈值或结果。
直接回答每个问题，保留成立条件，说明方法与独立验证。研究方案写成拟实施方案，不能声称已经测得效果或完成验证。不同物理量不得互作真值。
题设数据及假设优先于初稿；缺条件不能补数值。不要把“尚未证明”说成“一定不成立”，不要将一种方法写成必须方法。
初稿的[S编号]不代表本轮提供证据，不得沿用；只在下列讲解确实支持时标对应[T编号]。教师讲解不是课程原文或标准答案。允许题设与事实间必要推断，不能引入无关新方法。
只输出校正后的一份完整参考答案，不输出审稿过程、修改记录、核查清单或另一份总结。综合题约350至600字，其余保持简洁。'''

def main():
    label=sys.argv[1] if len(sys.argv)>1 else 'stage11'
    if not label.replace('-','').isalnum():raise ValueError('Invalid label')
    output=ROOT/'benchmarks'/('repair-draft-'+label+'.json')
    if output.exists():raise RuntimeError('Preserve previous trial')
    path=ROOT/'benchmarks/course-suite-wide39-standard.json';raw=path.read_bytes();baseline=json.loads(raw)
    wanted={'sar-water-counterexample','urban-park-research','green-network-equity','industrial-thermal-controls','flood-map-validation','earthquake-anomaly-design','fusion-generalization-design','multisensor-index-limits'}
    session=requests.Session();session.trust_env=False
    report={'experimental_only':True,'model':MODEL,'teacher':summary(),'baseline_sha256':hashlib.sha256(raw).hexdigest(),'rubrics_or_review_findings_sent':False,'prompt_system':SYSTEM,'results':[]}
    for case in baseline['results']:
        if case['id'] not in wanted:continue
        assert not session.get('http://127.0.0.1:8765/api/status',timeout=5).json()['busy'],'User answering; do not compete'
        cards=select(case['question']);assert cards
        context='\n\n'.join(f'[T{i}] {c["title"]}\n{c["lesson"]}' for i,c in enumerate(cards,1))
        messages=[{'role':'system','content':SYSTEM},{'role':'user','content':f'核实讲解：\n{context}\n\n题目：{case["question"]}\n\n待校正初稿（不是证据）：\n{case["answer"]}'}]
        text='';done=None;first=None;started=time.perf_counter()
        with session.post(OLLAMA+'/api/chat',json={'model':MODEL,'messages':messages,'stream':True,'think':False,'keep_alive':'60m','options':{'num_ctx':6144,'num_predict':1300,'temperature':0,'repeat_penalty':1.0}},stream=True,timeout=(10,150)) as response:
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
        row={'id':case['id'],'question':case['question'],'baseline_answer_sha256':hashlib.sha256(case['answer'].encode()).hexdigest(),'baseline_seconds':case['wall_seconds'],'answer':text,'seconds':round(time.perf_counter()-started,2),'first_token_seconds':first,'messages':messages,'teacher_cards':cards,'done':done,'review_status':'pending'}
        report['results'].append(row);report['repair_median_seconds']=round(statistics.median(r['seconds'] for r in report['results']),2)
        output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'id':row['id'],'seconds':row['seconds'],'answer':text},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
