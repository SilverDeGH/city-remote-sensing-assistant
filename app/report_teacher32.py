"""Preserve measured gains and failures; do not infer examination accuracy from API success."""
import hashlib,json,statistics,time
from core import ROOT
from teaching import summary

def read(name):return json.loads((ROOT/'benchmarks'/name).read_text(encoding='utf-8'))

def main():
    full=read('course-suite-teacher32-final.json')
    targeted=read('course-suite-teacher32-context-final.json')
    evidence=read('course-suite-transfer32-evidence.json')
    standard=read('course-suite-transfer32-standard.json')
    date_recheck=read('course-suite-transfer32-date.json')
    count=0
    for run in [full,targeted,evidence]:
        for row in run['results']:
            done=row['done']
            if not done.get('evidence_selection'):continue
            raw=(ROOT/'teacher/versions'/(done['teacher_bank_sha256']+'.json')).read_bytes()
            assert hashlib.sha256(raw).hexdigest()==done['teacher_bank_sha256']
            cards={c['id']:c for c in json.loads(raw)['cards']}
            for fact in done['selected_facts']:
                assert fact['text'] in cards[fact['card_id']]['lesson']
                assert fact['sha256']==hashlib.sha256(fact['text'].encode()).hexdigest()
                assert fact['text'] in row['answer']
                assert done['teacher_cards'][int(fact['label'][1:])-1]['id']==fact['card_id']
                count+=1
    review={
      'unmixing-negative-sum':{'evidence':'给约束与核查依据，但未直接说明−0.05违反非负约束。','standard':'明确拒绝负丰度，给出核查方法；尚未独立审查引用。'},
      'net-change-not-new':{'evidence':'缺少填空的数值5、8。','standard':'正文5、8正确，但首行8、3与正文冲突，不能作为合格填空答案。'},
      'nightlight-without-overlap':{'evidence':'有跨传感器说明，但未直接回答灯光与GDP并非恒等关系。','standard':'捏造2005年已接近饱和、无连续观测，并把2025年误称未来；日期上下文已补，尚不据此声称所有问题解决。'},
      'water-high-r2-transfer':{'evidence':'覆盖水光学干扰、跨湖独立验证和偏差指标。','standard':'有跨湖验证，但“经验模型缺乏物理机制支撑”过强；引用仍需独立核对。'},
      'bare-soil-ndbi':{'evidence':'覆盖混淆、单阈值局限及独立验证。','standard':'NDBI机理解释不够准确，并增加未充分支持的改进细节。'},
      'earthquake-correlation':{'evidence':'覆盖相关不等于确定预测、对照及独立事件验证。','standard':'把尚未证明因果写成无直接因果，且T1温度定义并不直接支持地震信号判断。'},
      'ndvi-offset-values':{'evidence':'只有公式及标定条件，未算0.6、0.4及0.2。','standard':'反射率及NDVI算对，但把要求比较的DN归一化差值误换为7000/5000=1.4。'},
      'thermal-finish-vs-raw':{'evidence':'未算300K及26.85℃，还把已给元数据视为缺失并强补不相关条件；后一个问题已修复并做定向检查，计算缺口保留。','standard':'正确给出300K、26.85℃并拒绝重复反演。'}
    }
    def speed(run):return round(statistics.median(r['wall_seconds'] for r in run['results']),2)
    blockers=['标准生成仍有首行与计算正文冲突、误答比较对象、过强因果断言与引用支撑不足',
      '资料要点不能独立完成未被现有程序覆盖的数值题，也可能缺少针对题设的结论',
      '教师主题覆盖、源资料逐项复核和独立冻结题验收仍未完成']
    result={'updated':time.strftime('%Y-%m-%d %H:%M:%S'),'goal_status':'active','token_budget':None,
      'teacher':summary(),'weight_finetuning':False,'all_accuracy_requirements_passed':False,
      'development_14':{'cases':len(full['results']),'median_seconds':speed(full),'run':'course-suite-teacher32-final.json'},
      'new_transfer_8':{'evidence_median_seconds':speed(evidence),'standard_median_seconds':speed(standard),'rubrics_sent_to_model':False,'independent_expert_grading':False,'review':review},
      'targeted_after_final_context_changes':'course-suite-teacher32-context-final.json',
      'date_context_recheck':{'run':'course-suite-transfer32-date.json','seconds':date_recheck['results'][0]['wall_seconds'],'finding':'不再称2025年为未来，但仍无依据声称2025年无公开验证产品及2005—2025存在数据断档；日期提示没有解决数据可得性幻觉。','accepted':False},
      'fact_occurrences_audited':count,'fact_integrity_is_not_answer_correctness':True,
      'regressions':read('product-preconditions-check.json'),'release_blockers':blockers,
      'cleanup':'Previously rejected download-chunk deletion was not retried; files remain.'}
    (ROOT/'teacher/第四阶段验收记录.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    dashboard=ROOT/'teacher/验收看板.json';old=json.loads(dashboard.read_text(encoding='utf-8'))
    old.update({'updated':result['updated'],'teacher':result['teacher'],'stage4':'第四阶段验收记录.json','evidence_mode_median_seconds':speed(full),'all_accuracy_requirements_passed':False,'release_blockers':blockers,'latest_suite':full['summary'],'latest_suite_median_seconds':speed(full),'new_transfer_8':{'evidence_median_seconds':speed(evidence),'standard_median_seconds':speed(standard),'accuracy':'Not accepted; see stage4 item review.'}})
    dashboard.write_text(json.dumps(old,ensure_ascii=False,indent=2),encoding='utf-8')
    notes=f'''# 第四阶段：产品信息与新题迁移检查

长期目标保持执行中，不设token上限；尚未达到最终准确性验收。全部内容保存在E盘。

教师资料扩展到27主题、27异题示例、43处课程页关联。新增热红外产品识别讲解，明确成品解码与原始反演两条路线，保留课件423、427页和已有产品元数据来源；没有微调模型权重。

修复缺少标定信息的NDVI题误选温度资料，以及未选中的灾害主题被强行加到工业热监测答案。信息已给出的温度题不再仅因出现“元数据”就被当成信息缺失。普通生成新增本机当前日期，避免将过去的年份误称未来；这不能证明数据可得，也不能代替事实验证。

14道原开发题资料要点中位耗时{speed(full)}秒。新冻结8题首次运行：资料要点中位{speed(evidence)}秒，普通作答中位{speed(standard)}秒。新题未送评分要点给模型，但由AI编写和审阅，不是独立考试评分；首次运行后的修复必须记作开发，不能继续称盲测。累计核对本轮{count}个事实出现位置的文字、哈希及教师标签，不能据此宣称答案全对。

## 新题暴露的问题

'''
    for key,review_row in review.items():
        notes+='- '+key+'：资料要点——'+review_row['evidence']+' 普通作答——'+review_row['standard']+'\n\n'
    notes+='## 使用建议\n\n原生App入口：`E:\\城市遥感助手\\城市遥感助手.exe`。资料要点用于快速核对依据；未提供具体结果的计算题不能直接抄作填空答案。普通作答的首行、数值、引用及条件仍须核对。原课件完整答案命中仍优先保留原文，未知信息不应猜成确定事实。当前不足以保证通过考试。\n'
    notes+='\n日期上下文修复后的真实接口复测：模型不再把2025年称为未来，但仍无依据断言当年缺少公开验证产品，以及2005—2025存在数据断档。日期提示未解决数据可得性幻觉，此项仍未通过。复测记录：benchmarks/course-suite-transfer32-date.json。\n'
    (ROOT/'teacher/第四阶段使用与实测.md').write_text(notes,encoding='utf-8')
    print(json.dumps({'goal_status':'active','teacher':summary()['version'],'facts_audited':count,'development_median':speed(full),'transfer_evidence_median':speed(evidence),'transfer_standard_median':speed(standard),'accuracy_accepted':False},ensure_ascii=False))

if __name__=='__main__':main()
