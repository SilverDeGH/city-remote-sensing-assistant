"""Preserve stage 8 findings, including failed candidates and incomplete answers."""
from pathlib import Path
import json,time,hashlib,shutil
from core import ROOT
import teaching

def read(rel):return json.loads((ROOT/rel).read_text(encoding='utf-8'))
def write(rel,data):(ROOT/rel).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
now=time.strftime('%Y-%m-%d %H:%M:%S')
source=read('benchmarks/source-evidence-api-check.json');native=read('benchmarks/source-evidence-desktop-check.json')
ranking=read('benchmarks/retrieval-policy-comparison.json');local=read('benchmarks/local-only-check.json')
evidence=read('benchmarks/course-suite-source-review38-evidence.json');standard=read('benchmarks/course-suite-source-review38-standard.json')
initial={'stage':'Initial source extraction before concept guard and balanced sentence splitting','date':now,
 'observed_failures':[{'question':'解释最小距离分类法的基本原理。','selected_wrong_method':'最邻近法分类','source':{'file':'分类-变化检测汇总(1).pdf','page':58},'observation':'源文本逐字一致，但方法名不等于所问题目，不能视为正确作答。','fix':'明确定义/原理题要求对应概念名称在候选页出现；已加对照检查，当前明确资料不足。'},
 {'question':'解释监督分类中的最大似然分类方法及其假设。','observation':'按句号切分导致括号内的说明拆成不完整片段。','fix':'括号内句号不再切分，只有括号闭合的完整原句进入候选。'},
 {'question':'简述平行管道分类中待分类像元的判别依据。','observation':'当前检索只有方法列表，没有合格完整原句，最初测试错误地要求必须有摘录。','fix':'保留资料不足结果；修改测试仅验证不编造，不将放弃作答算成覆盖通过。'}],
 'not_an_accuracy_score':True}
