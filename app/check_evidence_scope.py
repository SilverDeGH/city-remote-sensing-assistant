"""Task collisions and mixed-task source preservation, beyond one known answer."""
import json,sys
from core import ROOT
from evidence_scope import assess,candidate_messages

temporal_questions=[
 '时空融合模型如何评价未见日期的重建质量？',
 '怎样以独立时相检验STARFM的变化区预测？',
 'Evaluate spatiotemporal fusion on held-out dates.',
 'GLOSTFM在新增建筑区域的时序表现怎样独立检验？',
]
other_sources=[
 'PanDiff采用WorldView-2测试WorldView-3训练模型的泛化性能。',
 '全色锐化在空间细节保持与多光谱一致性间折衷。',
 'RSPrompt利用同义词正则化处理遥感场景分类的类名变化。',
 '视觉语言遥感提示学习可以做少样本遥感场景分类。',
 '监督分类使用带类别标签的训练样本建立分类规则。',
 '最大似然分类根据类条件概率分布判别地物类别。',
]
for question in temporal_questions:
    for source in other_sources:assert not assess(question,source)['compatible']
    for source in ['时空融合必须留出完整预测日期进行验证。','STARFM与全色融合的输入时相存在区别。','使用独立参考数据评价偏差与误差。']:
        assert assess(question,source)['compatible']
for question in ['比较时空融合与全色锐化的验证差异。','RSPrompt的同义词正则化如何帮助遥感场景分类？','概述影像融合模型的泛化验证。']:
    for source in other_sources:assert assess(question,source)['compatible']
saved=json.loads((ROOT/'benchmarks/focused-context-stage12.json').read_text(encoding='utf-8'))
changed=[]
for case in saved['results']:
    messages,budget,decisions=candidate_messages(case['question'],'综合题',case['rows'])
    baseline=next(v for v in case['variants'] if v['variant']=='baseline')
    assert messages[0]==baseline['messages'][0]
    if case['id']=='fusion-generalization-design':
        assert not decisions[4]['compatible'] and not decisions[5]['compatible']
        assert '[S5]' not in messages[1]['content'] and '[S6]' not in messages[1]['content']
        assert '[S1]' in messages[1]['content'] and '[T1]' in messages[1]['content']
        changed.append(case['id'])
    else:assert messages==baseline['messages'],case['id']
from teaching import select,evidence_relevant
selected=select('评价STARFM对城市拆迁和新建地块的预测，训练样本内RMSE很小。如何避免泄漏并检验未见日期？')
assert 'fusion-validation' in [c['id'] for c in selected]
assert 'classification-basics' not in [c['id'] for c in selected]
assert 'classification-basics' in [c['id'] for c in select('监督分类的训练样本如何选取，怎样独立验证？')]
assert evidence_relevant('比较时空融合与监督分类的验证。','监督分类使用类别标签。')
assert not evidence_relevant(temporal_questions[0],other_sources[0])
out={'cross_task_negative_pairs':len(temporal_questions)*len(other_sources),'compatible_or_generic_pairs':12,'mixed_or_other_task_pairs':3*len(other_sources),
     'only_targeted_prompt_changed_in_eight_case_fixture':changed,'source_rows_not_modified':True,
     'teacher_task_isolation':True,'full_factual_verification':False,'production_enabled':True}
label=sys.argv[1] if len(sys.argv)>1 else 'stage13-production'
assert label.replace('-','').isalnum()
(ROOT/'benchmarks'/('evidence-scope-check-'+label+'.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(out,ensure_ascii=False))
