import json,time,sys
from core import ROOT,Retriever
cases=[
 ('归一化植被指数NDVI是什么？','名词解释',['NDVI','植被指数']),
 ('城市绿度空间的内涵是什么？','名词解释',['绿度','植被']),
 ('什么是绿视率？','名词解释',['绿视率']),
 ('比较绿地覆盖率与绿视率的差异。','简答题',['覆盖率','绿视率']),
 ('城市绿地可达性应该如何评价？','简答题',['可达性']),
 ('如何评价城市绿地公平性？','综合题',['公平性']),
 ('植被的三维信息如何利用遥感提取？','简答题',['三维','植被']),
 ('地表温度与亮温有什么区别？','简答题',['亮温','地表温度']),
 ('解释城市热岛效应。','名词解释',['热岛']),
 ('地表温度降尺度的目的与方法。','简答题',['降尺度']),
 ('人为热通量如何估算？','综合题',['人为热']),
 ('工业热异常的遥感监测流程。','综合题',['工业','热']),
 ('城市灰度空间是什么？','名词解释',['灰度']),
 ('解释不透水面的概念及其提取方法。','简答题',['不透水']),
 ('什么是混合像元与光谱解混？','名词解释',['混合像元','解混']),
 ('比较监督分类和非监督分类。','简答题',['监督分类']),
 ('遥感变化检测的主要方法有哪些？','简答题',['变化检测']),
 ('夜间灯光数据可以用于哪些城市研究？','简答题',['夜间灯光']),
 ('水环境遥感监测主要关注哪些参数？','综合题',['水质','叶绿素','悬浮']),
 ('地震灾害遥感监测能提供哪些信息？','简答题',['地震']),
]
r=Retriever();results=[]
for question,kind,keywords in cases:
    rows,seconds=r.search(question,5,kind)
    text=' '.join(x['text'] for x in rows)
    hits=[k for k in keywords if k.lower() in text.lower()]
    results.append({'question':question,'kind':kind,'seconds':seconds,'keyword_hits':hits,'expected_keywords':keywords,'keyword_hit':bool(hits),'top_sources':[{'file':x['file'],'page':x['page'],'text':x['text']} for x in rows]})
    print(f'{len(results)}/{len(cases)} {seconds}s hits={hits}',flush=True)
out={'note':'仅为检索关键词与人工复核用的来源记录，不是模型答案准确率评估。','cases':len(results),'keyword_hit_cases':sum(x['keyword_hit'] for x in results),'results':results}
(ROOT/'benchmarks/retrieval.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in out.items() if k!='results'},ensure_ascii=False))
