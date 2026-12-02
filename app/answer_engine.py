"""One question through quotation, checked arithmetic, evidence selection or generation.

No HTTP request recursion, locks or logging here: the outer request owns that lifecycle.
"""
import time,json,re,hashlib
from core import MODEL,OLLAMA,prompt_for,checked_calculation,review_answer
import teaching

class AnswerEngine:
    def __init__(self,verbatim,sources,http,state,cancel,direct_source):
        self.verbatim=verbatim;self.sources=sources;self.http=http
        self.state=state;self.cancel=cancel;self.direct_source=direct_source

    def answer(self,q,kind,length,mode):
        from question_parts import explicit_parts
        parts=explicit_parts(q)
        if parts and not self.verbatim().lookup(q,kind):
            from composite_answer import answer_parts
            yield from answer_parts(self,q,kind,length,mode,parts)
        else:yield from self.single(q,kind,length,mode)

    def single(self,q,kind,length,mode):
        started=time.perf_counter();text='';first=None;upstream=None
        try:
            if self.cancel.is_set():yield {'type':'cancelled'};return
            direct=self.verbatim().lookup(q,kind)
            if direct:
                source=self.direct_source(direct)
                elapsed=round(time.perf_counter()-started,3)
                yield {'type':'sources','sources':[source],'search_seconds':elapsed}
                yield {'type':'token','text':direct['answer']}
                yield {'type':'done','verbatim':True,'match_method':direct['method'],
                    'source_span':{'file':direct['file'],'page':direct['page'],'start':direct['start'],'end':direct['end'],'sha256':hashlib.sha256(direct['answer'].encode()).hexdigest()},
                    'total_seconds':round(time.perf_counter()-started,3),'first_token_seconds':elapsed,'search_seconds':elapsed,'tokens':0,'tokens_per_second':None,'truncated':False,
                    'warnings':['该摘录涉及自动文字识别，请核对原页。'] if 'OCR' in direct['extraction'] else []}
                return
            teacher_cards=teaching.public(teaching.select(q))
            if teacher_cards:yield {'type':'teacher','cards':teacher_cards,'version':teaching.summary()['version'],'bank_sha256':teaching.summary()['bank_sha256']}
            rows,search_seconds=self.sources(q,kind)
            if self.cancel.is_set():yield {'type':'cancelled'};return
            yield {'type':'sources','sources':rows,'search_seconds':search_seconds}
            checked=checked_calculation(q)
            from prerequisite_answer import answer as prerequisite_answer
            prerequisite=None if checked is not None else prerequisite_answer(q,teacher_cards)
            if prerequisite is not None:
                elapsed=round(time.perf_counter()-started,2)
                yield {'type':'token','text':prerequisite}
                yield {'type':'done','mode':mode,'prerequisite_checked':True,'total_seconds':elapsed,'first_token_seconds':elapsed,'tokens':0,'tokens_per_second':None,'truncated':False,'search_seconds':search_seconds,'warnings':[],'teacher_cards':teacher_cards,'teacher_version':teaching.summary()['version'],'teacher_bank_sha256':teaching.summary()['bank_sha256']}
                return
            if checked is not None:
                if 'NDVI' in q.upper() or '归一化植被指数' in q:
                    formula_ref=next((r['label'] for r in rows if all(t in r['text'].upper() for t in ['NDVI','NIR','RED'])),None)
                    checked+=f'\n公式依据：[{formula_ref}]。' if formula_ref else '\n公式：通用遥感知识补充；请核对课件原页。'
                elapsed=round(time.perf_counter()-started,2)
                yield {'type':'token','text':checked}
                yield {'type':'done','total_seconds':elapsed,'first_token_seconds':elapsed,'tokens':0,'tokens_per_second':None,'truncated':False,'search_seconds':search_seconds,'warnings':[],'calculation_checked':True,'teacher_cards':teacher_cards,'teacher_version':teaching.summary()['version'],'teacher_bank_sha256':teaching.summary()['bank_sha256']}
                return
            from validation_design import answer as validation_answer
            validated=validation_answer(q,teacher_cards)
            if validated is not None:
                elapsed=round(time.perf_counter()-started,2)
                yield {'type':'token','text':validated}
                yield {'type':'done','mode':mode,'protocol_checked':True,'total_seconds':elapsed,'first_token_seconds':elapsed,'tokens':0,'tokens_per_second':None,'truncated':False,'search_seconds':search_seconds,'warnings':[],'teacher_cards':teacher_cards,'teacher_version':teaching.summary()['version'],'teacher_bank_sha256':teaching.summary()['bank_sha256']}
                return
            if not self.state['warmed']:
                raise RuntimeError('未匹配到完整原文或程序核算，模型尚未就绪。请查阅原页或等待预热。')
            if mode=='资料要点':
                from evidence_answer import prepare,render,add_supporting_facts
                prepared=prepare(q,rows,self.verbatim().pages,kind=kind);selected=[];selection_data={};support_ids=[]
                if prepared:
                    payload={'model':MODEL,'messages':prepared['messages'],'format':prepared['schema'],'think':False,'stream':True,'keep_alive':'60m','options':{'num_ctx':6144,'num_predict':768 if prepared.get('parts') else max(240,32*prepared.get('fact_limit',10)),'temperature':0,'repeat_penalty':1.0}}
                    upstream=self.http.post(OLLAMA+'/api/chat',json=payload,stream=True,timeout=(10,120));upstream.raise_for_status()
                    raw=''
                    for line in upstream.iter_lines(chunk_size=1):
                        if self.cancel.is_set():yield {'type':'cancelled'};return
                        if not line:continue
                        event=json.loads(line)
                        if event.get('error'):raise RuntimeError(event['error'])
                        raw+=event.get('message',{}).get('content','')
                        if event.get('done'):selection_data=event
                    if not selection_data:raise RuntimeError('资料筛选连接中断，未收到完成标记。')
                    if selection_data.get('done_reason')=='length':raise RuntimeError('资料筛选未完成，请重试或查课件原文。')
                    supported,support_ids=add_supporting_facts(raw,prepared,q)
                    text,selected=render(supported,prepared)
                else:text='当前教师资料没有匹配主题，且未找到可选用的完整课件原句。请查阅右侧课件原文，或改用标准参考并核对依据。'
                elapsed=round(time.perf_counter()-started,2)
                yield {'type':'token','text':text}
                result={'type':'done','mode':mode,'model':MODEL,'evidence_selection':True,'selected_facts':selected,'support_fact_ids':support_ids,'question_coverage_verified':False,'teacher_cards':teacher_cards,'teacher_version':teaching.summary()['version'],'teacher_bank_sha256':teaching.summary()['bank_sha256'],'total_seconds':elapsed,'first_token_seconds':elapsed,'search_seconds':search_seconds,'tokens':selection_data.get('eval_count',0),'truncated':False,'warnings':['此模式选取已有教师资料并保留措辞，不生成额外结论；要点是否覆盖全部小问仍需核对，教师整理不是官方标准答案。']}
                if prepared and prepared.get('source_only'):
                    result['source_evidence']=True
                    result['warnings']=['所选内容为课程原文片段，未改写；片段是否支持题设、是否覆盖全部小问仍需核对，图表公式请查看原页。']
                if prepared and prepared.get('parts'):
                    choices=json.loads(supported)
                    result['evidence_parts']=[{'number':p['number'],'question':p['question'],'selected_fact_ids':choices[f'part_{p["number"]}']} for p in prepared['parts']]
                    result['parts_have_selected_facts']=all(p['selected_fact_ids'] for p in result['evidence_parts'])
                    if not result['parts_have_selected_facts']:result['warnings'].append('有小问未找到足够相关的教师事实，尚未完整作答。')
                yield result;return
            messages,budget=prompt_for(q,kind,rows,length);deep=mode=='深入推理'
            if deep:
                budget=6144 if kind=='综合题' else 4096
                messages[0]['content']+='\n请在内部核对事实、公式、适用条件与引用，最终只给出整理后的参考答案，不输出内部思考。校核提示是通用知识，不可伪称摘录原文。'
            payload={'model':MODEL,'messages':messages,'think':deep,'stream':True,'keep_alive':'60m','options':{'num_ctx':6144,'num_predict':budget,'temperature':.2}}
            upstream=self.http.post(OLLAMA+'/api/chat',json=payload,stream=True,timeout=(10,180));upstream.raise_for_status()
            finished=False
            for line in upstream.iter_lines(chunk_size=1):
                if self.cancel.is_set():yield {'type':'cancelled'};return
                if not line:continue
                data=json.loads(line)
                if data.get('error'):raise RuntimeError(data['error'])
                content=data.get('message',{}).get('content','')
                if content:
                    if first is None:first=time.perf_counter()-started
                    text+=content;yield {'type':'token','text':content}
                if data.get('done'):
                    finished=True;elapsed=time.perf_counter()-started
                    count=data.get('eval_count',0);duration=data.get('eval_duration',0)/1e9
                    result={'type':'done','mode':mode,'model':payload['model'],'total_seconds':round(elapsed,2),'first_token_seconds':round(first,2) if first is not None else None,'tokens':count,'tokens_per_second':round(count/duration,1) if duration else None,'truncated':data.get('done_reason')=='length','search_seconds':search_seconds,'teacher_cards':teacher_cards,'teacher_version':teaching.summary()['version'],'teacher_bank_sha256':teaching.summary()['bank_sha256'],'prompt_tokens':data.get('prompt_eval_count')}
                    warnings=[];notes=review_answer(q,text)
                    result.update({'review_notes':notes,'needs_review':bool(notes),'review_scope':'known-pattern checks only; not full factual verification'})
                    if notes:
                        correction='\n\n【通用知识校核提示】\n'+'\n'.join(notes)
                        text+=correction;yield {'type':'token','text':correction}
                        warnings.append('检测到需核对的专业表述，请查看答案末尾提示。')
                    if not text.strip():warnings.append('推理达到上限仍未给出最终答案，请拆分问题或改用标准参考，并核对原页。')
                    citations=set(int(x) for x in re.findall(r'\[\s*S\s*(\d+)\s*\]',text))
                    allowed_sources={i for i,row in enumerate(rows,1) if teaching.prompt_excerpt(row,q) is not None}
                    if any(x not in allowed_sources for x in citations):warnings.append('发现无效或未提供的引用编号，请核对原文。')
                    teacher_citations=set(int(x) for x in re.findall(r'\[\s*T\s*(\d+)\s*\]',text))
                    if any(x<1 or x>len(teacher_cards) for x in teacher_citations):warnings.append('发现无效教师讲解编号，请核对教师校核栏。')
                    if not citations and not teacher_citations:warnings.append('本次回答未标注依据，请先核对右侧原文与教师校核。')
                    result['allowed_source_labels']=sorted(allowed_sources);result['warnings']=warnings
                    yield result
            if not finished:raise RuntimeError('模型连接中断，未收到作答完成标记。')
        finally:
            if upstream is not None:upstream.close()
