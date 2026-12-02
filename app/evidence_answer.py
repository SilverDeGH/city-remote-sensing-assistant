"""Select existing teacher statements with a constrained schema; never generate their wording."""
import re,json,hashlib
from teaching import select,summary
from question_parts import explicit_parts

def prepare(question,sources=None,pages=None,kind=None):
    cards=select(question)
    if not cards and sources:
        from source_evidence import prepare as source_prepare
        return source_prepare(question,sources,pages)
    facts=[]
    for i,card in enumerate(cards,1):
        # Keep semicolon-linked conditions together. No fragments from damaged PDF formulas.
        for j,sentence in enumerate(re.findall(r'[^。]+(?:。|$)',card['lesson']),1):
            sentence=sentence.strip()
            if not sentence:continue
            if re.match(r'题目若|作答时|回答时|先检查题目',sentence):continue
            facts.append({'id':f'T{i}F{j}','label':f'T{i}','card_id':card['id'],'text':sentence,'sha256':hashlib.sha256(sentence.encode('utf-8')).hexdigest()})
    if not facts:return None
    ids=[f['id'] for f in facts]
    fact_limit=16 if kind=='综合题' else 10
    schema={'type':'object','properties':{'fact_ids':{'type':'array','items':{'type':'string','enum':ids},'maxItems':fact_limit}},'required':['fact_ids'],'additionalProperties':False}
    parts=explicit_parts(question)
    if parts:
        properties={}
        for part in parts:
            relevant={c['id'] for c in select(part['question'],limit=1)}
            part['fact_ids']=[f['id'] for f in facts if f['card_id'] in relevant]
            properties[f'part_{part["number"]}']={'type':'array','items':{'type':'string','enum':part['fact_ids']} if part['fact_ids'] else {'type':'string'},'maxItems':6 if part['fact_ids'] else 0}
        schema={'type':'object','properties':properties,'required':list(properties),'additionalProperties':False}
    messages=[{'role':'system','content':'你只负责为题目选择直接相关的已有事实编号。选择能回应每个小问的必要事实，保留条件及限制，不选无关扩展。不得创建事实或编号；材料不支持某问时不要猜。输出符合给定JSON格式。'},{'role':'user','content':'题目：'+question+'\n\n可选事实（教师整理，非官方答案）：\n'+'\n'.join(f['id']+' '+f['text'] for f in facts)}]
    if parts:
        messages[0]['content']+='每个part字段对应一个独立小问，只能从该字段允许的编号中选择，不能用其他主题凑数。没有可选事实或材料不支持时返回空数组。'
        messages[1]['content']+='\n\n逐问允许编号：\n'+'\n'.join(f'part_{p["number"]}: '+p['question']+'；允许：'+(','.join(p['fact_ids']) or '无，须返回[]') for p in parts)
    prepared={'cards':cards,'facts':facts,'schema':schema,'messages':messages,'teacher':summary(),'fact_limit':fact_limit}
    if parts:prepared['parts']=parts
    return prepared

def render(selection,prepared):
    """Reject invalid output rather than silently letting model text become a factual answer."""
    if prepared.get('source_only'):
        from source_evidence import render as source_render
        return source_render(selection,prepared)
    obj=json.loads(selection)
    if prepared.get('parts'):
        keys={f'part_{p["number"]}' for p in prepared['parts']}
        if not isinstance(obj,dict) or set(obj)!=keys:raise ValueError('逐问事实选择格式不正确。')
        selected=[];seen=set();sections=[]
        for part in prepared['parts']:
            ids=obj[f'part_{part["number"]}']
            subset={**prepared,'facts':[f for f in prepared['facts'] if f['id'] in part['fact_ids']],'fact_limit':6}
            subset.pop('parts')
            _,facts=render(json.dumps({'fact_ids':ids}),subset)
            body='\n'.join(f'{i}. {f["text"]} [{f["label"]}]' for i,f in enumerate(facts,1)) if facts else '这小问没有选出足够相关的教师事实，尚未完成作答；请核对课件原页。'
            sections.append(f'（{part["number"]}）{part["question"]}\n{body}')
            for fact in facts:
                if fact['id'] not in seen:selected.append(fact);seen.add(fact['id'])
        titles={f'T{i}':c['title'] for i,c in enumerate(prepared['cards'],1)}
        labels=list(dict.fromkeys(f['label'] for f in selected))
        title='教师资料要点 · 按独立小问整理\n'+'；'.join(f'[{label}] {titles[label]}' for label in labels)
        return title+'\n\n'+'\n\n'.join(sections),selected
    if not isinstance(obj,dict) or set(obj)!={'fact_ids'} or not isinstance(obj['fact_ids'],list):raise ValueError('事实选择格式不正确。')
    ids=obj['fact_ids'];available={f['id']:f for f in prepared['facts']}
    if len(ids)>prepared.get('fact_limit',10) or any(not isinstance(x,str) or x not in available for x in ids):raise ValueError('模型选择了未提供的事实。')
    selected=[available[x] for x in dict.fromkeys(ids)]
    if not selected:return '当前教师资料未选出足够相关的事实。请查阅课件原页，或改用标准参考作答。',[]
    titles={f'T{i}':c['title'] for i,c in enumerate(prepared['cards'],1)}
    labels=list(dict.fromkeys(f['label'] for f in selected))
    text='教师资料要点\n'+'；'.join(f'[{label}] {titles[label]}' for label in labels)+'\n\n'+'\n\n'.join(f'{i}. {fact["text"]} [{fact["label"]}]' for i,fact in enumerate(selected,1))
    return text,selected

