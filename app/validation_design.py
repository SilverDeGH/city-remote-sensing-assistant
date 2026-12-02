"""Deterministic audit for fully specified two-axis validation questions.

This narrow route is deliberately inactive when use, date, variable, or spatial
comparability facts are missing. It is not a general research-method verifier.
"""
import re

DATE=r'(?:20\d{2}\s*年(?:\s*\d{1,2}\s*月(?:\s*\d{1,2}\s*日)?)?)'
MEASURES={
 'fine-reflectance':r'(?:精细|高空间分辨率|高分辨率)?\s*(?:地表)?反射率',
 'surface-temperature':r'(?:地表温度|LST)',
 'air-temperature':r'(?:空气温度|气温)',
 'chlorophyll':r'(?:叶绿素\s*a\s*浓度|叶绿素a|叶绿素浓度)',
 'suspended-solids':r'(?:悬浮物浓度|悬浮物)',
 'gdp':r'(?:地区生产总值|GDP)',
 'nightlight':r'(?:夜光辐射亮度|夜间灯光辐亮度|夜光亮度)',
}

def _date_after(text,pattern):
    match=re.search(pattern+r'[^。\n]{0,50}?('+DATE+r')',text,re.I)
    return re.sub(r'\s+','',match.group(1)) if match else None

def _measure_after(text,pattern):
    match=re.search(pattern+r'[^。\n]{0,65}',text,re.I)
    if not match:return None
    fragment=match.group(0)
    hits=[key for key,alias in MEASURES.items() if re.search(alias,fragment,re.I)]
    return hits[0] if len(hits)==1 else None

def _reference_use(question):
    q=re.sub(r'\s+','',question)
    reference=r'(?:测试参考|测试真值|独立参考|参考真值|留出真值|最终真值|验证参考|参考数据|测试集)'
    use=r'(?:拟合|训练|调参|超参数|模型选择|预测输入|本次被测预测的输入)'
    positive=False
    for match in re.finditer(reference,q):
        fragment=q[match.end():match.end()+100]
        for used in re.finditer(r'(?:用于|参与|作为)',fragment):
            prefix=fragment[max(0,used.start()-8):used.start()]
            if re.search(r'(?:未|没有|并非|不是|不曾|不再)$',prefix):continue
            if re.search(use,fragment[used.end():used.end()+45]):positive=True;break
        if positive:break
    negative_fit=bool(re.search(reference+r'[^。\n]{0,55}未用于拟合',q))
    negative_tune=bool(re.search(reference+r'[^。\n]{0,80}(?:未用于调参|未用于选择[^。\n]{0,10}超参数)',q))
    negative_input=bool(re.search(reference+r'[^。\n]{0,110}(?:未作为[^。\n]{0,25}输入|未直接作为[^。\n]{0,25}输入|未作为本次[^。\n]{0,35}输入|未作为被测预测的输入)',q))
    exhaustive_negative=negative_fit and negative_tune and negative_input
    if positive:return False,'测试参考已用于拟合、模型选择或本次预测输入，不能再用于证明该次预测的独立性。'
    if exhaustive_negative:return True,'测试参考未用于拟合、调参或本次预测输入，仅供预测后评价，符合信息隔离条件。'
    return None,None

def answer(question,teacher_cards):
    if len(question)>1800 or not re.search(r'信息隔离|独立验证|独立测试',question):return None
    if not re.search(r'目标可比性|日期.*变量|分别(?:判断|回答)|分开回答',question):return None
    target_pattern=r'(?:预测(?:目标)?|估计|目标)(?:日期|为|是)?'
    reference_pattern=r'(?:测试参考|测试真值|独立参考|参考真值|留出真值|最终真值|验证参考|参考数据)\s*(?:为|是|：|:)?'
    target_date=_date_after(question,target_pattern)
    reference_date=_date_after(question,reference_pattern)
    target_measure=_measure_after(question,target_pattern)
    reference_measure=_measure_after(question,reference_pattern)
    other_conditions=bool(re.search(r'(?:空间支持|空间范围|样本位置|有效数据掩膜|观测条件|其他条件)[^。\n]{0,45}(?:均已匹配|已经匹配|完全匹配|一致)',question))
    if not all([target_date,reference_date,target_measure,reference_measure,other_conditions]):return None
    isolation,reason=_reference_use(question)
    if isolation is None:return None
    date_match=target_date==reference_date
    measure_match=target_measure==reference_measure
    comparable=date_match and measure_match
    details=[]
    if not date_match:details.append(f'参考日期/年度为{reference_date}，目标为{target_date}，时间不匹配。')
    if not measure_match:details.append('参考变量与预测目标不同，不能直接互作真值。')
    if comparable:comparison='日期/年度、目标变量以及题目明确给出的空间与观测条件均匹配，可直接检验指定目标。'
    else:comparison=''.join(details)+'不能仅凭空间或其他条件匹配来消除日期或变量错配。'
    source=next((i for i,c in enumerate(teacher_cards,1) if re.search(r'独立|验证|评价',c.get('title','')+' '+c.get('content',''))),None)
    citation=f' [T{source}]' if source else ''
    return (f'信息隔离：{"通过" if isolation else "不通过"}。{reason}{citation}\n'
            f'目标可比性：{"通过" if comparable else "不通过"}。{comparison}{citation}\n'
            '信息使用独立性与目标匹配是两个分别核查的条件；一项通过不能替代另一项。')
