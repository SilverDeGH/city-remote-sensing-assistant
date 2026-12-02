import json,time,statistics
from core import ROOT,Retriever,checked_ndvi

cases=[
('归一化植被指数NDVI是什么？','名词解释'),
('什么是绿视率？','名词解释'),
('比较绿地覆盖率与绿视率的差异。','简答题'),
('地表温度与亮温有什么区别？','简答题'),
('简述城市地表热岛与大气热岛的区别。','简答题'),
('地表温度降尺度的目的与方法。','简答题'),
('什么是混合像元与光谱解混？','名词解释'),
('设计一个利用遥感评价城市绿地对热环境缓解作用的研究方案，说明数据、指标、技术流程和需要控制的因素。','综合题'),
('Landsat 8热红外传感器的波段有哪些？','简答题'),
('热红外遥感中发射率与反照率是同一个概念吗？','简答题'),
]
r=Retriever()
assert r.reranker is not None,r.rerank_error
out=[]
for question,kind in cases:
    old,t0=r.search(question,5,kind,rerank=False)
    new,t1=r.search(question,5,kind,rerank=True)
    result={'question':question,'kind':kind,'before_seconds':t0,'after_seconds':t1,'before':old,'after':new}
    out.append(result)
    print(json.dumps({'question':question,'before_seconds':t0,'after_seconds':t1,'before_top':[(x['file'],x['page']) for x in old[:2]],'after_top':[(x['file'],x['page']) for x in new[:2]]},ensure_ascii=False),flush=True)
math_cases=[
('近红外反射率为0.6，红光反射率为0.2，NDVI是多少？','0.5'),
('近红外反射率为0.2，红光反射率为0.6，NDVI是多少？','-0.5'),
('近红外反射率为0，红光反射率为0，NDVI是多少？',None),
('近红外反射率为10，红光反射率为0.2，NDVI是多少？',None),
('近红外反射率为0.6e-2，红光反射率为0.2，NDVI是多少？',None),
('近红外反射率为60%，红光反射率为20%，NDVI是多少？',None),
('近红外反射率为0.6，红光反射率为0.2，NDVI并计算EVI。',None),
('NDVI公式在什么情况下不适用？',None),
('近红外反射率为0.4，红光反射率为0.2，NDVI是多少？','≈ 0.333333'),
]
for question,expected in math_cases:
    got=checked_ndvi(question)
    assert (got is None if expected is None else got is not None and expected in got),(question,expected,got)
summary={'note':'检索来源与耗时的前后对照；不等于答案准确率。边界计算测试只验证受支持输入及拒绝误用。','reranker':'Xenova/bge-reranker-base ONNX quantized','cases':len(out),'mean_before_seconds':statistics.mean(x['before_seconds'] for x in out),'mean_after_seconds':statistics.mean(x['after_seconds'] for x in out),'calculation_boundary_cases_passed':len(math_cases),'results':out}
(ROOT/'benchmarks/reranker-comparison.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in summary.items() if k!='results'},ensure_ascii=False),flush=True)
