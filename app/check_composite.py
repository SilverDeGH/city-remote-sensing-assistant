"""Routing/provenance tests independent of model quality and GPU."""
import threading,json,hashlib
from composite_answer import answer_parts,effective_question,remap_text
from question_parts import explicit_parts
from core import ROOT

class FakeEngine:
    def __init__(self):self.cancel=threading.Event();self.calls=[]
    def single(self,q,kind,length,mode):
        self.calls.append(q)
        yield {'type':'sources','sources':[{'label':'S1','file':q,'page':1,'text':'original '+q}],'search_seconds':.1}
        yield {'type':'teacher','cards':[{'id':q,'title':q}],'version':'test','bank_sha256':'test'}
        if '失败' in q:raise RuntimeError('simulated failure')
        if '原文' in q:
            yield {'type':'token','text':'  **原文**\n[S1] 原文自己的编号  '}
            yield {'type':'done','verbatim':True,'tokens':0}
        else:
            yield {'type':'token','text':'事实 [S1] [T1] 无效 [S2]'}
            fact={'id':'T1F1','label':'T1','text':'事实','sha256':hashlib.sha256('事实'.encode()).hexdigest()}
            yield {'type':'done','evidence_selection':True,'selected_facts':[fact],'tokens':2,'allowed_source_labels':[1]}

q='请分别回答四个独立小问：（1）解释原文（2）解释失败（3）解释概念（4）解释其他概念'
engine=FakeEngine();events=list(answer_parts(engine,q,'综合题','标准','资料要点',explicit_parts(q)))
done=events[-1];assert done['type']=='done' and len(done['answer_parts'])==4
assert engine.calls==['解释原文','解释失败','解释概念','解释其他概念'],engine.calls
p=done['answer_parts'];assert p[0]['body']=='  **原文**\n[S1] 原文自己的编号  '
assert p[1]['method']=='unanswered' and p[2]['method']=='evidence'
assert '[S3] [T3]' in p[2]['body'] and '【未核实引用：S2】' in p[2]['body']
assert '[S4] [T4]' in p[3]['body']
assert p[2]['selected_facts'][0]['id']=='T3F1' and p[2]['selected_facts'][0]['text']=='事实'
assert done['parts_have_output'] is False and done['question_coverage_verified'] is False
conditional='给定近红外反射率0.6，红光0.4，且产品类型未知。请分别回答：（1）计算NDVI？（2）解释温度转换条件？'
for part in explicit_parts(conditional):assert '产品类型未知' in effective_question(part) and '0.6' in effective_question(part)
assert remap_text('[S1] [S2]',{'S1':'S9','S2':'S10'},{},[1])[0]=='[S9] 【未核实引用：S2】'
assert not explicit_parts('请分别回答：（1）计算NDVI？（2）根据上一问结果解释植被状况？')
engine=FakeEngine();flow=answer_parts(engine,q,'综合题','标准','资料要点',explicit_parts(q))
for event in flow:
    if event['type']=='part_done':engine.cancel.set()
    if event['type']=='cancelled':
        assert len(event['answer_parts'])==1 and event['partial'];break
assert len(engine.calls)==1
flow.close()
print(json.dumps({'routing':True,'source_teacher_remapping':True,'verbatim_untouched':True,'shared_conditions':True,'failure_isolation':True,'cancellation':True}))
