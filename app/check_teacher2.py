"""Regression cases from observed mistakes, including negative controls."""
import json,re
from core import ROOT,review_answer,Retriever
from teaching import select,prompt_excerpt

cases=[
('城市分类精度如何评价？','用户精度（UA，即错分率）仍可能很低。',True),
('城市分类精度如何评价？','UA不是错分率，错分误差=1−UA。',False),
('InSAR三维位移','多时相观测以提供不同几何方向信息。',True),
('InSAR三维位移','同轨多时相不能自动提供不同方向；须独立观测几何。',False),
('InSAR三维位移','必须具备精确DEM，用于剔除地形残差和大气延迟影响。',True),
('InSAR三维位移','DEM不能消除大气延迟。',False),
('设计新增面积方案','配准误差应小于10米。',True),
('设计新增面积方案','应根据原生分辨率和误差传播确定配准精度。',False),
('新增面积变化','构建转移矩阵（混淆矩阵）。',True)]
cases.extend([
('时空融合模型以同一影像训练验证','属于自回归，仅说明训练集拟合。',True),
('时空融合模型以同一影像训练验证','属于数据泄漏，不是独立验证。',False),
('热红外DN转换温度','DN到亮温用T(K)=DN×0.00341802+149。',True),
('热红外DN转换温度','DN×0.00341802+149是已反演地表温度产品的缩放，不是原始亮温反演。',False)])
for q,a,expected in cases:assert bool(review_answer(q,a))==expected,(a,review_answer(q,a))
topics=[('绿地公平性如何考虑人口需求？','green-equity'),('公园可达性如何沿路网计算？','green-access'),('人为热通量有哪些估算方法？','anthropogenic-heat'),('工业热异常如何监测和验证？','industrial-thermal'),('监督分类与非监督分类区别？','classification-basics'),('洪涝淹没如何用SAR监测？','flood-response'),('NDVI变化能否证明作物产量变化？','crop-phenology')]
for q,c in topics:assert c in [x['id'] for x in select(q)],q
assert select('两城区公园面积相同但人口密度不同，能否认定居民享有同等绿地服务？')[0]['id']=='green-equity'
assert any(c['id']=='classification-basics' for c in select('非监督分类将聚类编号命名为地物，并用同批像元计算精度，两个步骤有什么问题？'))
row={'file':'绿度案例.pdf','page':1,'text':'研究表明，老年群体在本市获得较高绿地供给。'}
assert prompt_excerpt(row,'绿地公平性如何考虑人口需求？') is None
assert prompt_excerpt(row,'课件中绿地公平性案例的研究结果如何？')==row['text']
q='震前震后单轨InSAR得到LOS位移，能否恢复三维位移？'
rows,seconds=Retriever().search(q,5)
assert rows and all(re.search(r'InSAR|干涉|雷达|SAR|LOS|视线|形变|解缠',x['text'],re.I) for x in rows)
report={'known_error_and_negative_controls':len(cases),'new_topic_selection':len(topics),'case_findings_not_generalized':True,'explicit_case_question_keeps_original_excerpt':True,'insar_sources':[{'file':x['file'],'page':x['page']} for x in rows],'search_seconds':seconds}
(ROOT/'benchmarks/teacher2-regression.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
