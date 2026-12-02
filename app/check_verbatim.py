import json,sys
from unittest.mock import patch
from core import ROOT
from verbatim import VerbatimIndex

def page(text,number=1,extraction='原生文字'):
    return {'file':'fixture.pdf','page':number,'text':text,'source_type':'课件','extraction':extraction}

qa=VerbatimIndex(pages=[page('问：计算1+2。\n标准答案：原样答案：3。\n2.计算1+3。\n答案：4。')])
assert qa.lookup('计算1+2。')['answer']=='原样答案：3。'
assert qa.lookup('计算1+3。')['answer']=='4。'
assert qa.lookup('计算1+4。') is None
negative=VerbatimIndex(pages=[page('问：不透水面一定完全不透水吗？\n答案：不一定，依定义和观测尺度而定。')])
assert negative.lookup('不透水面一定完全不透水吗？')
assert negative.lookup('不透水面一定完全透水吗？') is None
unmarked=VerbatimIndex(pages=[page('什么是测试概念？\n参考答案：这是未编号题目的原始答案。')])
assert unmarked.lookup('什么是测试概念？')['answer']=='这是未编号题目的原始答案。'
conflict=VerbatimIndex(pages=[page('问：测试同题？\n答案：答案甲。'),page('问：测试同题？\n答案：答案乙。',2)])
assert conflict.lookup('测试同题？') is None
missing=VerbatimIndex(pages=[page('问：测试同题？\n这里仅仅是目录和提问，没有答案。')])
assert missing.lookup('测试同题？') is None
listed=VerbatimIndex(pages=[page('1.简述测试流程。\n参考答案：\n1. 第一点。\n2. 第二点。\n2.解释下一个术语。\n答案：下一个定义。')])
assert listed.lookup('简述测试流程。')['answer']=='1. 第一点。\n2. 第二点。'

v=VerbatimIndex(ROOT/'index/pages.jsonl')
results=[]
for question in ['解释城市绿视率。','什么是不透水面？','什么是混合像元？']:
    result=v.lookup(question)
    assert result,question
    original=next(p for p in v.pages if p['file']==result['file'] and p['page']==result['page'])
    assert result['answer']==original['text'][result['start']:result['end']]
    results.append({'question':question,**result})
literal=results[1]['answer']
assert v.lookup(literal)['answer']==literal
for question in ['比较绿视率与绿地覆盖率的区别。','不透水面的定义及其提取方法是什么？','什么是混合像元？并说明如何进行光谱解混。','绿视率不是指什么？']:
    assert v.lookup(question) is None,question

# A direct answer must work before model warmup, and must never call the generator or reranker.
import server
server.verbatim_index=v
server.state['warmed']=False
with patch.object(server.http,'post',side_effect=AssertionError('Generator must not be called')),patch.object(server,'sources_for',side_effect=AssertionError('Reranker must not be called')):
    with server.app.test_client() as client:
        response=client.post('/api/answer',json={'question':'解释城市绿视率。','kind':'名词解释','mode':'深入推理','length':'精简'})
        assert response.status_code==200
        events=[json.loads(x) for x in response.data.decode('utf-8').splitlines()]
        assert ''.join(x['text'] for x in events if x['type']=='token')==results[0]['answer']
        assert events[-1]['verbatim'] and events[-1]['tokens']==0
        assert events[0]['sources'][0]['page']==345
report={'explicit_qa_fixture_checks':9,'real_definition_matches':results,'literal_match_preserves_text':True,'compound_and_negated_questions_rejected':4,'works_without_model':True,'generator_and_reranker_not_called':True,'current_explicit_qa_entries':len(v.qa)}
(ROOT/'benchmarks/verbatim-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False),flush=True)
