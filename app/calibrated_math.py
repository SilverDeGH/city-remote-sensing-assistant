"""Explicit-input arithmetic with complete-clause gating, never arbitrary code evaluation.

Parameters come from the question, not from guessed sensor/product defaults.
Unrecognized subquestions fall back to the complete answer path.
"""
import re
from decimal import Decimal,localcontext
from exam_math import covered

NUMBER=r'(?:\d+(?:\.\d+)?|\.\d+)'
SIGNED=r'[+\-]?'+NUMBER
BLANK=r'(?:_{2,}|[—－]{2,}|[（(]\s*[）)])'

def normalized(text):
    return text.replace('−','-').replace('－','-').replace('×','*').replace('＝','=').replace('：',':').replace('ρ','rho')

def value(text,pattern):
    matches=re.findall(pattern,text,re.I)
    if len(matches)!=1 or len(matches[0])>20:return None
    return Decimal(matches[0])

def fmt(number):
    s=format(number,'f')
    return s.rstrip('0').rstrip('.') if '.' in s else s

def ratio(number):
    return fmt(number.quantize(Decimal('.00000001')))

def calibrated_ndvi(question):
    q=normalized(question)
    if len(q)>360 or 'NDVI' not in q.upper():return None
    # This route explicitly requires the same affine calibration for both bands.
    shared=r'两波段(?:的)?反射率(?:都|均|共同)?按'
    if not re.search(shared,q):return None
    nir=r'近红外(?:波段)?\s*DN\s*=\s*('+NUMBER+r')'
    red=r'(?<!外)红光(?:波段)?\s*DN\s*=\s*('+NUMBER+r')'
    affine=r'rho\s*=\s*DN\s*\*\s*('+NUMBER+r')\s*([+\-])\s*('+NUMBER+r')'
    n,r=value(q,nir),value(q,red)
    formulas=re.findall(affine,q,re.I)
    if n is None or r is None or len(formulas)!=1:return None
    raw_scale,sign,raw_offset=formulas[0]
    if max(len(raw_scale),len(raw_offset))>20:return None
    scale=Decimal(raw_scale);offset=Decimal(raw_offset)*(1 if sign=='+' else -1)
    if scale<=0:return None
    words=['给定','给出','近红外','红光','两波段','反射率','都','均','共同','相同','按','换算',
      '请','计算','NDVI','并','解释','说明','为什么','为何','直接','用','求','归一化差值','比值','会','不同',
      '的','为','是','与','和','有','何','区别','再','比较','结果','偏移','影响','其','标定','DN']
    if not covered(q,[nir,red,affine],words):return None
    with localcontext() as ctx:
        ctx.prec=80
        a=n*scale+offset;b=r*scale+offset
        if not (0<=a<=1 and 0<=b<=1):
            return f'按题设标定得到近红外反射率{fmt(a)}、红光反射率{fmt(b)}，至少一项超出通常0–1的物理反射率范围。应先核对参数、单位和产品质量，不能将其直接当作可靠的有效反射率作答。'
        if a+b==0:return '按题设标定后两波段反射率之和为0，NDVI分母为0，不能给出有效NDVI。'
        ndvi=(a-b)/(a+b)
        direct='分母为0，未定义' if n+r==0 else ratio((n-r)/(n+r))
        return (f'NDVI = {ratio(ndvi)}。\n\n'
          f'题设标定：近红外反射率 = {fmt(n)}×{fmt(scale)}+({fmt(offset)}) = {fmt(a)}；'
          f'红光反射率 = {fmt(r)}×{fmt(scale)}+({fmt(offset)}) = {fmt(b)}。\n\n'
          f'NDVI = ({fmt(a)}−{fmt(b)})/({fmt(a)}+{fmt(b)}) = {ratio(ndvi)}。\n\n'
          f'直接用DN做归一化差值：(DN_NIR−DN_R)/(DN_NIR+DN_R) = {direct}；这不同于单纯的DN_NIR/DN_R。\n\n'
          +('本题加性偏移为0，共同乘法系数可以约去，因此两个归一化差值一致。' if offset==0 else '本题加性偏移非零，不能像共同乘法系数那样约去，须先按题设标定。')
          +'\n参数取自题设，数值由程序核算；显示值按需四舍五入到8位小数。')

