"""Exact spans, antecedents, unrelated/case exclusions and explicit case preservation."""
import hashlib
from focused_context import build

def row(text,page=1):return {'file':'course.pdf','page':page,'text':text,'source_type':'课件'}
text='本研究在某研究区采用MODIS8天数据，最终提取精度为95%。温度产品的重采样不创造新的独立热观测，也不改变原有温度物理量。'
context,records=build('说明温度产品重采样的物理意义。',[row(text)],teacher=True)
assert records and '95%' not in context and 'MODIS8天' not in context and '不创造新的独立热观测' in context
for r in records:
    assert text[r['start']:r['end']]==r['text']
    assert hashlib.sha256(r['text'].encode()).hexdigest()==r['sha256']
context,records=build('解释NDVI的波段要求。',[row('火山活动会产生地震波，相关异常需要独立观测进行验证。')])
assert not records and '不得编造' in context
text='NDVI使用近红外与红光反射率进行计算。其分母为零时NDVI没有定义，不能给出有效数值。'
context,records=build('NDVI分母为零时能否给数值？',[row(text)])
assert records and 'NDVI使用近红外' in context and '没有定义' in context
context,records=build('复述课件中的MODIS案例。',[row('本研究采用MODIS8天产品，通过独立验证报告实验结果。')])
assert 'MODIS8天' in context and all(r['case_passthrough'] for r in records)
context,records=build('解释洪灾SAR散射。',[row('水体的光谱特性主要表现为体散射，在介质内部发生光学散射。')])
assert not records
print('Focused context exact spans, qualifications, case requests and modality controls passed.')
