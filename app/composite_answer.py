"""Run numbered questions independently under the caller's single request lock."""
import hashlib,re,time


def effective_question(part):
    prefix=part.get('prefix','').strip()
    # Discard only an entire, unambiguously instructional prefix. Conditions stay.
    if re.fullmatch(r'(?:请)?(?:分别|逐问)回答(?:以下|下列)?(?:[二三四五六两2-6]个)?(?:独立)?(?:小问|问题|小题)?\s*[:：]?',prefix):prefix=''
    return (prefix+'\n'+part['question']).strip()


def part_kind(question,parent):
    if re.search(r'填空|_{2,}|（\s*）|\(\s*\)',question):return '填空题'
    if re.search(r'什么是|名词解释|给出.{0,15}定义|解释.{0,15}含义',question):return '名词解释'
    if re.search(r'设计|技术方案|论述|综合分析',question):return '综合题'
    return parent if parent in ('填空题','名词解释') else '简答题'


def remap_text(text,source_map,teacher_map,allowed=None):
    invalid=[]
    def replace(match):
        category,index=match[1],int(match[2]);local=f'{category}{index}'
        mapping=source_map if category=='S' else teacher_map
        if local not in mapping or (category=='S' and allowed is not None and index not in allowed):
            invalid.append(local);return f'【未核实引用：{local}】'
        return '['+mapping[local]+']'
    return re.sub(r'\[\s*([ST])\s*(\d+)\s*\]',replace,text),invalid


def answer_parts(engine,question,kind,length,mode,parts):
    started=time.perf_counter();sources=[];cards=[];source_ids={};card_ids={}
    completed=[];warnings=[];selected=[];first=None;tokens=0;search_seconds=0
    version=None;bank_sha=None
    def result(typ):
        return {'type':typ,'composite':True,'mode':mode,'answer_parts':list(completed),
            'teacher_cards':list(cards),'teacher_version':version,'teacher_bank_sha256':bank_sha,
            'selected_facts':list(selected),'question_coverage_verified':False,
            'parts_have_output':all(p['method']!='unanswered' for p in completed) and len(completed)==len(parts),
            'total_seconds':round(time.perf_counter()-started,2),'first_token_seconds':first,
            'search_seconds':round(search_seconds,3),'tokens':tokens,'truncated':any(p['local_result'].get('truncated') for p in completed),
            'warnings':list(dict.fromkeys(warnings)), 'partial':typ!='done'}
    for part in parts:
        if engine.cancel.is_set():yield result('cancelled');return
        q=effective_question(part);child_kind=part_kind(part['question'],kind)
        yield {'type':'part_start','number':part['number'],'question':part['question']}
        body='';local_result=None;source_map={};teacher_map={};error=None
        child=engine.single(q,child_kind,length,mode)
        try:
            for event in child:
                typ=event['type']
                if typ=='cancelled':yield result('cancelled');return
                if typ=='sources':
                    search_seconds+=event.get('search_seconds',0)
                    for i,row in enumerate(event['sources'],1):
                        key=(row['file'],row['page'],hashlib.sha256(row['text'].encode()).hexdigest())
                        if key not in source_ids:
                            source_ids[key]=f'S{len(sources)+1}';sources.append({**row,'label':source_ids[key]})
                        source_map[row.get('label',f'S{i}')]=source_ids[key]
                    yield {'type':'sources','sources':list(sources),'search_seconds':round(search_seconds,3)}
                elif typ=='teacher':
                    version=event.get('version');bank_sha=event.get('bank_sha256')
                    for i,card in enumerate(event['cards'],1):
                        key=card['id']
                        if key not in card_ids:card_ids[key]=f'T{len(cards)+1}';cards.append(card)
                        teacher_map[f'T{i}']=card_ids[key]
                    yield {'type':'teacher','cards':list(cards),'version':version,'bank_sha256':bank_sha}
                elif typ=='token':body+=event['text']
                elif typ=='done':local_result=event
                elif typ=='error':error=event.get('message','作答未完成。')
        except Exception as exc:error=str(exc)
        finally:child.close()
        if engine.cancel.is_set():yield result('cancelled');return
        if error or local_result is None:
            body='本小问尚未完成作答：'+(error or '未收到完成标记。')+'\n请查阅课件原页或单独重试。'
            local_result={'warnings':[body]};method='unanswered'
        else:
            method=('verbatim' if local_result.get('verbatim') else 'calculation' if local_result.get('calculation_checked') else 'prerequisite' if local_result.get('prerequisite_checked') else 'evidence' if local_result.get('evidence_selection') else 'generation')
            if method=='evidence' and not local_result.get('selected_facts'):method='unanswered'
        if method!='verbatim' and not local_result.get('source_evidence'):
            body,invalid=remap_text(body,source_map,teacher_map,local_result.get('allowed_source_labels'))
            if invalid:warnings.append(f'第{part["number"]}问含未核实引用，请查看原页。')
        def fact_id(value):
            return re.sub(r'^[ST]\d+',lambda m:(teacher_map if m[0].startswith('T') else source_map).get(m[0],m[0]),value)
        global_facts=[{**fact,'local_id':fact['id'],'id':fact_id(fact['id']),'label':(teacher_map if fact['label'].startswith('T') else source_map)[fact['label']]} for fact in local_result.get('selected_facts',[])]
        if local_result.get('source_evidence'):
            from source_evidence import render_facts
            titles={row['label']:f'{row["file"]}，PDF第{row["page"]}页' for row in sources}
            body=render_facts(global_facts,titles)
        selected.extend(global_facts)
        labels=' '.join('['+v+']' for v in dict.fromkeys(source_map.values())) if method=='verbatim' else ''
        name={'verbatim':'文档原文 · 未改写','calculation':'程序核算','prerequisite':'产品条件检查','evidence':'课程原文摘录' if local_result.get('source_evidence') else '教师资料要点','generation':'参考答案','unanswered':'尚未作答'}[method]
        header=f'（{part["number"]}）{part["question"]}\n【{name}】'+(' '+labels if labels else '')+'\n'
        item={'number':part['number'],'question':part['question'],'effective_question':q,'kind':child_kind,'method':method,
              'header':header,'body':body,'source_labels':source_map,'teacher_labels':teacher_map,'selected_facts':global_facts,
              'support_fact_ids':[fact_id(x) for x in local_result.get('support_fact_ids',[])],'local_result':local_result}
        completed.append(item);tokens+=local_result.get('tokens',0)
        warnings.extend(f'第{part["number"]}问：{w}' for w in local_result.get('warnings',[]))
        if first is None:first=round(time.perf_counter()-started,2)
        yield {'type':'token','text':('\n\n' if len(completed)>1 else '')+header+body}
        yield {'type':'part_done','number':part['number'],'part':item,'partial_result':result('progress')}
    warnings.append('各小问已分别处理；是否完整、正确仍需核对依据。')
    yield result('done')
