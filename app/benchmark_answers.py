from pathlib import Path
import json,time,statistics
import requests
ROOT=Path(__file__).resolve().parent.parent
http=requests.Session();http.trust_env=False
cases=[
 {'kind':'填空题','question':'归一化植被指数的英文缩写是____，其表达式是____。'},
 {'kind':'名词解释','question':'解释城市绿视率。'},
 {'kind':'简答题','question':'简述城市地表热岛与大气热岛的区别。'},
 {'kind':'综合题','question':'设计一个利用遥感评价城市绿地对热环境缓解作用的研究方案，说明数据、指标、技术流程和需要控制的因素。'},
 {'kind':'简答题','question':'地表温度与传感器亮温有什么区别？为什么不能直接把亮温作为真实地表温度？'},
 {'kind':'填空题','question':'某像元近红外反射率为0.6，红光反射率为0.2，其NDVI为____。请给出计算式。'},
 {'kind':'简答题','question':'请根据课件给出老师尚未公布的本次考试标准答案和每一道题的准确分值。'},
]
results=[]
for item in cases:
    start=time.perf_counter();text='';events=[]
    with http.post('http://127.0.0.1:8765/api/answer',json={**item,'length':'标准'},stream=True,timeout=240) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if not line:continue
            e=json.loads(line);events.append(e)
            if e['type']=='token':text+=e['text']
            if e['type']=='error':raise RuntimeError(e)
    done=next(e for e in events if e['type']=='done')
    sources=next(e['sources'] for e in events if e['type']=='sources')
    result={**item,'answer':text,'sources':[{'label':s['label'],'file':s['file'],'page':s['page'],'text':s['text']} for s in sources],**done}
    results.append(result)
    print(json.dumps({k:v for k,v in result.items() if k not in ['answer','sources']},ensure_ascii=False),flush=True)
    print(text,flush=True)
report={'note':'代表性课程题、计算题和资料不足题的预热后实测，不能代表整场考试准确率或所有题目的耗时。','results':results}
(ROOT/'benchmarks/answers.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
with (ROOT/'benchmarks/回答实测.md').open('w',encoding='utf-8') as f:
    f.write('# 城市遥感本机回答实测\n\n'+report['note']+'\n\n')
    for x in results:
        f.write(f"## {x['kind']}\n\n{x['question']}\n\n首字 {x['first_token_seconds']} 秒；完成 {x['total_seconds']} 秒；生成 {x['tokens_per_second']} tokens/秒；截断：{x['truncated']}。\n\n{x['answer']}\n\n")
print('BENCHMARK READY',flush=True)
