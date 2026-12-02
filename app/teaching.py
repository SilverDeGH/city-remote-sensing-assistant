"""Offline, source-linked teacher guidance. Never treats generated notes as original answers."""
from pathlib import Path
from functools import lru_cache
import json,re,os,hashlib
from decimal import Decimal
ROOT=Path(__file__).resolve().parent.parent
@lru_cache(maxsize=1)
def bank():
    path=ROOT/'teacher/cards.json'
    if not path.exists():return {'cards':[],'version':None,'_file_sha256':None}
    raw=path.read_bytes();data=json.loads(raw.decode('utf-8'));data['_file_sha256']=hashlib.sha256(raw).hexdigest();return data
def enabled():return os.environ.get('URBAN_RS_TEACHER','1')!='0'
def select(question,limit=None):
    if not enabled():return []
    if limit is None:
        from question_parts import explicit_parts
        parts=explicit_parts(question)
        if parts:
            chosen=[];seen=set()
            for part in parts:
                # A topic for each explicit subquestion gets precedence over
                # repeatedly selecting two high-scoring topics for the whole paper.
                for card in select(part['question'],limit=1):
                    if card['id'] not in seen:chosen.append(card);seen.add(card['id'])
            return chosen
        limit=2
    ranked=[]
    for card in bank()['cards']:
        from evidence_scope import assess
        if not assess(question,card['lesson'])['compatible']:continue
        matched=[bool(re.search(pattern,question,re.I)) for pattern in card['patterns']]
        definition=len(question)<=80 and bool(re.search('名词解释|定义|什么是|是什么|含义',question)) and card['id'] not in ('accuracy-validation','research-design')
        if not matched[0] or (not any(matched[1:]) and not definition):continue
        score=3+sum(matched[1:])*2
        if card['id']=='research-design':score-=2
        if card['id']=='landsat-c2':score+=3
        if card['id']=='thermal-product-preconditions':
            # Product prerequisites outrank a mentioned formula only when missing
            # information is explicit. Known-product arithmetic keeps its route.
            if not (matched[1] and matched[2]):continue
            if re.search(r'未说明|未提供|未给出|没有(?:给出|提供|说明|卫星|传感器|产品)|未知|不知|所需信息',question):score+=6
        if card['id']=='uhi-types' and re.search('冠层|昼夜|填空',question):score+=3
        if card['id']=='sensor-scale' and re.search(r'Sentinel.?2|重采样|单[棵株]树',question,re.I):score+=3
        if card['id']=='change-area' and re.search('新增|净变化',question):score+=3
        if card['id']=='accuracy-validation' and re.search('总体精度|混淆矩阵|用户精度|生产者精度|少数类别|独立验证',question):score+=5
        if card['id']=='water-optics' and re.search('叶绿素|CDOM|浑浊',question,re.I):score+=3
        if card['id']=='impervious' and re.search('精度|新增|变化|不确定性',question) and not re.search('裸土|NDBI|端元|阈值',question,re.I):score-=4
        ranked.append((score,card))
    return [c for _,c in sorted(ranked,key=lambda x:x[0],reverse=True)[:limit]]
def public(cards):
    return [{k:c[k] for k in ['id','title','lesson','pitfalls','answer_points','course_refs','external_refs','origin']} for c in cards]

def specified_landsat_st(question):
    """A mention of a formula or product in a question is not proof it describes the pixel."""
    if not (re.search(r'ST_B10',question,re.I) and re.search(r'Collection\s*2|(?<![A-Za-z0-9])C2(?![A-Za-z0-9])',question,re.I) and re.search(r'Level.?2|(?<![A-Za-z0-9])L2(?![A-Za-z0-9])',question,re.I)):
        return False
    if re.search(r'未(?:给|提供|说明|知|明确)|没有(?:给|提供|说明)|不(?:知|明|确定|清楚)|未知|并非|不是|不属于|任意|任何|是否属于',question):
        return False
    return True

