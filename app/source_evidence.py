"""Constrained extraction from retrieved course text when no teacher topic exists.

Every selectable fact is an exact source span. Selection is not entailment grading.
"""
import hashlib,json,re
from core import tokens
from evidence_text import MATH_GLYPH
from teaching import prompt_excerpt

STOP={'什么','解释','简述','说明','分析','如何','为什么','定义','方法','假设','哪些','区别','中的','通常','要求','请问','是否','能否','给出','问题','当前','未知','确切','性质','内容','主要'}

def explicit_subject(question):
    match=re.match(r'^(?:请)?(?:解释|简述|什么是)\s*([^，。？?]{2,60})',question)
    if not match:return None
    subject=match[1].split('中的')[-1]
    if re.search(r'与|和|比较|区别',subject):return None
    subject=re.split(r'的|中|方法|及其|以及|与|和',subject)[0].strip()
    subject=re.sub(r'法$','',subject)
    return subject if re.fullmatch(r'[\u4e00-\u9fffA-Za-z0-9-]{3,24}',subject) else None

def sentence_spans(text):
    """Keep parenthetical qualifications together, including periods inside them."""
    start=0;stack=[];pairs={'）':'（',')':'(',']':'[','】':'【'}
    for i,char in enumerate(text):
        if char in '（([【':stack.append(char)
        elif char in pairs and stack and stack[-1]==pairs[char]:stack.pop()
        if char in '。！？' and not stack:
            yield start,i+1,text[start:i+1]
            start=i+1

def prepare(question,rows,pages=None):
    focus={w for w in tokens(question) if len(w)>=2 and w not in STOP}
    if not focus:return None
    subject=explicit_subject(question)
    page_lookup={(p['file'],p['page']):p for p in pages} if pages is not None else None
    facts=[];titles={};seen=set()
    for i,row in enumerate(rows,1):
        label=row.get('label',f'S{i}');text=row['text']
        if row.get('source_type','课件') not in ('课件','书稿'):continue
        if 'OCR' in row.get('extraction',''):continue
        if prompt_excerpt(row,question)!=text:continue
        if subject and subject.lower() not in re.sub(r'\s','',text).lower():continue
        matched=[w for w in focus if w.lower() in re.sub(r'\s','',text).lower()]
        if not any(len(w)>=3 for w in matched) and len(matched)<2:continue
        titles[label]=f'{row["file"]}，PDF第{row["page"]}页'
        for span_start,span_end,span in sentence_spans(text):
            offset=len(span)-len(span.lstrip());span=span.strip()
            if not 14<=len(span)<=650 or len(MATH_GLYPH.findall(span))>=3:continue
            if re.match(r'其|它|该(?:值|法|结果|方法)|上述|由此|如图|如表',span):continue
            digest=hashlib.sha256(span.encode()).hexdigest()
            if digest in seen:continue
            start=span_start+offset;end=start+len(span)
            provenance={'file':row['file'],'page':row['page'],'chunk_id':row.get('id'),'start':start,'end':end,'coordinate':'retrieval_chunk'}
            if page_lookup is not None:
                full=page_lookup.get((row['file'],row['page']),{}).get('text','')
                at=full.find(span)
                if at<0:continue
                provenance.update({'start':at,'end':at+len(span),'coordinate':'page_text'})
            seen.add(digest)
            facts.append({'id':f'{label}F{len(facts)+1}','label':label,'card_id':f'course:{row["file"]}:{row["page"]}',
                'text':span,'sha256':digest,'origin':row.get('source_type','课件')+'原文摘录','source_type':row.get('source_type','课件'),'source_span':provenance})
    if not facts:return None
    # Bounded context, keeping source order and complete spans.
    selected=[];size=0
    for fact in facts:
        if len(selected)>=24:break
        if size+len(fact['text'])>4200:continue
        selected.append(fact);size+=len(fact['text'])
    ids=[f['id'] for f in selected]
    schema={'type':'object','properties':{'fact_ids':{'type':'array','items':{'type':'string','enum':ids},'maxItems':4}},'required':['fact_ids'],'additionalProperties':False}
    messages=[{'role':'system','content':'你负责从课程原文中选出直接回应问题的完整摘录编号。只输出指定JSON；不能改写摘录或编造编号。主题相近不代表回答了问题；不要选择相反条件、无关案例或缺少上下文的片段。选择最少必要语句，最多4条；优先授课课件，课件充分时不再选择重复的书稿讲解。没有支持时返回空数组。'},
        {'role':'user','content':'问题：'+question+'\n\n可选课程原文：\n'+'\n'.join(f['id']+' ['+f['source_type']+'] '+f['text'] for f in selected)}]
    return {'source_only':True,'facts':selected,'schema':schema,'messages':messages,'titles':titles,'cards':[],'fact_limit':4}

def render_facts(selected,titles):
    if not selected:return '当前课件摘录未选出直接支持本题的完整语句。请查阅原页，或改用标准参考并核对依据。'
    labels=list(dict.fromkeys(f['label'] for f in selected))
    return '课程原文摘录 · 未改写\n'+'；'.join(f'[{label}] {titles[label]}' for label in labels)+'\n\n'+'\n\n'.join(f'{i}. {fact["text"]} [{fact["label"]}]' for i,fact in enumerate(selected,1))

def render(selection,prepared):
    obj=json.loads(selection)
    if not isinstance(obj,dict) or set(obj)!={'fact_ids'} or not isinstance(obj['fact_ids'],list):raise ValueError('课程摘录选择格式不正确。')
    ids=obj['fact_ids'];available={f['id']:f for f in prepared['facts']}
    if len(ids)>4 or any(not isinstance(x,str) or x not in available for x in ids):raise ValueError('模型选择了未提供的课程摘录。')
    selected=[available[x] for x in dict.fromkeys(ids)]
    return render_facts(selected,prepared['titles']),selected
