"""Exercise real constrained selection, original quotation precedence, and native history."""
import json,time,hashlib,os
from core import ROOT
from evidence_answer import prepare,render,add_supporting_facts
from desktop_services import session,status
from verbatim import VerbatimIndex

p=prepare('时空融合模型用同一影像训练和验证是否可靠？');assert p
fact=p['facts'][0]
text,selected=render(json.dumps({'fact_ids':[fact['id'],fact['id']]}),p)
assert len(selected)==1 and fact['text'] in text
cp=prepare('非监督分类将聚类编号命名为地物，并用同批像元计算精度，两个步骤有什么问题？')
cf=next(f for f in cp['facts'] if '聚类编号' in f['text'])
supported,added=add_supporting_facts(json.dumps({'fact_ids':[cf['id']]}),cp,'非监督分类命名和精度计算如何验证？')
support_text,support_facts=render(supported,cp)
assert added and any('独立参考样本验证' in f['text'] for f in support_facts)
for invalid in ['bad json','{"answer":"编造的结论"}','{"fact_ids":["T99F99"]}','{"fact_ids":"T1F1"}','{"fact_ids":[1]}','{"fact_ids":[],"answer":"隐藏生成"}']:
    try:render(invalid,p)
    except (ValueError,TypeError):pass
    else:raise AssertionError(invalid)

s=session();deadline=time.monotonic()+90
while not (state:=status()).get('warmed'):
    assert not state.get('warm_error'),state
    if time.monotonic()>deadline:raise RuntimeError('Model warm-up did not finish.')
    time.sleep(1)
assert not state['busy']

def answer(question,kind='简答题'):
    text='';done={};sources=[];cards=[];started=time.perf_counter()
    with s.post('http://127.0.0.1:8765/api/answer',json={'question':question,'kind':kind,'mode':'资料要点'},stream=True,timeout=90) as r:
        r.raise_for_status()
        for line in r.iter_lines(chunk_size=1):
            if not line:continue
            e=json.loads(line)
            if e['type']=='token':text+=e['text']
            elif e['type']=='sources':sources=e['sources']
            elif e['type']=='teacher':cards=e['cards']
            elif e['type']=='done':done=e
            elif e['type']=='error':raise RuntimeError(e['message'])
    assert done and text
    return text,done,sources,cards,round(time.perf_counter()-started,2)

records=[]
for q in [
    '城市遥感研究是否应始终选择空间分辨率最高的影像？请结合观测频次、光谱信息、混合像元与研究尺度说明。',
    '填空并说明适用条件：同一参考体系下，树冠高度模型CHM通常由____减去____；卫星温度图插值到更细网格____（能/不能）自动增加真实独立热观测。']:
    text,done,sources,cards,seconds=answer(q,'填空题' if '填空' in q else '简答题')
    assert done['evidence_selection'] and done['selected_facts'] and not done['question_coverage_verified']
    prepared=prepare(q);available={f['id']:f for f in prepared['facts']}
    for fact in done['selected_facts']:
        assert fact==available[fact['id']]
        assert fact['text'] in text and hashlib.sha256(fact['text'].encode()).hexdigest()==fact['sha256']
    if '填空' in q:
        assert 'DSM−DTM' in text and '重采样' in text,text
    records.append({'question':q,'seconds':seconds,'selected':len(done['selected_facts'])})

text,done,_,_,seconds=answer('解释城市绿视率。','名词解释')
assert done['verbatim'] and text==VerbatimIndex(ROOT/'index/pages.jsonl').lookup('解释城市绿视率。','名词解释')['answer']
text,done,_,_,_=answer('Landsat Collection 2 Level-2 ST_B10像元DN=50000，请换算为摄氏温度，并说明质量掩膜如何处理。')
assert done['calculation_checked'] and '46.751' in text
text,done,_,_,_=answer('火星未知物质的确切性质是什么？')
assert done['evidence_selection'] and not done['selected_facts'] and '没有匹配主题' in text

report={'invalid_output_rejected':True,'selected_fact_hashes_and_wording_match_teacher':True,'verbatim_precedes_selection':True,'calculator_precedes_selection':True,'no_topic_does_not_invent_facts':True,'multi_question_height_and_resampling_covered':True,'coverage_not_claimed_verified':True,'timings':records,'verbatim_seconds':seconds}
(ROOT/'benchmarks/evidence-mode-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
