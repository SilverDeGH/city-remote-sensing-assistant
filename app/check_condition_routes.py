"""Value sweeps and adversarial scope controls for two bounded answer routes."""
import json
from core import ROOT,checked_calculation
from prerequisite_answer import answer
from teaching import public,select

for bits,expected in [(1,2),(3,8),(8,256),(10,1024),(12,4096),(16,65536),(24,16777216),(32,4294967296)]:
    q=f'理想{bits}位量化最多可以表示多少个灰度等级？'
    result=checked_calculation(q);assert result is not None,q
    assert f'2^{bits}={expected}' in result,result
for q in ['12位量化间隔是多少？','12位量化辐射范围0到1，求量化间隔。',
          '8位量化与12位量化哪个更精确？','16位输出文件，其中只有8位有效量化，解释精度。',
          '12位量化，求信息熵。','12位量化是否保证分类准确？','16位量化噪声的方差是多少？',
          '16位量化等级是多少，并解释最大似然分类。','理想12.5位量化表示多少等级？',
          '理想0位量化有多少等级？','理想64位量化表示多少等级？',
          '12位量化的最大编码值是多少？']:
    assert checked_calculation(q) is None,q
unknown='一幅未说明产品级别、单位及缩放参数的热红外影像，某像元DN为37281，其摄氏温度应填____。能否直接使用其他温度产品的缩放系数？'
cards=public(select(unknown));text=answer(unknown,cards)
assert text and text.startswith('无法确定；不能直接套用'),text
for dn in ['0','1','65535','999999']:
    changed=unknown.replace('37281',dn);assert answer(changed,public(select(changed))).startswith('无法确定')
for q in [unknown+'并设计城市热暴露研究方案。',unknown+'判断是否发生火灾。',
          unknown.replace('37281','37281.5'),unknown+'另一个像元DN为100。',
          unknown.replace('未说明','已说明'),unknown.replace('热红外','多光谱'),
          'Landsat Collection 2 Level-2 ST_B10像元DN=45000，请计算摄氏温度。']:
    assert answer(q,public(select(q))) is None,q
assert answer(unknown,[]) is None
run=json.loads((ROOT/'benchmarks/suites/course-wide-v1.json').read_text(encoding='utf-8'))
for case in run['cases']:
    if case['id']=='radiometric-bit-depth':assert '65536' in checked_calculation(case['question'])
    if case['id']=='unknown-temperature-units':assert answer(case['question'],public(select(case['question']))).startswith('无法确定')
print('Quantization value sweep, missing-product diagnosis and extra-clause/known-product controls passed.')
