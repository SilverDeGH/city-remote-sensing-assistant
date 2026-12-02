"""Record actual stage results and preserve unresolved acceptance requirements."""
from pathlib import Path
import json,time,statistics,hashlib,shutil
from core import ROOT
import teaching

def read(rel):return json.loads((ROOT/rel).read_text(encoding='utf-8'))
def write(rel,data):(ROOT/rel).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
now=time.strftime('%Y-%m-%d %H:%M:%S')
api=read('benchmarks/composite-api-check.json');desktop=read('benchmarks/composite-desktop-check.json')
lifecycle=read('benchmarks/composite-lifecycle-check.json');cold=read('benchmarks/desktop-check.json');local=read('benchmarks/local-only-check.json')
concepts=read('benchmarks/course-suite-concepts38-evidence.json')
standard=read('benchmarks/course-suite-concepts38-standard-parts.json')
report={'updated':now,'goal_status':'active','token_budget':None,'desktop_version':'1.5','teacher':teaching.summary(),
 'all_accuracy_requirements_passed':False,'weight_finetuning':False,
 'mixed_api':api,'mixed_desktop':desktop,'cancellation_and_model_unavailable':lifecycle,'full_desktop_lifecycle':cold,'process_local_only':local,
 'concept_evidence':{'cases':len(concepts['results']),'median_seconds':concepts['summary']['median_seconds'],'max_seconds':max(r['wall_seconds'] for r in concepts['results']),'four_part_seconds':next(r['wall_seconds'] for r in concepts['results'] if r['id']=='four-topic-short-questions'),
   'review':'四问均选择了对应事实；NDBI相同波段的题目仍缺少直接写明相同的结论；R²题引用未验证单湖的条件句，可能与题设独立测试混淆。事实原样不等于全题正确。','independent_final_exam':False},
 'standard_four_parts':{'seconds':standard['results'][0]['wall_seconds'],'accuracy_accepted':False,'review':['第一问又扩大为仅靠RGB无法有效区分地物，并将指数混淆扩展到可见光，所引教师材料不直接支持。','第三问仍先写CHM=CSM−DTM，与教师及课程常用DSM−DTM的表达不一致；虽随后解释DSM，容易影响填空作答。','四个小问均处理并重映射出处，但这些引用是否支持具体生成句未获得全面验证。'],'record':'benchmarks/course-suite-concepts38-standard-parts.json'},
 'routing':{'per_part_verbatim_before_calculation_before_model':True,'shared_prefix_preserved_except_entire_instruction':True,'source_and_teacher_labels_remapped':True,'verbatim_body_never_remapped':True,'invalid_local_citation_cannot_become_valid_global':True,'model_error_does_not_hide_later_quotes':True,'dependent_questions_kept_together':True,'teacher_topics_per_independent_part':2,'question_coverage_verified':False},
 'limits':['标准生成仍可能添加不准确事实或不受出处支持的结论，逐问流程不是事实校验器。','资料要点可能漏掉直接结论与细分主题，教师讲解不是官方答案。','共享题干被保留，但未实现任意条件的语义解析；相互依赖的小问保留整题作答。','完整生命周期深入推理停止14秒左右，首字/停止延迟仍需改进。','仅完成Python进程禁止外部连接的测试，尚未进行Windows系统级断网验收。','开发题不可充当最终独立验收；4804页图表公式未逐页人工核对。'],
 'code_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'app').glob('*.py')}}
write('teacher/第七阶段验收记录.json',report)
board=read('teacher/验收看板.json')
board.update({'updated':now,'desktop_version':'1.5','goal_status':'active','token_budget':None,'stage7':'第七阶段验收记录.json','all_accuracy_requirements_passed':False,'release_blockers':report['limits'],
 'latest_mixed_api':{'requests':len(api['records']),'min_seconds':min(r['seconds'] for r in api['records']),'max_seconds':max(r['seconds'] for r in api['records']),'tokens':0},
 'latest_concept_evidence':report['concept_evidence'],'current_cold_start_test':cold,'process_local_only_test':local})
write('teacher/验收看板.json',board)
matrix=read('teacher/交付验收矩阵.json')
matrix[0].update({'state':'lifecycle_1_5_and_mixed_ui_verified','evidence':['benchmarks/desktop-check.json','benchmarks/composite-desktop-check.json','benchmarks/composite-lifecycle-check.json'],'limit':'1.5完整冷启动、预热、普通生成、原页、复制导出、收藏历史及退出通过；深入推理取消14.28秒，混合题取消2.14秒。'})
matrix[3].update({'state':'local_runtime_and_python_egress_block_test_verified','evidence':['benchmarks/local-only-check.json','app/launcher.py'],'limit':'禁止Python进程非回环连接后，新检索器加载、原文、计算、资料筛选及标准生成通过；Ollama原生进程未受该拦截，尚无系统级断网验收。'})
matrix[4].update({'state':'incomplete','evidence':matrix[4]['evidence']+['benchmarks/composite-api-check.json','benchmarks/course-suite-concepts38-evidence.json'],'limit':'逐问原文/计算/两主题流程已实现并验证；标准模型事实与引用、资料要点直接结论及复杂题覆盖仍未全部通过。'})
write('teacher/交付验收矩阵.json',matrix)
note=f'''# 第七阶段：完整逐问作答与桌面版1.5

更新：{now}。长期目标仍为 active，无 token 预算；最终准确性未通过。

## 已实现并验证

明确编号的2至6个独立小问在所有模式下分别走完整流程：原文命中 → 范围明确的程序核算 → 检索后资料要点或模型生成。整题完整原文仍具有最高优先级。每个独立小问按自身内容检索，最多选择两个教师主题。共同题干条件保留；识别到“上一问”等依赖时保持整题处理。

混合答案的每小问保留题型、方法、有效题干、原始局部结果及全局出处映射。原文正文不经过Markdown或编号改写；引用在原文正文外注明。无效局部引用不能因后续全局编号增加而变成有效。一个小问失败不掩盖后续原文和计算。用户停止后已完成小问可以保存为“未完成”历史。

## 本机实测

- 一道绿视率原文加三道计算，三种模式及两种编号共6次：{min(r['seconds'] for r in api['records']):.3f}–{max(r['seconds'] for r in api['records']):.3f}秒，均0生成token，原文逐字保持。
- 概念/未知/原文三小问混合：{api['evidence_unknown_mix_seconds']}秒；未知问明确未答，后续原文仍显示。
- 8道概念开发题资料要点中位数{concepts['summary']['median_seconds']}秒；其中4小问逐问整理{report['concept_evidence']['four_part_seconds']}秒。该速度不能代替准确率。
- 新版完整冷启动、预热、原页345、复制导出、历史收藏、资料筛选及退出停止服务通过。普通生成{cold['generation_seconds']}秒，深入推理取消{cold['cancellation_seconds']}秒。
- 实际接口混合题取消{lifecycle['cancellation_seconds']}秒；后续小问未启动、已完成问保留、请求锁释放。另强制模型不可用时，原文/计算/未答/后续原文顺序正常。
- 禁止Python进程外部连接后，新检索器加载和混合答案、普通生成均成功，未观察到外连尝试。这只验证Python进程，未关闭Windows网络或拦截Ollama原生进程。

## 仍需完成

普通4B模型仍可能增加不准确细节及引用；资料要点保留措辞仍可能缺直接结论。例如相同SWIR/NIR的题未明写“NDBI相同”，独立测试R²题可能选到“单湖未经验证”的无关条件句。逐问只是完整处理流程，不是准确性证明。最终冻结试卷、课程覆盖、图表公式及系统级断网验收仍未完成；没有进行权重微调，不保证考试成绩。

原始结果在benchmarks，长期状态在teacher/验收看板.json，交付要求在teacher/交付验收矩阵.json。正常关闭旧窗口后重新双击E:\\城市遥感助手\\城市遥感助手.exe加载1.5。
'''
(ROOT/'teacher/第七阶段使用与实测.md').write_text(note,encoding='utf-8')
for name in ['使用说明.md','桌面版使用说明.md']:
    p=ROOT/name;s=p.read_text(encoding='utf-8')
    start=s.index('桌面版1.4在')
    end=s.index('匹配到课程完整原文时',start)
    replacement='''桌面版1.5在所有模式中按明确编号分别处理2至6个独立小问，可使用“（1）……（2）……”或逐行“1. ……”。每问先查完整原文，再尝试范围明确的程序核算，其余分别检索作答。共同题干条件会保留；若识别到“上一问”等依赖，则保留整题处理。每问最多选择两个教师主题，不保证覆盖复杂小问的全部细节。

混合答案中原文正文逐字保留，其引用标在正文之外；教师要点和模型答案各自列出处。小问失败会标记未完成并继续其余小问；停止时已完成小问可存入“未完成”历史。复制与导出保留原始正文。完整流程不代表全题已正确，模型生成仍需核对；计算若只给公式没有数值，仍未完成。

最新实测及未解决问题见 `teacher/第七阶段使用与实测.md`，完整交付要求见 `teacher/交付验收矩阵.json`。混合原文加三计算六次实测约0.7–1.8秒；四个概念小问资料整理约9.2秒，不能推广到所有问题。新版完整冷启动/预热/退出检查通过；深入推理停止仍可能等待约14秒。已做Python进程限制外连测试，尚未完成系统级断网验收。系统仍在长期优化中。

'''
    s=s[:start]+replacement+s[end:];p.write_text(s,encoding='utf-8')
backup=ROOT/'backups'/('desktop15-'+time.strftime('%Y%m%d-%H%M%S'));backup.mkdir(parents=True)
files=list((ROOT/'app').glob('*.py'))+list((ROOT/'app').glob('*.cs'))+list((ROOT/'app').glob('*.html'))+list((ROOT/'app').glob('*.md'))+list((ROOT/'teacher').rglob('*'))
files +=[ROOT/'使用说明.md',ROOT/'桌面版使用说明.md',ROOT/'城市遥感助手.exe']
files +=[ROOT/p for p in ['benchmarks/composite-api-check.json','benchmarks/composite-desktop-check.json','benchmarks/composite-lifecycle-check.json','benchmarks/local-only-check.json','benchmarks/desktop-check.json','benchmarks/course-suite-concepts38-evidence.json','benchmarks/course-suite-concepts38-standard-parts.json']]
manifest=[]
for file in files:
    if not file.is_file():continue
    relative=file.relative_to(ROOT);target=backup/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(file,target)
    digest=hashlib.sha256(file.read_bytes()).hexdigest();assert hashlib.sha256(target.read_bytes()).hexdigest()==digest
    manifest.append({'path':str(relative),'bytes':file.stat().st_size,'sha256':digest})
(backup/'manifest.json').write_text(json.dumps({'created':now,'files':manifest,'note':'Source, teacher and evaluation snapshot; installed runtime/models/index remain in E root.'},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'report':'teacher/第七阶段验收记录.json','backup':str(backup),'verified_files':len(manifest),'goal':'active','token_budget':None},ensure_ascii=False))
