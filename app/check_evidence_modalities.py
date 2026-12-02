"""Same word 'scattering' must not make optical physics support SAR conclusions."""
from teaching import evidence_relevant,select
from source_evidence import prepare

q='洪灾后SAR影像里出现低后向散射区，淹水建筑区散射增强，应如何解释？'
optical='水体的光谱特性主要表现为体散射。体散射在介质内部产生。'
radar='SAR开阔水面通常具有低后向散射，城市淹水可受建筑双次散射影响。'
assert not evidence_relevant(q,optical)
assert evidence_relevant(q,radar)
assert evidence_relevant(q,'SAR影像能够表征雷达散射信息。')
assert not evidence_relevant('分析sar水面响应。',optical)
assert evidence_relevant('讨论SARS疾病与水环境。',optical)
assert evidence_relevant('比较光学和SAR水体监测的差异。',optical)
assert evidence_relevant('解释光学水体信号。',optical)
assert not prepare(q,[{'label':'S1','file':'water.pdf','page':13,'text':optical,'extraction':'原生文字'}])
assert 'flood-response' in [c['id'] for c in select(q)]
assert 'fusion-validation' in [c['id'] for c in select('一个时空融合模型在训练日期拟合很好，如何检验未见日期的泛化能力？')]
print('Optical/radar counterexamples and flood/fusion topic recall passed.')