def add_supporting_facts(selection,prepared,question):
    """Recall existing conditions/validation facts; this does not prove question completeness."""
    _,selected=render(selection,prepared)
    if prepared.get('source_only'):return selection,[]
    if prepared.get('parts'):
        obj=json.loads(selection);supported={};extra=[]
        for part in prepared['parts']:
            key=f'part_{part["number"]}'
            subset={**prepared,'facts':[f for f in prepared['facts'] if f['id'] in part['fact_ids']],'fact_limit':6}
            subset.pop('parts')
            updated,added=add_supporting_facts(json.dumps({'fact_ids':obj[key]}),subset,part['question'])
            supported[key]=json.loads(updated)['fact_ids'];extra.extend(added)
        return json.dumps(supported,ensure_ascii=False),list(dict.fromkeys(extra))
    ids=[f['id'] for f in selected];extra=[]
    def add(fact):
        if len(ids)<prepared.get('fact_limit',10) and fact['id'] not in ids:ids.append(fact['id']);extra.append(fact['id'])
    for fact in selected:
        if re.match(r'不能对该|该产品|其|这一|两者',fact['text']):
            first=next(f for f in prepared['facts'] if f['card_id']==fact['card_id'])
            add(first)
    if re.search(r'未说明|未提供|未给出|没有(?:给出|提供|说明|卫星|传感器|产品)|未知|不知|所需信息',question):
        # The two product branches are the actual requested missing information;
        # restore existing statements, never synthesize a temperature or premise.
        prerequisites=[f for f in prepared['facts'] if f['card_id']=='thermal-product-preconditions']
        if prerequisites:
            for fact in prerequisites:add(fact)
    if re.search(r'验证|精度|核查|如何|改进|方案|设计',question):
        selected_cards={f['card_id'] for f in selected}
        for card in prepared['cards']:
            # Retrieval candidates are not all relevant: a generic disaster card
            # must not add disaster-validation instructions to industrial monitoring.
            if card['id'] not in selected_cards:continue
            relevant=[f for f in prepared['facts'] if f['card_id']==card['id'] and '独立' in f['text'] and '验证' in f['text']]
            if relevant:
                # Prefer an explicit independent-reference statement over a list of general metrics.
                reference=[f for f in relevant if re.search(r'参考|实测|真值|留出',f['text'])]
                add(min(reference or relevant,key=lambda f:len(f['text'])))
    selected_cards={f['card_id'] for f in selected}
    if 'flood-response' in selected_cards and re.search(r'灾前|灾后|原有水体|常年水体|新增洪水|新增淹没',question):
        for fact in prepared['facts']:
            if fact['card_id']=='flood-response' and fact['text'].startswith('灾前建立'):add(fact)
    if 'change-area' in selected_cards and re.search(r'面积|不确定性|投影',question):
        for fact in prepared['facts']:
            if fact['card_id']=='change-area' and '地图面积' in fact['text']:add(fact)
    return json.dumps({'fact_ids':ids},ensure_ascii=False),extra
