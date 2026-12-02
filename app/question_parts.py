"""Recognize explicit independent numbered questions, not lists, dates or decimals."""
import re

def explicit_parts(question):
    markers=list(re.finditer(r'[（(]\s*(\d{1,2})\s*[）)]',question))
    if not markers:
        markers=list(re.finditer(r'(?m)^\s*(\d{1,2})[.、．](?!\d)\s*',question))
    if not 2<=len(markers)<=6:return []
    if [int(m[1]) for m in markers]!=list(range(1,len(markers)+1)):return []
    prefix=question[:markers[0].start()].strip()
    parts=[]
    for i,marker in enumerate(markers):
        text=question[marker.end():markers[i+1].start() if i+1<len(markers) else len(question)].strip()
        if not text:return []
        parts.append({'number':i+1,'question':text,'prefix':prefix})
    # Such subquestions need earlier results. Keep the complete question together
    # rather than silently losing that dependency during independent routing.
    if any(re.search(r'上一(?:小)?[问题]|前一(?:小)?[问题]|前两问|第[一二三四五六1-6](?:小)?问(?:的|所得|结果|答案)|上述(?:计算)?结果|前述答案|前面结果',p['question']) for p in parts):return []
    explicit=bool(re.search(r'分别回答|逐问回答|独立小问|独立问题|独立小题',prefix))
    interrogative=r'[?？]|能否|是否|什么|哪|为何|为什么|如何|解释|说明|计算|给出|简述|论述|比较|定义'
    if not explicit and not all(re.search(interrogative,p['question']) for p in parts):return []
    return parts
