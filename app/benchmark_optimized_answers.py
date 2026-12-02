from pathlib import Path
import json,requests
root=Path(__file__).resolve().parent.parent
s=requests.Session();s.trust_env=False
cases=[('简答题','地表温度与传感器亮温有什么区别？为什么不能直接把亮温作为真实地表温度？'),('综合题','设计一个利用遥感评价城市绿地对热环境缓解作用的研究方案，说明数据、指标、技术流程和需要控制的因素。')]
results=[]
for kind,question in cases:
    text='';sources=[];done=None
    with s.post('http://127.0.0.1:8765/api/answer',json={'kind':kind,'question':question,'mode':'标准参考'},stream=True,timeout=180) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if not line:continue
            e=json.loads(line)
            if e['type']=='sources':sources=e['sources']
            elif e['type']=='token':text+=e['text']
            elif e['type']=='done':done=e
            elif e['type']=='error':raise RuntimeError(e)
    assert done and text and not done['truncated'],(done,text)
    assert all('rerank_score' in x for x in sources)
    result={'kind':kind,'question':question,'answer':text,'sources':sources,**done}
    results.append(result)
    (root/'benchmarks/optimized-answers.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='sources'},ensure_ascii=False),flush=True)
