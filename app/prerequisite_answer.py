"""Bounded missing-product diagnosis; never convert unidentified DN to temperature."""
import re
from exam_math import covered

def answer(question,cards):
    if len(question)>300:return None
    missing=r'(?:未说明|未给出|未提供|未知)(?:产品级别|处理级别|产品类型|产品名称)'
    if not re.search(missing,question) or not re.search('热红外',question):return None
    if not ('单位' in question and re.search('缩放参数|缩放系数',question)):return None
    dn=r'(?<![A-Za-z])DN(?:值)?\s*(?:为|是|=|：|:)\s*(\d{1,6})(?![\d.])'
    if len(re.findall(dn,question,re.I))!=1:return None
    words=['填空','说明依据','说明','依据','一幅','影像','某像元','像元','某','的','其','为','是','应填',
      '未说明','未给出','未提供','未知','产品级别','处理级别','产品类型','产品名称','及','单位','和','与',
      '缩放参数','缩放系数','热红外','摄氏温度','摄氏度','温度','能否','是否','可以','直接','使用','套用',
      '其他','另一','某一','温度产品','产品','请','并','解释','为什么','为何','不能','得到','确定','计算',
      '换算','求','是多少','多少','应','填','需要','核查','补充','哪些','信息','数据','才能']
    if not covered(question,[dn,r'_{2,}'],words):return None
    label=next((f'T{i}' for i,c in enumerate(cards,1) if c['id']=='thermal-product-preconditions'),None)
    if label is None:return None
    return ('无法确定；不能直接套用其他温度产品的缩放系数。'
      f' [{label}]\n\nDN是存储数值，仅凭该数值和“热红外影像”不能唯一确定摄氏温度。'
      '须先核查卫星/传感器、波段、产品名称及版本、处理级别、物理量、单位、缩放系数及偏移、有效范围、填充值和质量标记。'
      '\n若是已反演温度产品，按该产品元数据解码并核对K与℃；若是原始观测，需适用的辐射定标、热辐射关系及相应反演条件。'
      '产品未识别前不输出确定温度，也不把DN直接填作摄氏温度。'
      f' [{label}]\n\n本答复按明确缺失的产品条件整理；并未完成数值温度反演。')
