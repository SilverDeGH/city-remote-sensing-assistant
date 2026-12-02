"""Use actual failing answers and correct counterexamples to check narrow concept warnings."""
import json
from core import ROOT,review_answer
from teaching import bank

run=json.loads((ROOT/'benchmarks/course-suite-transfer33-standard.json').read_text(encoding='utf-8'))
rows={r['id']:r for r in run['results']}
for case_id,needle in [('bare-soil-ndbi','NDBI波段核对'),('water-high-r2-transfer','模型适用性核对')]:
    row=rows[case_id];found=review_answer(row['question'],row['answer'])
    assert any(needle in note for note in found),(case_id,found)

q='叶绿素经验模型能否跨湖推广？'
correct=[
 '不能仅凭经验模型这个名称就说它没有物理依据。须做跨湖独立验证。',
 '经验模型也可以使用物理启发变量，但其跨水体适用性需独立验证。',
 '不能认定该模型不具备跨水体泛化能力，需要独立实测检验。',
 '不能证明它没有跨水体泛化能力。',
 '没有足够证据证明模型不具备跨水体泛化能力。',
 '单湖模型未经独立验证，不能认定可直接推广；高R²也不能证明一定不能推广。'
]
for text in correct:assert not review_answer(q,text),(text,review_answer(q,text))
assert review_answer(q,'单一湖泊训练的经验模型不具备跨水体泛化能力。')
assert not review_answer('NDBI提取建筑有何局限？','NDBI使用短波红外与近红外，裸土和建筑可能混淆；可见光和纹理可作为额外特征。')
assert not review_answer('如何用可见光和纹理分类城市地物？','可见光高反射可能导致裸土和建筑混淆。')
assert any('NDBI响应核对' in n for n in review_answer('解释NDBI。','该指数利用建筑材料在SWIR波段的强吸收特性，对不透水面敏感。'))
assert any('传感器波段核对' in n for n in review_answer('RGB能算NDBI吗？','该指数需多光谱数据支持，如Landsat等卫星的TIRS或SWIR波段。'))
assert not review_answer('解释NDBI。','NDBI高值不能归因于SWIR强吸收。TIRS不是NDBI所需短波红外来源，需使用OLI的NIR和SWIR。')
cards={c['id']:c for c in bank()['cards']}
assert 'NDBI=(SWIR1−NIR)/(SWIR1+NIR)' in cards['impervious']['lesson']
assert any(r['page']==128 and '热环境' in r['file'] for r in cards['impervious']['course_refs'])
assert '不能保证无系统偏差' in cards['water-optics']['lesson']
report={'previous_failures_detected':2,'formula_and_sensor_errors_detected':2,'correct_counterexamples_not_flagged':len(correct)+3,
 'explicit_ndbi_bands_and_course_formula_ref':True,'source':'Stored real failing answers; warnings remain known-pattern checks only.'}
(ROOT/'benchmarks/concept-review-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
