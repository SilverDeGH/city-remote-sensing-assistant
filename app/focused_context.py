"""Experimental query-focused whole-sentence source context with exact spans.

No production use until factual and coverage evaluation supports promotion.
"""
import re,hashlib
from core import tokens
from source_evidence import sentence_spans,STOP
from teaching import prompt_excerpt
from evidence_text import MATH_GLYPH,readable_excerpt

CASE_REQUEST=r'案例|举例|文献|书中|课件中|原文|复述|研究结果'
CASE_FACT=r'本研究|本文|本实验|实验结果|实验区|研究区|样本区|我们|由图可|由表可|图\s*\d|表\s*\d|相关系数\s*[=:：]|R[²2]\s*[=＝]|最终提取精度'

def build(question,rows,teacher=False):
    if re.search(CASE_REQUEST,question):
        records=[]
        for i,row in enumerate(rows,1):
            excerpt=prompt_excerpt(row,question)
            if excerpt is not None:records.append({'label':f'S{i}','file':row['file'],'page':row['page'],'text':readable_excerpt(excerpt,360 if teacher else 480),'case_passthrough':True})
        return render(records),records
    focus={w for w in tokens(question) if len(w)>=2 and w not in STOP and w not in {'方案','设计','数据','影像','进行','需要','独立','验证','比较','参考','结果','资料'}}
    candidates=[]
    for i,row in enumerate(rows,1):
        original=row['text'];accepted=prompt_excerpt(row,question)
        if accepted is None or accepted!=original:continue
        spans=list(sentence_spans(original))
        for n,(start,end,raw) in enumerate(spans):
            offset=len(raw)-len(raw.lstrip());text=raw.strip();start+=offset;end=start+len(text)
            if not 15<=len(text)<=650 or MATH_GLYPH.search(text) or re.search(CASE_FACT,text):continue
            matches=[w for w in focus if w.lower() in re.sub(r'\s','',text).lower()]
            if not matches:continue
            score=sum(min(len(w),6) for w in matches)
            # Pronoun-led qualifications require their preceding sentence.
            if re.match(r'其|该|这|由此|上述|因此',text):
                if n==0:continue
                previous=spans[n-1]
                if re.search(CASE_FACT,previous[2]) or MATH_GLYPH.search(previous[2]):continue
                start=previous[0]+len(previous[2])-len(previous[2].lstrip());text=original[start:end]
                if len(text)>650:continue
            if re.search(r'不能|不等于|条件|前提|只在|必须先',text):score+=2
            candidates.append({'label':f'S{i}','file':row['file'],'page':row['page'],'text':text,'start':start,'end':end,'coordinate':'retrieval_chunk','sha256':hashlib.sha256(text.encode()).hexdigest(),'score':score})
    chosen=[];used=0;counts={};seen=set();budget=1600 if teacher else 2400
    for candidate in sorted(candidates,key=lambda c:c['score'],reverse=True):
        label=candidate['label'];size=len(candidate['text'])
        if candidate['sha256'] in seen or counts.get(label,0)>=2 or used+size>budget:continue
        chosen.append(candidate);counts[label]=counts.get(label,0)+1;used+=size;seen.add(candidate['sha256'])
        if len(chosen)>=8:break
    chosen.sort(key=lambda c:(int(c['label'][1:]),c['start']))
    return render(chosen),chosen

def render(records):
    groups={}
    for row in records:groups.setdefault(row['label'],[]).append(row)
    return '\n\n'.join(f'[{label}] {items[0]["file"]}，PDF物理页码{items[0]["page"]}；以下为同页独立摘录，省略部分不作依据\n'+'\n[…]\n'.join(i['text'] for i in items) for label,items in groups.items()) or '没有选出直接相关且完整的课程原句，不得编造[S编号]。'

def candidate_prompt(question,kind,rows,length='标准'):
    from core import prompt_for
    from teaching import select
    messages,budget=prompt_for(question,kind,rows,length)
    context,records=build(question,rows,teacher=bool(select(question)))
    user=messages[1]['content'];before,tail=user.split('课程摘录：\n',1);_,after=tail.split('\n\n教师讲解与异题示例：\n',1)
    messages[1]['content']=before+'课程摘录：\n'+context+'\n\n教师讲解与异题示例：\n'+after
    return messages,budget,records
