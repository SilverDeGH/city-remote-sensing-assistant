"""Compare proposed ranking with current production ordering on frozen page targets.

Expected page hits measure retrieval, never answer correctness or citation entailment.
"""
import json,time,hashlib
from core import ROOT,Retriever
from retrieval_policy import select_rows
import teaching

questions=[
 ('maximum-likelihood','解释监督分类中的最大似然分类方法及其假设。','分类-变化检测汇总(1).pdf',31,['最大似然','正态']),
 ('water-index-bands','简述NDWI与MNDWI所用波段的区别。','水环境遥感-讲课版-共享(1).pdf',34,['NDWI','MNDWI']),
 ('matrix-axes','如何区分地图分类的用户精度和生产者精度？','260912绿度中文授课版-12学时-共享(1).pdf',89,['精度']),
 ('green-view','比较城市绿地覆盖率与行人绿视率。','260912绿度中文授课版-12学时-共享(1).pdf',345,['绿视率']),
 ('tree-height','利用机载激光雷达估计冠层高度时，DSM和DTM有什么作用？','260912绿度中文授课版-12学时-共享(1).pdf',351,['DSM','DTM']),
 ('thermal-radiance','解释亮温与真实地表温度的差别以及比辐射率的作用。','260925城市热环境中文-授课版-共享(1).pdf',423,['温度']),
 ('linear-mixture','请说明线性光谱混合模型与端元丰度的约束。','261025灰度分节-中文版-授课版9学时-共享(1).pdf',54,['光谱']),
 ('night-lights','比较DMSP-OLS与NPP-VIIRS的夜间灯光观测。','亮度-宜居度中文版-共享.pdf',10,['VIIRS']),
 ('water-optical','说明叶绿素、悬浮颗粒和CDOM对水体遥感反射信号的共同影响。','水环境遥感-讲课版-共享(1).pdf',None,['叶绿素']),
 ('phenology','利用多时相遥感识别农作物类型时，物候信息为什么重要？','农业-水利-国土-共享(1).pdf',None,['作物']),
 ('flood-map','SAR洪水监测怎样区分新增淹水与原有水面？','灾害遥感应用.pdf',None,['水']),
 ('radiometric','什么是辐射分辨率？',None,None,['辐射分辨率']),
]
spec={'purpose':'Frozen retrieval development audit, not final held-out examination. Page targets and keywords are proxies, not factual grades.','cases':[{'id':k,'question':q,'target_file':f,'target_page':p,'keywords':w} for k,q,f,p,w in questions]}
path=ROOT/'benchmarks/suites/retrieval-policy-v1.json'
if path.exists():assert json.loads(path.read_text(encoding='utf-8'))==spec
else:path.write_text(json.dumps(spec,ensure_ascii=False,indent=2),encoding='utf-8')
retriever=Retriever();rank=retriever.reranker.rank;captured={}
def capture(q,rows):
    ranked=rank(q,rows);captured['ranked']=ranked;return ranked
retriever.reranker.rank=capture
report={'spec_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'cases':[]}
for case in spec['cases']:
    q=case['question'];old,seconds=retriever.search(q,4,'简答题');ranked=captured['ranked']
    required=[r for key in teaching.anchor_pages(q) for r in ranked if (r['file'],r['page'])==key]
    anchor=next((r for r in ranked if r['id']==old[0]['id']),None)
    new=select_rows(ranked,anchor,required,4)
    def assess(rows):
        def target(row):
            return (not case['target_file'] or row['file']==case['target_file']) and (case['target_page'] is None or row['page']==case['target_page']) and all(w.lower() in row['text'].lower() for w in case['keywords'])
        ranks=[i+1 for i,r in enumerate(rows) if target(r)]
        return {'target_rank':min(ranks) if ranks else None,'sources':[{'file':r['file'],'page':r['page'],'rerank_score':r['rerank_score'],'text':r['text']} for r in rows]}
    record={**case,'baseline':assess(old),'candidate':assess(new),'retrieval_seconds':seconds}
    report['cases'].append(record)
    (ROOT/'benchmarks/retrieval-policy-comparison.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'id':case['id'],'old':record['baseline']['target_rank'],'new':record['candidate']['target_rank']},ensure_ascii=False),flush=True)
report['summary']={key:{'top1_hits':sum(c[key]['target_rank']==1 for c in report['cases']),'top4_hits':sum(c[key]['target_rank'] is not None for c in report['cases'])} for key in ['baseline','candidate']}
(ROOT/'benchmarks/retrieval-policy-comparison.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report['summary']))
