"""Record quantization rejection, task-scope changes and unpassed accuracy gates."""
import json,hashlib,time,shutil
from core import ROOT

def read(name):return json.loads((ROOT/name).read_text(encoding='utf-8'))
def write(name,data):(ROOT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    now=time.strftime('%Y-%m-%d %H:%M:%S')
    quant=read('benchmarks/quantization-pair-stage13.json')
    assert quant['restored'] and len(quant['cases'])==8
    assert all(len(c['variants'])==2 and c['variants'][0]['messages_sha256']==c['variants'][1]['messages_sha256'] and c['variants'][0]['options']==c['variants'][1]['options'] for c in quant['cases'])
    baseline_notes={
      'urban-park-research':'增加5点和1.5米参数，缺清晰建园前后因果设计。',
      'green-network-equity':'搬用公园分类门槛和相关系数，并由相关性推群体偏好。',
      'industrial-thermal-controls':'夜间场景泛套太阳高度，单次不热原因缺证据。',
      'flood-map-validation':'加入非必需点云及2米参考、强制转移矩阵，物理条件未充分限定。',
      'earthquake-anomaly-design':'未预固定报警规则/窗口，将单次误漏报与统计假设否定混淆。',
      'fusion-generalization-design':'将全色锐化跨传感器实验作为时空融合未见日期验证参考，任务错配。',
      'water-transfer-design':'套具体传感器融合和2013太湖案例，中心波长近不保证可直接替代。',
      'multisensor-index-limits':'混用Landsat热参数，强制原生分辨率一致与UTM50N，缺题设根据。'}
    q8_notes={
      'urban-park-research':'仍有5点/1.5米/1分钟且强制NDVI和特定温度反演，未可靠减少案例参数。',
      'green-network-equity':'增加15分钟/100米和随机森林等参数方法；仍由-0.271案例相关性推需求。',
      'industrial-thermal-controls':'重新套1.645/3倍阈值，以夜间日照反射作干扰，并由下一景不热推非持续生产，证据不足。',
      'flood-map-validation':'无根据加入InSAR高精度DEM与相位解缠，双次散射方向和面积方法仍混乱。',
      'earthquake-anomaly-design':'新增7天窗口；把控制混杂写成确保异常与地震无因果关系，逻辑反转。',
      'fusion-generalization-design':'仍引用PanDiff/PSGAN锐化案例；把测试分布差异写成必须，不足以验证时空泛化。',
      'water-transfer-design':'较少具体传感器数字，但仍强加夏秋水华场景，须继续核对其逐句支持，不能据此给准确率。',
      'multisensor-index-limits':'遗漏S2无热红外的明确限制；新增1天门槛/UTM50N与所有提取必须多时相等无依据要求。'}
    qreviews=[]
    for case in quant['cases']:
        for v in case['variants']:
            qreviews.append({'id':case['id'],'model':v['model'],'seconds':v['seconds'],
                             'answer_sha256':hashlib.sha256(v['answer'].encode()).hexdigest(),
                             'finding':(baseline_notes if v['model']=='urban-rs-fast:latest' else q8_notes)[case['id']]})
    scope=read('benchmarks/scope-pair-stage13.json')
    scope_notes={
      'temporal-original':{'baseline':'仍以锐化的跨传感器案例背书时空融合。','scoped':'删除S5/S6错配案例，保留独立日期/区域验证；仍擅加具体传感器和云比例，未完整消除事实外推。'},
      'temporal-new-holdout':{'baseline':'把验证真值要求为与预测日期独立，混淆数据留出与时间对齐。','scoped':'未触发排除、提示完全相同；保留同一日期错误，不能声称修复。'},
      'temporal-new-change':{'baseline':'训练样本一词误选监督分类，误套类别体系与空间外推泄漏。','scoped':'未触发排除、提示相同；仍分类混用并新增案例日期，输出差异不可归因于筛选。'},
      'mixed-comparison':{'baseline':'将时空融合限为LST，全色锐化说成没有物理量、只能视觉或分类验证，均过度概括。','scoped':'混合任务按设计保留资料，提示相同；仍有相同能力与验证错误。'}}
    sreviews=[]
    for case in scope['cases']:
        same=case['variants'][0]['messages']==case['variants'][1]['messages']
        for v in case['variants']:
            sreviews.append({'id':case['id'],'variant':v['variant'],'answer_sha256':hashlib.sha256(v['answer'].encode()).hexdigest(),
                             'finding':scope_notes[case['id']][v['variant']],'same_prompt_pair':same})
    api=read('benchmarks/fusion-api-stage13.json')
    api_notes={
      ('truth-date','标准参考'):'直接结论与目标日期对齐正确；但错误排除同日所有输入和邻近日期细影像，未区分合法目标日粗观测、参考日粗/细输入与目标日细真值。',
      ('truth-date','资料要点'):'所选两条原有教师句保留独立性和真值匹配条件，未扩写；不证明覆盖所有输入分支。',
      ('change-heldout','标准参考'):'不再选监督分类教师卡，增加匹配真值和稳定/变化区分别报告；“排除训练数据与真值时间重叠”等仍过强。',
      ('change-heldout','资料要点'):'日期、真值及变化/稳定区教师句与校验值一致；仍是要点而非完整研究方案。',
      ('task-comparison','标准参考'):'仍把时空融合仅当LST、锐化验证仅当视觉/分类，教师新增区分未充分传入生成。',
      ('temporal-source','标准参考'):'未再引入PanDiff或RSPrompt，包含分层/真值匹配；仍任意引用年份组合、基线口径不严。'}
    areviews=[]
    for item in api['results']:
        areviews.append({'id':item['id'],'mode':item['mode'],'answer_sha256':hashlib.sha256(item['answer'].encode()).hexdigest(),
                         'finding':api_notes[(item['id'],item['mode'])]})
    review={'updated':now,'reviewer':'Codex AI content review; not independent expert grading',
            'exam_accuracy_score':None,'quantization':{'items':qreviews,'median_seconds':quant['median_seconds'],
              'median_tokens_per_second':quant['median_tokens_per_second'],'same_prompts_options_verified':True,
              'candidate_selected':False,'default_restored':True,
              'hardware_limit':'Q8 has partial CPU placement under current automatic allocation. Forced all-GPU allocation was not tested; observed accuracy regression independently rejects promotion.'},
            'scope_trial':{'items':sreviews,'median_seconds':scope['median_seconds'],
              'causal_limit':'Only one of four paired prompts changed. Prompt caching and nondeterministic GPU execution affect speed/output; do not attribute all paired differences to the gate.'},
            'production_api':areviews,
            'source_scope_clarification':'RSPrompt source is remote-sensing vision-language scene classification, not merely an unrelated NLP paper. It is the task mismatch with temporal fusion that matters.',
            'full_accuracy_accepted':False}
    write('benchmarks/stage13-content-review.json',review)
    teacher=read('teacher/summary.json');native=read('benchmarks/fusion-native-stage13-check.json')
    checks=read('benchmarks/evidence-scope-check-stage13-production.json')
    report={'updated':now,'goal_status':'active','token_budget':None,'teacher':teacher,
            'weight_finetuning':False,'default_model':'urban-rs-fast:latest','default_changed':False,
            'all_accuracy_requirements_passed':False,'exam_accuracy':None,
            'implemented':['按明确遥感任务筛除时空融合题中的全色锐化/场景分类证据，比较题与泛方法资料保留',
                           '相同任务约束用于教师选题，避免训练样本触发无关监督分类讲解',
                           '教师3.13补充任务差别、目标日期真值对齐及变化/稳定区分别报告；增加4关联页'],
            'quantization_comparison':'benchmarks/quantization-pair-stage13.json',
            'content_review':'benchmarks/stage13-content-review.json','scope_checks':checks,'native':native,
            'checks':['check_teacher.py','check_teacher2.py','check_evidence_coverage.py','check_evidence_scope.py',
                      'check_evidence_modalities.py','check_source_evidence.py','check_condition_routes_api.py','check_composite.py','check_verbatim.py','check_fusion_native.py'],
            'remaining':['自由生成仍会把目标日粗观测和邻近参考日输入一并禁用；需要明确角色并再次验证。',
                         '自由生成仍将时空融合缩为LST或将锐化验证缩为视觉/分类，需解决资料使用与条件保留。',
                         '主要章节语义覆盖、图表公式、最终独立试卷与系统断网验收仍未完成。'],
            'native_lifecycle_limit':'本轮仅针对性真实原生控件检查，保留已有窗口；完整生命周期最近证据仍为stage10。'}
    write('teacher/第十三阶段验收记录.json',report)
    board=read('teacher/验收看板.json');board.update(updated=now,teacher=teacher,latest_stage='第十三阶段验收记录.json',
      stage13='第十三阶段验收记录.json',goal_status='active',token_budget=None,all_accuracy_requirements_passed=False,
      q8_quantization_comparison=review['quantization'],latest_content_review='benchmarks/stage13-content-review.json',
      release_blockers=report['remaining'])
    write('teacher/验收看板.json',board)
    matrix=read('teacher/交付验收矩阵.json')
    for item in matrix:
        if '准确且完整' in item['requirement']:
            item['evidence']=list(dict.fromkeys(item['evidence']+['benchmarks/stage13-content-review.json','benchmarks/fusion-api-stage13.json','benchmarks/fusion-native-stage13-check.json']))
            item['limit']='跨任务资料及教师选题有定向约束，原句要点保留条件；自由生成仍有明确输入角色、日期与能力范围错误。'
        if '教师资料' in item['requirement']:
            item['limit']='教师3.13：32主题、32示例、57关联页、9项核查网络资料。没有权重训练；同模型Q8实测仍有错误且更慢，未采用。'
    write('teacher/交付验收矩阵.json',matrix)
    note='''# 第十三阶段：量化比较与跨任务证据

同一个Qwen3-4B-Instruct-2507以Q4_K_M和Q8_0做8道题成对生成，提示与参数逐对一致，共16份输出。当前Q4中位6.39秒、约67.52 token/s；Q8中位22.46秒、约20.26 token/s。Q8当前自动分配有部分CPU驻留，未测试强制全GPU；但它同时保留或加重了固定阈值、案例泛化与物理错误，因此未选为默认。已恢复并预热常用模型，候选文件校验记录保存在downloads目录。

正式路线新增明确任务冲突检查：时空融合题不再把全色锐化、遥感场景分类资料当直接证据，教师选题也避免由“训练样本”误带监督分类。比较多任务的问题和普通独立验证材料仍可保留。RSPrompt是遥感视觉语言场景分类资料；问题在于任务不对应，不能误称其原始来源只是无关自然语言论文。该规则不等于全面语义蕴含审查。

4道题、8份上下文对照中只有1对提示真正改变；其余是相同提示控制，不能将中位耗时变化都归因于新规则。原题不再带入PanDiff/RSPrompt，但仍有其他未支持细节。新题发现真值日期与输入角色混淆，教师3.13据课程39/43/53页及全色锐化资料补充区分，关联页由53增至57；没有权重训练。

正式API保存6份输出并逐项审查。原生窗口两题资料要点实测2.84/2.92秒，教师句校验、显示与历史恢复通过；保留用户原有窗口和答案。原文不改写、程序核算、条件不足、多问、原文证据与光学/SAR范围回归通过。自由生成仍可能禁用合法同日粗数据/邻近参考数据、将时空融合限于LST或将锐化精度评估限于视觉/分类。这些是尚未解决的问题，不以增加教师资料声称生成已正确。

长期目标保持active、不设token预算。主要章节、图表公式、最终分离试卷与系统断网验收仍待完成，不保证考试通过。所有新增程序、模型、缓存、日志、测试和恢复副本位于E盘。
'''
    (ROOT/'teacher/第十三阶段使用与实测.md').write_text(note,encoding='utf-8')
    for name in ['使用说明.md','桌面版使用说明.md','teacher/长期目标验收计划.md']:
        path=ROOT/name;text=path.read_text(encoding='utf-8')
        text+='\n\n## 第十三阶段更新\n\n教师3.13，57处课程关联页；新增明确任务冲突筛选与教师选题约束。同模型Q8比较更慢且未改善关键错误，默认保持不变。原生资料要点约2.8/2.9秒，条件和原句校验通过；自由生成仍有日期/输入及能力范围错误。目标active、不限token；详情见 `teacher/第十三阶段使用与实测.md`。\n'
        path.write_text(text,encoding='utf-8')
    backup=ROOT/'backups'/('stage13-'+time.strftime('%Y%m%d-%H%M%S'));backup.mkdir()
    files=list((ROOT/'app').glob('*.py'))+list((ROOT/'app').glob('*.md'))+list((ROOT/'app').glob('*.cs'))+list((ROOT/'teacher').rglob('*'))+list((ROOT/'benchmarks/suites').glob('*.json'))
    for pattern in ['*stage13*.json','*stage13*.png']:files+=list((ROOT/'benchmarks').glob(pattern))
    files +=[ROOT/'downloads'/name for name in ['qwen3-4b-instruct-q8-manifest.json','qwen3-4b-instruct-q8-provenance.json','Modelfile-instruct-q8']]
    files +=[ROOT/name for name in ['使用说明.md','桌面版使用说明.md','城市遥感助手.exe']]
    manifest=[]
    for path in dict.fromkeys(files):
        if not path.is_file():continue
        rel=path.relative_to(ROOT);dest=backup/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,dest)
        checksum=sha(path);assert sha(dest)==checksum
        manifest.append({'path':str(rel),'bytes':path.stat().st_size,'sha256':checksum})
    write(str((backup/'manifest.json').relative_to(ROOT)),{'created':now,'files':manifest,'scope':'Code, teacher, selected tests/provenance; installed runtime/model blobs/index are not duplicated.'})
    print(json.dumps({'report':'teacher/第十三阶段验收记录.json','verified_backup':str(backup),'files':len(manifest),'goal':'active','token_budget':None},ensure_ascii=False))

if __name__=='__main__':main()
