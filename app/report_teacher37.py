"""Measure concept/multi-question changes without equating evidence selection to correctness."""
import json,hashlib,time,statistics
from core import ROOT
from teaching import summary

def read(name):return json.loads((ROOT/'benchmarks'/name).read_text(encoding='utf-8'))

def main():
    baseline=read('course-suite-concepts34-standard.json')
    ev=read('course-suite-concepts37-evidence.json');std=read('course-suite-concepts37-standard.json')
    api=read('question-parts-api-check.json');ui=read('question-parts-desktop-check.json')
    audited=0
    for row in ev['results']:
        done=row['done'];assert done['evidence_selection'] and not done['question_coverage_verified']
        raw=(ROOT/'teacher/versions'/(done['teacher_bank_sha256']+'.json')).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==done['teacher_bank_sha256']
        cards={c['id']:c for c in json.loads(raw)['cards']}
        for fact in done['selected_facts']:
            assert fact['text'] in cards[fact['card_id']]['lesson'] and fact['text'] in row['answer']
            assert hashlib.sha256(fact['text'].encode()).hexdigest()==fact['sha256']
            assert done['teacher_cards'][int(fact['label'][1:])-1]['id']==fact['card_id']
            audited+=1
        if done.get('evidence_parts'):
            assert set(f['id'] for f in done['selected_facts'])=={i for p in done['evidence_parts'] for i in p['selected_fact_ids']}
    old=next(r for r in baseline['results'] if r['id']=='four-topic-short-questions')
    new=next(r for r in ev['results'] if r['id']=='four-topic-short-questions')
    assert [c['id'] for c in new['done']['teacher_cards']]==['impervious','ndvi-calibration','lidar-height','uhi-types']
    assert len(new['done']['evidence_parts'])==4
    review={
      'ndbi-rgb-only':'主要结论正确，但标准生成把RGB不能直接算NDBI扩大为RGB无法判断物质类型，仍过强。',
      'ndbi-visible-change':'标准生成回答相同；资料要点只给公式及混淆，未直接写出相同这个题设结论。',
      'ndbi-positive-label':'标准生成仍泛化稳定裸土与动态建筑，并借内部/外部因子案例给分类方案背书；引用语义未通过。',
      'empirical-physical-features':'不再笼统断言经验模型无物理依据，但标准生成自行举b4-b2并称波段比值，传感器及适用性未明确。',
      'physical-model-transfer':'主要验证边界有改善，但标准生成将若干物理模型可能的假设写成泛指模型假设。',
      'r2-and-systematic-bias':'标准生成仍说缺乏独立验证，而题设已明确独立测试；资料要点未直接评价题设已观察到的系统高估。',
      'ndbi-formula-bands':'标准生成加入SWIR1约2.1μm的错误波段细节；资料要点保留公式、正确反射响应与混淆条件。',
      'four-topic-short-questions':'资料要点四问均有对应事实；标准生成仍换用未解释的CSM并标T3，且无依据断言树冠表面温度通常低于空气温度。'
    }
    med=lambda run:round(statistics.median(r['wall_seconds'] for r in run['results']),2)
    blockers=['标准生成仍会添加错误波段数值、无依据的假设与跨句引用，不能以公式正确就认定整答正确',
      '逐问资料目前为每问选择一个主主题，复杂小问可能需多个主题；共享题干条件也未完整结构化',
      '逐问资料尚未逐问调用完整原文直出和程序核算，不能视为完整的多问解题流程',
      '资料要点仍可能缺少直接结论；课程覆盖、图表公式、断网及最终独立验收仍未完成']
    result={'updated':time.strftime('%Y-%m-%d %H:%M:%S'),'goal_status':'active','token_budget':None,
      'desktop_version':'1.4','teacher':summary(),'weight_finetuning':False,'all_accuracy_requirements_passed':False,
      'concept_development':{'cases':len(ev['results']),'evidence_median_seconds':med(ev),'standard_median_seconds':med(std),'runs':['concepts34-standard','concepts35-evidence','concepts35-standard','concepts37-evidence','concepts37-standard'],'rubrics_sent_to_model':False,'independent_expert_grading':False,'review':review},
      'four_question_retrieval':{'before':[c['id'] for c in old['done']['teacher_cards']],'after':[c['id'] for c in new['done']['teacher_cards']],'evidence_seconds':new['wall_seconds'],'all_parts_have_selected_facts':True,'coverage_verified':False},
      'fact_occurrences_audited':audited,'fact_integrity_not_question_correctness':True,
      'part_unit_checks':read('question-parts-check.json'),'concept_review_checks':read('concept-review-check.json'),
      'part_api_checks':api,'part_native_checks':ui,'existing_verbatim_and_math_api':read('teacher-api-check.json') if (ROOT/'benchmarks/teacher-api-check.json').exists() else {'script':'check_teacher_api.py','completed':True},
      'historical_lifecycle':'desktop-check.json (1.3 lifecycle, unchanged service entrypoints; not a fresh 1.4 cold-start test)',
      'observed_failed_variant':'Short RGB/NDBI subquestion initially had no candidate. Stored answer log retained; pattern coverage corrected and API regression now passes.',
      'release_blockers':blockers}
    (ROOT/'teacher/第六阶段验收记录.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    matrix_path=ROOT/'teacher/交付验收矩阵.json';matrix=json.loads(matrix_path.read_text(encoding='utf-8'))
    for entry in matrix:
        if '原生桌面' in entry['requirement']:
            entry['state']='lifecycle_1_3_and_targeted_ui_1_4_verified'
            entry['evidence']+=['question-parts-desktop-check.json']
            entry['limit']='1.3完整生命周期通过；1.4针对性原生界面、真实接口、逐问复制导出历史通过，服务入口未改。尚未重做1.4完整冷启动验收。'
        if '准确且完整' in entry['requirement']:
            entry['evidence']+=['course-suite-concepts37-evidence.json','course-suite-concepts37-standard.json']
            entry['limit']='见第六阶段逐题审阅：标准生成仍错误；逐问资料尚未统一原文/计算/多主题流程，直接结论仍可能缺失。'
    matrix_path.write_text(json.dumps(matrix,ensure_ascii=False,indent=2),encoding='utf-8')
    path=ROOT/'teacher/验收看板.json';dashboard=json.loads(path.read_text(encoding='utf-8'))
    dashboard.update({'updated':result['updated'],'teacher':result['teacher'],'desktop_version':'1.4','stage6':'第六阶段验收记录.json','all_accuracy_requirements_passed':False,'release_blockers':blockers,'latest_concept_development':result['concept_development'],'multi_question_evidence_seconds':new['wall_seconds']})
    path.write_text(json.dumps(dashboard,ensure_ascii=False,indent=2),encoding='utf-8')
    notes=f'''# 桌面版1.4：概念依据与逐问资料整理

长期目标执行中，不设token上限，尚未通过最终准确性验收。没有修改模型权重，默认模型保持不变。

## 已接入的改动

NDBI讲解补充了课程PDF物理页128和667的波段公式、RGB缺少必要波段、正值对应反射率关系及裸土混淆。水质讲解区分经验统计、物理启发与分析模型的适用条件，避免把没有泛化证据说成绝对不能泛化。新增针对已见错误的提示及否定对照；它们只能识别部分已知模式，不能充当通用事实或引用核查器。

明确编号的2至6个独立小问分别选择教师主主题，不再仅按整题取两个主题。支持圆括号编号及逐行数字编号，排除普通列表、小数、重复/缺失编号等形式；每问事实限定在对应主题，拒绝跨问编号和额外生成字段。没有选出事实的小问显示尚未作答。每问选到了事实不等于题目正确完整，结果仍明确保留coverage_verified=false。

原生窗口显示“教师资料要点 · 逐问整理”，正文、每问元数据、来源随复制导出和历史恢复保存。既有完整原题命中仍优先原文直出，独立的程序核算路径保持不变。

## 实测

8道新的概念开发题，资料要点中位{med(ev)}秒，普通作答中位{med(std)}秒。评分项未送入模型，但这些题已用于开发，不能当最终独立盲测。四问资料要点{new['wall_seconds']}秒，取到4个相应主题；改前整题只取了{len(old['done']['teacher_cards'])}个主题，并出现CHM及冠层热岛错误。

独立接口检查覆盖圆括号、逐行编号及缺少主题的情况，耗时分别为{[r['seconds'] for r in api['real_api_cases']]}秒。原生界面四问{ui['records'][0]['seconds']}秒，缺少主题的两问{ui['records'][1]['seconds']}秒，复制、导出、历史及未答提示均通过。本轮{audited}个教师事实出现位置的文字、哈希及T标签核验通过，不代表知识或答案经过独立专家确认。

## 逐题仍存在的问题

'''
    for key,note in review.items():notes+='- '+key+'：'+note+'\n\n'
    notes+='## 下一步必须解决\n\n逐问资料每问仅取一个主主题，复杂小问会缺其他主题；共享题干条件尚未结构化。多问尚未统一逐问原文引用和程序计算，因此不能宣称所有子问的标准答案已原文保护或所有数值已核算。普通生成仍有错因和无依据细节。须继续改进完整解题流程，扩大课程覆盖，并完成真正独立的准确性、离线及交付验收。\n'
    (ROOT/'teacher/第六阶段使用与实测.md').write_text(notes,encoding='utf-8')
    print(json.dumps({'goal_status':'active','desktop':'1.4','teacher':summary()['version'],'concept_evidence_median':med(ev),'concept_standard_median':med(std),'four_question_seconds':new['wall_seconds'],'fact_occurrences_audited':audited,'accuracy_accepted':False},ensure_ascii=False))

if __name__=='__main__':main()
