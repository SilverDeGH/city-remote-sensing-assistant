"""Exact source coordinates, bounded extraction and rejection tests."""
import json,hashlib
from source_evidence import prepare,render
from source_evidence import sentence_spans
from evidence_answer import prepare as prepare_evidence,add_supporting_facts
from composite_answer import answer_parts
from question_parts import explicit_parts
import threading
from unittest.mock import patch

question='解释最大似然分类的原理与假设。'
raw='标题\n最大似然分类假设各类特征服从多维正态分布。\n根据最大似然分类的概率密度选择类别。'
rows=[{'id':19,'label':'S1','file':'test.pdf','page':7,'text':raw,'extraction':'原生文字'}]
pages=[{'file':'test.pdf','page':7,'text':'页眉\n'+raw+'\n页脚'}]
p=prepare(question,rows,pages);assert p and len(p['facts'])==2
for fact in p['facts']:
    span=fact['source_span'];assert pages[0]['text'][span['start']:span['end']]==fact['text']
    assert span['coordinate']=='page_text' and hashlib.sha256(fact['text'].encode()).hexdigest()==fact['sha256']
selection=json.dumps({'fact_ids':[f['id'] for f in p['facts']]})
text,facts=render(selection,p);assert all(f['text'] in text for f in facts)
assert add_supporting_facts(selection,p,question)==(selection,[])
for invalid in ['{"fact_ids":["S99F1"]}','{"fact_ids":[1]}','{"fact_ids":[],"answer":"invented"}','{"fact_ids":"S1F1"}']:
    try:render(invalid,p)
    except (ValueError,TypeError):pass
    else:raise AssertionError(invalid)
assert not prepare('火星未知矿物的确切组成是什么？',rows,pages)
assert not prepare(question,[{**rows[0],'extraction':'原生文字+OCR'}],pages)
assert not prepare(question,rows,[{**pages[0],'text':'different source'}])
spans=list(sentence_spans('原理（假设一。假设二）；结论。下一句。'))
assert [s[2] for s in spans]==['原理（假设一。假设二）；结论。','下一句。']
assert not prepare('解释最小距离分类法的基本原理。',[{**rows[0],'text':'最邻近法分类需要计算距离，将样本划分到距离最小的类别。'}])
with patch('evidence_answer.select',return_value=[]):
    assert prepare_evidence(question,rows,pages)['source_only']
    assert not prepare_evidence('火星未知矿物的确切组成是什么？',rows,pages)

class Engine:
    cancel=threading.Event()
    def single(self,q,*args):
        r={**rows[0],'file':q}
        yield {'type':'sources','sources':[r]}
        original='**最大似然分类** [S8] 原页自己的编号。'
        f={'id':'S1F1','label':'S1','text':original,'sha256':hashlib.sha256(original.encode()).hexdigest(),'source_span':{'file':q,'page':7},'card_id':'course:test','origin':'课程原文摘录'}
        yield {'type':'token','text':'placeholder'}
        yield {'type':'done','evidence_selection':True,'source_evidence':True,'selected_facts':[f],'tokens':1}
events=list(answer_parts(Engine(),'','综合题','标准','资料要点',explicit_parts('请分别回答：（1）解释最大似然分类？（2）解释最大似然分类的假设？')))
done=events[-1]
assert len(done['answer_parts'])==2
second=done['answer_parts'][1];fact=second['selected_facts'][0]
assert fact['id']=='S2F1' and fact['label']=='S2'
assert '**最大似然分类** [S8] 原页自己的编号。 [S2]' in second['body']
assert not any('未核实引用' in x for x in done['warnings'])
print(json.dumps({'source_substrings_and_page_offsets':True,'sha256_preserved':True,'unknown_ocr_missing_page_rejected':True,'invented_ids_and_fields_rejected':True,'source_facts_remapped_without_changing_original':True}))
