"""Boundary tests for a deterministic answer to fully specified validation cases."""
import json,sys
from pathlib import Path
from core import ROOT
from validation_design import answer

card=[{'id':'fusion-validation','title':'时空融合独立验证','content':'仅用F(t)评价预测，按目标日期和变量检查'}]
prefix='任务为时空融合，估计2021年6月18日的精细地表反射率。测试参考为2021年7月18日的精细地表反射率。'
facts='空间支持、样本位置、有效数据掩膜及其他条件均已匹配。'
prompt='请分开回答：这份参考是否与被测预测保持信息隔离？它能否直接检验指定目标？'
cases=[
 (prefix+'测试参考既未用于拟合，也未用于调参，更未作为被测预测的输入；其唯一用途是预测结束后的误差评价。'+facts+prompt,True,False),
 ('任务为地表温度反演，估计2021年6月18日的地表温度。测试参考为2021年6月18日的独立测得并校正发射率的地表温度。测试参考既未用于拟合，也未用于调参，更未作为被测预测的输入。'+facts+prompt,True,True),
 (prefix+'测试参考已用于选择该模型的超参数；未用于拟合，也未直接作为本次预测输入。'+facts+prompt,False,False),
 ('任务为叶绿素遥感反演，估计2021年6月18日的叶绿素a浓度。测试参考为2021年7月18日的悬浮物浓度。测试参考已直接作为本次被测预测的输入；未用于模型拟合或调参。'+facts+prompt,False,False),
]
for q,isolated,comparable in cases:
 result=answer(q,card);assert result
 assert f'信息隔离：{"通过" if isolated else "不通过"}' in result,result
 assert f'目标可比性：{"通过" if comparable else "不通过"}' in result,result
assert answer(prefix+'测试参考未用于拟合或作为输入。'+facts+prompt,card) is None
assert answer(prefix+'测试参考既未用于拟合，也未用于调参，更未作为被测预测的输入。'+prompt,card) is None
assert answer('时空融合使用C(t)、C(r)、F(r)估计F(t)，预测日粗影像可以作为输入，测试日期的真值应独立。',card) is None
assert answer('请判断时空融合的验证设计是否合理？',card) is None
assert answer('任务为时空融合，估计2021年6月18日的精细地表反射率。测试参考为2021年7月18日的精细地表反射率。测试参考未用于拟合，也未用于调参，更未作为被测预测的输入。空间支持、样本位置、有效数据掩膜及其他条件均已匹配。'+prompt,card) is not None
from unittest.mock import patch
import server
server.state['warmed']=False
v=answer(cases[0][0],card)
with patch.object(server.http,'post',side_effect=AssertionError('deterministic route must not call model')):
 from answer_engine import AnswerEngine
 direct=lambda d:{'label':'S1','file':'fixture.pdf','page':1,'text':'fixture','source_type':'课件','extraction':'原生文字'}
 class NoVerbatim:
  pages=[]
  def lookup(self,*args):return None
 engine=AnswerEngine(lambda:NoVerbatim(),lambda q,k:([],.01),server.http,server.state,server.cancel_generation,direct)
 events=list(engine.single(cases[0][0],'简答题','标准','标准参考'))
 assert events[-1]['protocol_checked'] and ''.join(e.get('text','') for e in events)=='\n'.join(v.splitlines())
report={'fully_specified_cases':len(cases),'unknown_or_open_scope_falls_back':True,'does_not_call_generation_model':True,'abstains_without_complete_comparability_conditions':True,'general_fusion_input_roles_fall_back':True,'exam_accuracy':None}
(ROOT/'benchmarks/validation-design-check-stage15.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
