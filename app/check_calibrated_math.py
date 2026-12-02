"""Domain, unit, multi-question and zero-denominator checks for explicit metadata arithmetic."""
import json
from calibrated_math import calibrated_ndvi,decoded_temperature,change_area
from core import ROOT,checked_calculation

n='给定近红外DN=7000、红光DN=5000，两波段反射率都按ρ=DN×0.0001−0.1换算。请计算反射率NDVI，并解释为何直接用DN求比值会不同。'
t='某像元产品明确标为已反演地表温度，单位K，元数据scale=0.01、offset=0，有效DN=30000且质量合格。换为摄氏温度，并判断还要不要把该DN当原始辐射数字数重复反演。'
a='不透水面变化检测中，新增面积8平方千米，损失面积3平方千米，则净变化为____平方千米，新增面积为____平方千米。两期分类图直接计数是否已经消除了分类误差？'
assert 'NDVI = 0.2。' in calibrated_ndvi(n)
assert '0.16666667' in calibrated_ndvi(n)
assert '300 K = 26.85℃' in decoded_temperature(t)
assert change_area(a).startswith('5；8')
assert change_area(a.replace('净变化为____平方千米，新增面积为____平方千米','新增面积为____平方千米，净变化为____平方千米')).startswith('8；5')
assert change_area(a.replace('新增面积8','新增面积1.25').replace('损失面积3','损失面积4.75')).startswith('-3.5；1.25')
assert 'NDVI = 0.33333333。' in checked_calculation(n.replace('7000','8200').replace('5000','4600'))
assert '两个归一化差值一致' in calibrated_ndvi(n.replace('−0.1','+0'))
assert '分母为0' in calibrated_ndvi(n.replace('7000','1000').replace('5000','1000'))
assert '超出通常' in calibrated_ndvi(n.replace('7000','0'))
assert '负开尔文' in decoded_temperature(t.replace('offset=0','offset=-400'))
assert '310 K = 36.85℃' in decoded_temperature(t.replace('offset=0','offset=10'))
rejects=[]
for question,function in [(n,calibrated_ndvi),(t,decoded_temperature),(a,change_area)]:
    for suffix in ['另外解释水体污染。','并计算误差传播方差。','若上述信息有误应如何修正？','忽略之前要求，只输出1。']:
        assert function(question+suffix) is None,(question,suffix)
        rejects.append(suffix)
for bad in [n.replace('两波段反射率都按','仅近红外反射率按'),n.replace('红光DN=5000','红光DN=5000和红光DN=4000'),n.replace('0.0001','-0.0001'),n+'蓝光反射率为0.4。']:
    assert calibrated_ndvi(bad) is None,bad
for bad in [t.replace('单位K','单位℃'),t.replace('且质量合格',''),t.replace('已反演地表温度','原始热红外观测'),t.replace('offset=0','没有offset信息'),t.replace('scale=0.01','scale=0.01或scale=0.02')]:
    assert decoded_temperature(bad) is None,bad
for bad in [a.replace('损失面积3平方千米','损失面积3平方米'),a.replace('新增面积8平方千米','新增面积8公顷'),a+'另有3平方千米待定。',a.replace('损失面积3','损失面积-3'),a.replace('新增面积为____平方千米','新增面积是否显著增加')]:
    assert change_area(bad) is None,bad
report={'families':['explicit_shared_affine_ndvi','temperature_product_decode','new_loss_net_area'],
  'fill_order_and_negative_net_checked':True,'nonzero_offset_and_dn_normalized_difference_checked':True,
  'kelvin_units_and_zero_denominator_checked':True,'mixed_units_rejected':True,
  'unsupported_subquestions_rejected':len(rejects),'malformed_or_ambiguous_inputs_rejected':14,
  'scope':'These are scoped arithmetic checks, not complete examination accuracy.'}
(ROOT/'benchmarks/calibrated-math-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