def context(question,cards=None):
    cards=select(question) if cards is None else cards
    sections=[]
    for i,c in enumerate(cards,1):
        example=c['examples'][0] if c['examples'] and len(cards)<=2 else None
        text=f'[T{i}] 教师整理：{c["title"]}（不是课件原文、不是官方标准答案）\n{c["lesson"]}\n作答检查：'+ '；'.join(c['answer_points'])+'。\n避免：'+'；'.join(c['pitfalls'])
        if example:text+='\n异题示例：'+example['question']+' 答：'+example['answer']
        if c['external_refs']:text+='\n核查资料：'+'；'.join(r['title'] for r in c['external_refs'])
        if c['id']=='landsat-c2' and specified_landsat_st(question):
            values=re.findall(r'DN(?:值)?\s*(?:为|是|=|：|:)\s*(\d+)(?![\d.])',question,re.I)
            if len(values)==1:
                dn=Decimal(values[0])
                if 0<dn<=65535:
                    kelvin=dn*Decimal('0.00341802')+Decimal('149')
                    text+=f'\n本题程序计算提示：DN={dn}→{kelvin} K→{kelvin-Decimal("273.15")}℃。此为缩放算术，不代表像元已通过质量掩膜。'
                elif dn==0:text+='\n本题DN=0是填充值，不可解释为有效地表温度。'
        if c['id']=='ndvi-calibration':
            nir=re.findall(r'近红外(?:波段)?(?:反射率)?\s*(?:为|是|=|：|:)\s*(0?\.\d+|[01])(?![\d.%％])',question)
            red=re.findall(r'(?<!外)红光(?:波段)?(?:反射率)?\s*(?:为|是|=|：|:)\s*(0?\.\d+|[01])(?![\d.%％])',question)
            if len(nir)==len(red)==1:
                a,b=Decimal(nir[0]),Decimal(red[0])
                if a+b>0:text+=f'\n本题程序计算提示：NDVI=({a}−{b})/({a}+{b})={(a-b)/(a+b):.8f}。若还有标定或适用性小问，必须继续回答，不能只输出该数值。'
        sections.append(text)
    return '\n\n'.join(sections)
def boost_candidates(question,rows,scores):
    cards=select(question)
    anchors={(r['file'],r['page']) for c in cards for r in c['course_refs'][:2]}
    for i,row in enumerate(rows):
        if (row['file'],row['page']) in anchors:scores[i]=scores.get(i,0)+.065
def anchor_pages(question):
    cards=select(question);ordered=[]
    for card in cards:
        if card['course_refs']:
            ref=card['course_refs'][0];ordered.append((ref['file'],ref['page']))
    for card in cards:
        for ref in card['course_refs'][1:]:ordered.append((ref['file'],ref['page']))
    return list(dict.fromkeys(ordered))[:2]
def evidence_relevant(question,text):
    from evidence_scope import assess
    if not assess(question,text)['compatible']:return False
    if re.search(r'InSAR|视线向|LOS',question,re.I) and not re.search('亮温|红外|温度异常',question):
        return bool(re.search(r'InSAR|干涉|雷达|SAR|LOS|视线|形变|解缠',text,re.I))
    if re.search(r'(?<![A-Za-z0-9])SAR(?![A-Za-z0-9])|雷达|合成孔径',question,re.I) and not re.search(r'光学|可见光|多光谱',question):
        # Optical water-column scattering is not evidence for radar backscatter.
        # Mixed optical/radar questions may legitimately require both modalities.
        return bool(re.search(r'(?<![A-Za-z0-9])SAR(?![A-Za-z0-9])|雷达|合成孔径|微波|后向散射|双次散射|极化|相干|侧视',text,re.I))
    return True

def prompt_excerpt(row,question):
    text=row['text']
    # Keep the full original page available in the source pane; gate only model context.
    if not evidence_relevant(question,text):return None
    if row['file']=='亮度-宜居度中文版-共享.pdf' and row['page']==10:
        # PDF text extraction flattens columns; do not feed mismatched sensor parameters.
        return '本页为DMSP-OLS、NPP-VIIRS和珞珈一号的对比表。抽取文本丢失列对应，参数应查看原页；本段不能作为具体参数的文字证据。'
    general=not re.search('案例|举例|文献|书中|课件中|原文|复述|研究结果',question)
    if general and select(question) and re.search(r'研究结果|结果分析|结论与讨论|由图可|由上表|图中可以|本研究发现|研究表明|居住在研究区|研究区[东西南北]',text):
        return None
    if general and re.search('方案|设计|填空|能否|是否|表达式|约束',question):
        if re.search(r'最终提取精度|样本区|实验结果|影像分割效果|比（/%）|\d+(?:\.\d+)?\s*[%％]',text):return None
    return text
def summary():
    data=bank();return {'enabled':enabled(),'version':data['version'],'bank_sha256':data['_file_sha256'],'cards':len(data['cards']),'examples':sum(len(c['examples']) for c in data['cards']),'weight_finetuning':False}
