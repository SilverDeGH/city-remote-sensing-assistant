"""Observed arithmetic/sensor errors and scope/negation counterexamples."""
import json
from core import review_answer,ROOT

q='辐射分辨率与量化位数有什么关系？'
assert any('65536' in n for n in review_answer(q,'理想b位有2^b个等级，如16位对应256种等级。'))
assert any('4096' in n for n in review_answer(q,'12位量化可表示256个量化等级。'))
for text in ['16位对应65536种等级。','8位对应256个灰度等级。',
             '16位对应256种等级是错误说法。','16位影像实际只使用256种等级。',
             '16位有效量化对应256种等级。','16位整数范围为0到65535。']:
    assert not review_answer(q,text),(text,review_answer(q,text))
q='Sentinel-2数据如何计算NDBI？'
assert any('B4是红光' in n for n in review_answer(q,'Sentinel-2近红外波段B4，短波红外为B11。'))
assert not review_answer(q,'Sentinel-2的B4不是近红外，而是红光。NDBI使用SWIR1和NIR。')
assert not review_answer(q,'Sentinel-2近红外B8与短波红外B11需统一网格。')
assert not review_answer('Landsat的近红外波段是什么？','Landsat 5的B4是近红外。')
assert not review_answer(q,'Landsat 5的B4是近红外；SWIR与NIR用于NDBI。')
run=json.loads((ROOT/'benchmarks/course-suite-wide39-standard.json').read_text(encoding='utf-8'))
observed=next(r for r in run['results'] if r['id']=='radiometric-bit-depth')
assert any('65536' in n for n in review_answer(observed['question'],observed['answer']))
assert not review_answer('量化等级如何计算？','16位对应，等级。')
print('Explicit quantization and Sentinel-2 claim checks passed; scope and negation preserved.')