def decoded_temperature(question):
    q=normalized(question)
    if len(q)>360 or '已反演地表温度' not in q:return None
    if not re.search(r'质量合格|已通过质量筛选',q):return None
    unit=r'单位\s*(?:为|是|=)?\s*K(?![A-Za-z])'
    if not re.search(unit,q,re.I):return None
    patterns=[r'scale\s*=\s*('+SIGNED+r')',r'offset\s*=\s*('+SIGNED+r')',r'(?:有效)?DN\s*=\s*('+NUMBER+r')']
    scale,offset,dn=[value(q,p) for p in patterns]
    if any(x is None for x in [scale,offset,dn]) or scale<=0:return None
    words=['某像元','某','像元','产品','明确','标为','已反演地表温度','元数据','有效','且','质量合格','已通过质量筛选',
      '换为','换算为','换算','摄氏温度','摄氏度','并','判断','还','要不要','是否','需要','需','将','把','该','当',
      '原始辐射数字数','原始辐射DN','重复反演','重复','反演','说明','请','计算','结果','的','为','是','和','及','与','到','成','DN']
    if not covered(q,patterns+[unit],words):return None
    with localcontext() as ctx:
        ctx.prec=80
        kelvin=dn*scale+offset
        if kelvin<0:return '按题设解码得到负开尔文温度，不能作为有效热力学温度；请核对产品参数、单位和有效数据标记。'
        celsius=kelvin-Decimal('273.15')
        return (f'{fmt(kelvin)} K = {fmt(celsius)}℃。\n\n'
          f'按题设元数据解码：T(K) = DN×scale+offset = {fmt(dn)}×{fmt(scale)}+({fmt(offset)}) = {fmt(kelvin)} K。\n\n'
          f'T(℃) = {fmt(kelvin)}−273.15 = {fmt(celsius)}℃。\n\n'
          '题目明确这是已反演地表温度且质量合格，因此只按所给元数据解码，不应把存储DN当原始辐射数字数重复进行辐射亮度、亮温和地表温度反演。'
          '\n缩放、偏移与单位均来自题设，没有套用其他产品的固定参数；数值由程序核算。')

def change_area(question):
    q=normalized(question)
    if len(q)>360 or not re.search('不透水面|变化检测',q):return None
    unit=r'(?:平方千米|平方公里|平方[米]|km[²2]|m[²2]|公顷)'
    new=r'新增面积\s*(?:为|是|=)?\s*('+NUMBER+r')\s*('+unit+r')'
    lost=r'损失面积\s*(?:为|是|=)?\s*('+NUMBER+r')\s*('+unit+r')'
    ns,ls=re.findall(new,q,re.I),re.findall(lost,q,re.I)
    if len(ns)!=1 or len(ls)!=1:return None
    if max(len(ns[0][0]),len(ls[0][0]))>20:return None
    aliases={'平方公里':'平方千米','km²':'平方千米','km2':'平方千米','m²':'平方米','m2':'平方米'}
    units=[aliases.get(u.lower(),u) for _,u in ns+ls]
    if units[0]!=units[1]:return None
    actual_units=[aliases.get(u.lower(),u) for u in re.findall(unit,q,re.I)]
    if any(u!=units[0] for u in actual_units):return None
    blank=r'(净变化|新增面积)(?:面积)?\s*(?:为|是|=)?\s*'+BLANK
    order=re.findall(blank,q)
    if len(order)!=2 or set(order)!={'净变化','新增面积'}:return None
    words=['不透水面','变化检测','中','则','净变化','新增面积','面积','两期分类图','直接计数','直接','计数',
      '是否','已经','已','消除','了','分类误差','分类','误差','并','说明','解释','请','为','是','与','和','的']
    if not covered(q,[new,lost,blank,unit],words):return None
    n,l=Decimal(ns[0][0]),Decimal(ls[0][0])
    with localcontext() as ctx:
        ctx.prec=60
        net=n-l
    vals={'净变化':net,'新增面积':n};u=units[0]
    return ('；'.join(fmt(vals[key]) for key in order)+f'（依题目空格顺序，单位均为{u}）。\n\n'
      f'净变化 = 新增−损失 = {fmt(n)}−{fmt(l)} = {fmt(net)}{u}；新增面积仍为{fmt(n)}{u}，两者不能混淆。\n\n'
      '两期分类图直接计数得到地图面积，尚未自动消除分类误差。应以独立参考样本验证变化与未变化类别，按适当抽样设计评估错漏分，估计校正面积及置信区间；面积测量还须使用合适的投影或像元面积。\n数值由程序核算，面积关系为通用变化检测知识。')

def calculate(question):
    return calibrated_ndvi(question) or decoded_temperature(question) or change_area(question)