write('benchmarks/source-evidence-initial-findings.json',initial)
report={'updated':now,'goal_status':'active','token_budget':None,'desktop_version':'1.6','teacher':teaching.summary(),
 'all_accuracy_requirements_passed':False,'weight_finetuning':False,
 'source_extraction':{'record':'benchmarks/source-evidence-api-check.json','new_questions':len(source['cases']),'with_selected_source_facts':sum(bool(r['done'].get('selected_facts')) for r in source['cases']),'abstained':sum(not r['done'].get('selected_facts') for r in source['cases']),'wording_and_full_page_offsets_checked':True,'sha256_checked':True,'original_math_and_quote_priority_preserved':True,'teacher_absent_fallback_only':True,'full_question_coverage_verified':False},
 'source_native':native,'initial_failures_preserved':'benchmarks/source-evidence-initial-findings.json',
 'ranking_candidate':{'activated':False,'summary':ranking['summary'],'observation':'目标页/关键词命中代理指标未形成稳定改善，保留原排序。页命中不等于回答正确；部分新排序页实际比预设目标页更有解释性。'},
 'teacher_source_correction':{'file':'200310城市绿度空间遥感-立体.pdf','physical_page':55,'statement':'树冠高度模型是冠层表面模型与DTM之差；冠层表面模型需在DSM基础上滤除非植被信息。','effect':'不把定义过的CSM−DTM仅因缩写不同判错；补上植被筛选条件，不能把含建筑的完整差值全当树高。','source_hashes_verified':True,'evidence_run':'benchmarks/course-suite-source-review38-evidence.json','standard_run':'benchmarks/course-suite-source-review38-standard.json',
 'review':{'evidence':'两题都有相关既有讲解及必要的植被筛选/参考验证条件；第二题未直接写不必然矛盾，仍需读者结合解释。','standard':'两题主要判断正确；第二题仍把改进分水岭、NDVI阈值与投票法等具体可选方法写成必须，不能认为生成已全部正确。'},
 'timings':{'evidence_seconds':[r['wall_seconds'] for r in evidence['results']],'standard_seconds':[r['wall_seconds'] for r in standard['results']]}},
 'process_local_only':local,
 'release_blockers':['标准生成仍可能将案例中的可选具体方法写成必需步骤，或引用未直接支持的论断。','有教师主题但其事实未充分回答时，尚未自动融合课程原句；资料要点仍可能缺直接结论。','新课件摘录检查3题只1题有完整支持，另2题明确未答；不能把拒答当课程覆盖完成。','OCR、公式排版损坏、表格及跨页片段尚无法稳定自动作答；原文相同也不保证题意对应。','最终独立冻结试卷、课程主要章节覆盖和系统级断网验收仍未完成。','当前1.6完成针对性原生界面与接口回归；完整冷启动/退出最近通过版本为1.5。'],
 'code_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'app').glob('*.py')}}
write('teacher/第八阶段验收记录.json',report)
board=read('teacher/验收看板.json');board.update({'updated':now,'desktop_version':'1.6','teacher':teaching.summary(),'stage8':'第八阶段验收记录.json','goal_status':'active','token_budget':None,'all_accuracy_requirements_passed':False,'release_blockers':report['release_blockers'],'source_extraction':report['source_extraction'],'teacher_source_correction':report['teacher_source_correction'],'process_local_only_test':local})
write('teacher/验收看板.json',board)
matrix=read('teacher/交付验收矩阵.json')
matrix[0].update({'state':'lifecycle_1_5_and_targeted_ui_1_6_verified','evidence':matrix[0]['evidence']+['benchmarks/source-evidence-desktop-check.json'],'limit':'完整冷启动/退出最近通过1.5；1.6新增源原文显示、混合编号、复制导出、历史恢复针对性检查通过。'})
matrix[4]['evidence']+=['benchmarks/source-evidence-api-check.json','benchmarks/course-suite-source-review38-evidence.json','benchmarks/course-suite-source-review38-standard.json']
matrix[4]['limit']='教师库无主题时可从检索课程原句中选择原文；3个新增检查仅1题有支持、另2题未答。教材核查补上树高估计植被筛选条件；标准生成仍有可选方法必需化、事实与引用问题。'
matrix[6]['limit']='28主题、28示例、48处课程页关联；本轮按教材原文修正树高概念。没有权重微调，不将资料强化称为训练完成。'
write('teacher/交付验收矩阵.json',matrix)
note=f'''# 第八阶段：教材核对与课件原句补充（1.6）

更新：{now}。长期目标保持active，不设token预算；全部准确性要求尚未通过。

## 新增功能

“资料要点”在教师库没有匹配主题时，尝试从已检索课程材料中选择最多4条完整原句。每条保留文件、PDF物理页码、原页文本起止位置和SHA256。只允许选择已有编号，禁止输出新写的事实；原文正文不经过Markdown重排。混合题中的原句保持不变，其引用单独重编号，复制导出和历史保留原文。原文答案直出和程序核算仍在前。

这是课程摘录，不能当成已经匹配到整题标准答案，也不证明全题覆盖。当前不自动使用OCR或明显排版损坏的公式片段。来源、条件或完整语句不足时明确未答。

## 实测与发现

- 新增三道分类方法检查中，最大似然分类可摘取原句；最小距离和平行管道两题没有合格的直接材料，明确未答。不能说三题都正确完成。
- 原始检查记录最大似然约{source['cases'][0]['seconds']}秒，混合题约{source['mixed']['seconds']}秒；后续真实原生界面单题{native['records'][0]['seconds']}秒、混合题{native['records'][1]['seconds']}秒。首次检索和缓存状态不同，不推广为全部题耗时。
- 初版误选了最邻近分类来回答最小距离分类。已增加概念对应检查，当前不再给出该误答。初版还拆断括号中的条件，已修复分句边界。失败记录保留在benchmarks/source-evidence-initial-findings.json。
- 教材《200310城市绿度空间遥感-立体.pdf》物理第55页明确采用“冠层表面模型与DTM之差”，并要求从DSM滤除非植被。这使先前仅因CSM写法不同而怀疑答案的判断需要收窄；定义清楚、条件正确时CSM表述可成立。教师3.8已补上条件，现有28主题、28示例、48处关联页，未微调权重。
- 教材核对两题，资料要点耗时{[r['wall_seconds'] for r in evidence['results']]}秒；标准参考耗时{[r['wall_seconds'] for r in standard['results']]}秒。标准参考仍把某些具体算法写成必须，尚不能判为全答正确。
- 检索排序候选未启用：本轮12题目标页代理检查原排序top4命中11，候选9；这些指标只衡量预设页/关键词，部分候选页本身有价值，不能作为模型准确率。
- 教师资料选择、原文优先、六次三模式混合计算、未知题不编造及Python进程禁止非本地连接的回归检查通过。后者包含新课件摘录，不等于Windows系统级断网验收。

## 剩余工作

普通生成仍有专业细节与引用问题；有教师主题却缺少直接结论时尚未融合源摘录；OCR、表格、跨页公式及主要课程章节覆盖仍需检查。开发检查不能充当最终独立考试。不保证零错误或考试通过。

全部记录、模型和程序保存在E盘。正常关闭旧窗口后重新双击E:\\城市遥感助手\\城市遥感助手.exe载入1.6，用户原有窗口及草稿未被强制关闭。
'''
(ROOT/'teacher/第八阶段使用与实测.md').write_text(note,encoding='utf-8')
for name in ['使用说明.md','桌面版使用说明.md']:
    p=ROOT/name;s=p.read_text(encoding='utf-8').replace('28道异题示例、47处课程页关联','28道异题示例、48处课程页关联')
    s+='''

## 桌面版1.6：无教师主题时选取课程原句

选择“资料要点”时，若教师主题没有匹配，系统会尝试从检索到的课件/书稿中选择最多4条完整原句，显示“课程原文摘录 · 未改写”。保留文件、页码、原页文字位置及原句校验值，混合题、复制导出与历史仍保持原句。它是与题目相关的材料片段，不是已证明完整的标准答案；找不到支持时明确未答，不用相近方法冒充。OCR、表格和排版损坏公式仍需核对原页。

教师3.8按教材补充：CHM在植被区域可用DSM−DTM；教材“冠层表面模型−DTM”也可成立，须过滤建筑等非植被并定义缩写。标准参考仍可能将可选算法写成必须，不能仅凭有引用就认定正确。详见 `teacher/第八阶段使用与实测.md`，最终独立验收尚未完成。
'''
    p.write_text(s,encoding='utf-8')
p=ROOT/'teacher/长期目标验收计划.md';s=p.read_text(encoding='utf-8').replace('26个知识主题、26道异题示例、41处课程页面','28个知识主题、28道异题示例、48处课程页面')
s+='\n\n## 2026-11-13第八阶段更新\n\n当前1.6支持无教师主题时从课程选择完整原句，3.8按教材修正冠层表面/DSM概念与植被筛选。完整生命周期最近通过1.5，1.6针对性界面/混合题/原文/计算/来源位置及本地连接检查通过。最终准确性、章节覆盖、独立冻结测试与系统断网验收仍未通过，目标继续active且无token预算。详情见第八阶段验收记录.json。\n'
p.write_text(s,encoding='utf-8')
backup=ROOT/'backups'/('desktop16-'+time.strftime('%Y%m%d-%H%M%S'));backup.mkdir(parents=True)
files=list((ROOT/'app').glob('*.py'))+list((ROOT/'app').glob('*.cs'))+list((ROOT/'app').glob('*.html'))+list((ROOT/'app').glob('*.md'))+list((ROOT/'teacher').rglob('*'))
files +=[ROOT/'使用说明.md',ROOT/'桌面版使用说明.md',ROOT/'城市遥感助手.exe']
files +=list((ROOT/'benchmarks/suites').glob('*.json'))
files +=[ROOT/p for p in ['benchmarks/source-evidence-api-check.json','benchmarks/source-evidence-desktop-check.json','benchmarks/source-evidence-initial-findings.json','benchmarks/retrieval-policy-comparison.json','benchmarks/course-suite-source-review38-evidence.json','benchmarks/course-suite-source-review38-standard.json','benchmarks/local-only-check.json','benchmarks/composite-api-check.json']]
manifest=[]
for file in files:
    if not file.is_file():continue
    relative=file.relative_to(ROOT);target=backup/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(file,target)
    digest=hashlib.sha256(file.read_bytes()).hexdigest();assert hashlib.sha256(target.read_bytes()).hexdigest()==digest
    manifest.append({'path':str(relative),'bytes':file.stat().st_size,'sha256':digest})
(backup/'manifest.json').write_text(json.dumps({'created':now,'files':manifest,'note':'Source/teacher/evaluation snapshot. Runtime, models and index remain installed in E root.'},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'report':'teacher/第八阶段验收记录.json','backup':str(backup),'verified_files':len(manifest),'goal':'active','token_budget':None},ensure_ascii=False))
