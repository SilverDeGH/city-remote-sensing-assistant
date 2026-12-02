"""Reject an explicit task mismatch, without treating this as entailment checking.

A remote-sensing paper may be authentic yet discuss a different task. Preserve
generic method statements, mixed-task comparisons and the user's source pane.
"""
import re

PATTERNS={
    'temporal_fusion':r'时空融合|时[间序]融合|spatiotemporal\s+fusion|STARFM|ESTARFM|GLOSTFM',
    'pansharpening':r'全色(?:锐化|融合)|泛锐化|pansharpen(?:ing)?|PanDiff|PanNet|PSGAN|MDSSC.GAN',
    'scene_prompt':r'RSPrompt|同义词正则化|遥感场景分类|视觉语言遥感提示学习',
    'classification':r'监督分类|非监督分类|平行管道|最大似然分类|最小距离分类|场景分类',
}

def tasks(text):return {name for name,pattern in PATTERNS.items() if re.search(pattern,text,re.I)}

def assess(question,text):
    requested=tasks(question);present=tasks(text)
    # These exclusions apply only when the question explicitly concerns temporal
    # fusion and the evidence explicitly concerns a different specialized task.
    # A source discussing both tasks can supply a comparison or limitation.
    if requested=={'temporal_fusion'} and present and 'temporal_fusion' not in present:
        return {'compatible':False,'reason':'different_explicit_remote_sensing_task',
                'requested_tasks':sorted(requested),'source_tasks':sorted(present)}
    return {'compatible':True,'reason':'no_explicit_task_conflict',
            'requested_tasks':sorted(requested),'source_tasks':sorted(present)}

def candidate_messages(question,kind,rows):
    """Experimental prompt-only ablation; production is unchanged until reviewed."""
    from core import prompt_for
    from teaching import prompt_excerpt,select
    from evidence_text import readable_excerpt
    from question_parts import explicit_parts
    messages,budget=prompt_for(question,kind,rows)
    limit=240 if explicit_parts(question) else (360 if select(question) else 480)
    excerpts=[];decisions=[]
    for index,row in enumerate(rows,1):
        decision=assess(question,row['text']);decisions.append({'label':f'S{index}',**decision})
        text=prompt_excerpt(row,question)
        if text is None or not decision['compatible']:continue
        excerpts.append(f'[S{index}] {row["file"]}，PDF物理页码{row["page"]}；{row.get("source_type","课件")}\n{readable_excerpt(text,limit)}')
    original=messages[1]['content'];prefix,rest=original.split('课程摘录：\n',1);_,suffix=rest.split('\n\n教师讲解与异题示例：\n',1)
    messages[1]['content']=prefix+'课程摘录：\n'+'\n\n'.join(excerpts)+'\n\n教师讲解与异题示例：\n'+suffix
    return messages,budget,decisions
