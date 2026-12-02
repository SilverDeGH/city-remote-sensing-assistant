"""Write current-stage evidence and a verified E-drive recovery snapshot."""
import json,time,hashlib,shutil
from core import ROOT
from teaching import summary

def read(name):return json.loads((ROOT/name).read_text(encoding='utf-8'))
def write(name,value):(ROOT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')

def main():
    now=time.strftime('%Y-%m-%d %H:%M:%S');teacher=summary()
    review=read('benchmarks/course-wide-stage9-review.json')
    corrected=read('benchmarks/course-suite-stage9-topic-fix.json')
    api=read('benchmarks/source-evidence-api-v2-check.json')
    native=read('benchmarks/source-evidence-desktop-v2-check.json')
    local=read('benchmarks/local-only-check.json')
    assert len(review['baseline_reviews']['standard']['items'])==24
    assert teacher['cards']==32 and teacher['examples']==32
    blockers=[
        '标准生成仍有首行与理由矛盾、概念混淆、案例参数泛化与引用支撑不足；量化更正提示不等于所有计算都正确。',
        '资料要点常缺题设直接结论、综合方案或全部小问；原文逐字保留不能证明答题相关性和完整性。',
        '有教师主题但缺必要事实时尚未自动补充课程原句；OCR、公式、表格、跨页及主要章节覆盖仍待验证。',
        '24题开发集为AI出题与AI内容检查，未完成逐句来源蕴含审计及独立最终试卷验收。',
        '当前仅Python外连限制下运行通过，非Windows系统级断网验收。',
        '1.6完成针对性界面与接口回归；完整冷启动/退出最近记录为1.5。',
    ]
    report={'updated':now,'goal_status':'active','token_budget':None,'desktop_version':'1.6','teacher':teacher,'course_page_links':53,'verified_web_references':8,'weight_finetuning':False,'baseline_content_reviews':48,'experimental_content_reviews':16,'review':'benchmarks/course-wide-stage9-review.json','independent_exam_passed':False,'all_accuracy_requirements_passed':False,'factual_accuracy':None,'default_changed':False,'default_model':'urban-rs-fast:latest','teacher_only_experiment':review['teacher_only_experiment'],'targeted_topic_recheck':{'run':'benchmarks/course-suite-stage9-topic-fix.json','times':[r['wall_seconds'] for r in corrected['results']],'finding':'两题已匹配教师主题，不再选光学体散射或全色锐化案例；仍缺完整直接结论/方案，不能算全题通过。'},'regressions':{'source_api':'benchmarks/source-evidence-api-v2-check.json','source_native':'benchmarks/source-evidence-desktop-v2-check.json','python_local_only':'benchmarks/local-only-check.json','teacher_source_composite_tests':True,'numeric_claim_counterexamples':True,'sar_boundary_counterexamples':True},'new_source_checks':[{'id':c['id'],'seconds':c['seconds'],'selected_facts':len(c['done']['selected_facts'])} for c in api['cases']],'source_test_initial_failure':'测试先要求色调字面词，实际课程原句使用色彩。保留冻结题目，检查接受这两种措辞且仍要求几何与色彩两部分；未改模型答案。','numeric_check_scope':'生成结束追加有限量化编码数量和明确Sentinel-2 B4/NIR错误提示；原文和程序核算分支不改写，非全事实验证。','release_blockers':blockers}
    write('teacher/第九阶段验收记录.json',report)
    board=read('teacher/验收看板.json')
    board.update({'updated':now,'goal_status':'active','token_budget':None,'teacher':teacher,'all_accuracy_requirements_passed':False,'latest_stage':'第九阶段验收记录.json','release_blockers':blockers,'latest_suite':review['baseline_reviews']['standard']['timing'],'latest_suite_median_seconds':review['baseline_reviews']['standard']['timing']['median_seconds'],'wide_content_review':'benchmarks/course-wide-stage9-review.json','process_local_only_test':local,'stage9_topic_recheck':report['targeted_topic_recheck']})
    write('teacher/验收看板.json',board)
    matrix=read('teacher/交付验收矩阵.json')
    for item in matrix:
        if '准确且完整' in item['requirement']:
            item['state']='incomplete';item['limit']='48份宽领域回答已做AI内容审阅，仍有明确错误；资料选择不能替代直接完整答案，未得出考试准确率。'
            item['evidence']=list(dict.fromkeys(item['evidence']+['benchmarks/course-wide-stage9-review.json','benchmarks/course-suite-stage9-topic-fix.json']))
        if item['requirement']=='教师资料和必要时经验证有益的权重训练':
            item['limit']='当前32主题、32示例、53处课程页关联、8项核查网络资料；没有权重微调，资料强化不等于训练完成。'
    write('teacher/交付验收矩阵.json',matrix)
    note=f'''# 第九阶段：宽领域验题与错误拦截

更新：{now}。长期目标继续进行，不设token预算。默认模型仍为4B，桌面版1.6；本阶段未微调模型权重。

当前教师资料为32主题、32异题示例、53处课程页关联、8项已核查网络资料。新增最小距离、平行管道、最大似然与辐射分辨率；已保存并核对ENVI官方分类说明。课件完整答案/定义命中仍先原文返回，不作改写。

24道宽领域开发题分别运行标准参考和资料要点，48份回答已做AI内容审阅，逐题记录见benchmarks/course-wide-stage9-review.json。它不是独立教师评分，也没有完成全部引用逐句审计，不报告考试准确率。标准生成出现16位写成256等级、未知DN首行直接填DN值、SAR散射混淆及案例参数泛化；资料要点常缺直接结论，且出现主题相近却不支持题设的原文。

本轮修复SAR与中文连写的主题识别/资料过滤，补充洪灾与未见日期泛化的主题匹配。真实重测两题分别{report['targeted_topic_recheck']['times']}秒，已改为相关教师资料，仍不能认定完整答题。加入有限量化编码算术更正提示：如16位写成256等级时，指出应为65536；另检查明确的Sentinel-2 B4误当近红外表述。只检查识别到的有限形式，提示出现在生成结束后，不能保证此前流式内容或其他数字正确。

8题仅教师上下文实验：4B中位{review['teacher_only_experiment']['4b']['median_seconds']}秒，9B中位{review['teacher_only_experiment']['9b']['median_seconds']}秒（含各次加载耗时）。两者都减少部分案例污染，但4B仍将B4写成近红外，9B仍混淆重采样温度的物理含义、强制重新推导跨湖物理模型；不启用该实验路线，9B默认恢复已确认。

三个无教师主题的新课程摘录检查（配准、有理函数优点、拼接几何/色彩）均选出可追溯原句，耗时{[c['seconds'] for c in api['cases']]}秒。原生界面单题/混合题为{[c['seconds'] for c in native['records']]}秒，原文显示、复制、导出、历史恢复通过。原页文字位置和校验值逐条核对；这些检查仍不代表全部材料可答。测试首次因要求“色调”而课程使用“色彩”失败，已保留冻结题目并接受课程两种同义措辞。

教师、来源、多问及已知错误反例回归通过；Python非本地连接受限下原文/计算/筛选/生成通过，仍非系统级断网测试。全部测试记录和应用都保存在E盘；没有强制关闭用户窗口。

尚待完成：普通生成的事实与引用可靠性、题意与全问覆盖、OCR公式表格、独立最终考试及系统断网验收。未达到“完全准确”交付，不保证考试通过。正常关闭旧窗口后再双击E盘EXE可载入最新代码。
'''
    (ROOT/'teacher/第九阶段使用与实测.md').write_text(note,encoding='utf-8')
    for filename in ['使用说明.md','桌面版使用说明.md']:
        path=ROOT/filename;text=path.read_text(encoding='utf-8')
        text=text.replace('28个主题、28道异题示例、48处课程页关联和5项已核查网络资料','32个主题、32道异题示例、53处课程页关联和8项已核查网络资料')
        text+='\n\n## 第九阶段更新\n\n当前教师3.10：32主题、32示例、53处课程页关联、8项网络资料。完成24题双模式开发检查和8题双模型对比，发现并保留明显错误，没有据此宣称考试准确率。修复SAR中文连写过滤与洪灾/泛化选题，加入有限量化数值更正提示，默认仍用4B。资料要点可能缺直接结论，标准参考仍需核对；详见 `teacher/第九阶段使用与实测.md`。最终交付验收未完成。\n'
        path.write_text(text,encoding='utf-8')
    plan=ROOT/'teacher/长期目标验收计划.md'
    with plan.open('a',encoding='utf-8') as f:f.write('\n\n## 第九阶段更新\n\n32教师主题，48份宽领域回答及16份实验回答完成AI内容审阅；默认4B不变，明确错误与验收缺口保留在第九阶段记录。长期目标active且无token预算。\n')
    backup=ROOT/'backups'/('stage9-'+time.strftime('%Y%m%d-%H%M%S'));backup.mkdir()
    files=list((ROOT/'app').glob('*.py'))+list((ROOT/'app').glob('*.cs'))+list((ROOT/'app').glob('*.md'))+list((ROOT/'teacher').rglob('*'))+list((ROOT/'benchmarks/suites').glob('*.json'))
    files +=[ROOT/name for name in ['使用说明.md','桌面版使用说明.md','城市遥感助手.exe']]
    files +=[ROOT/'benchmarks'/name for name in ['course-wide-stage9-review.json','course-suite-wide39-standard.json','course-suite-wide39-evidence.json','teacher-only-wide310-4b.json','teacher-only-wide310-9b.json','course-suite-stage9-topic-fix.json','source-evidence-api-v2-check.json','source-evidence-desktop-v2-check.json','local-only-check.json']]
    manifest=[]
    for path in files:
        if not path.is_file():continue
        relative=path.relative_to(ROOT);dest=backup/relative;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,dest)
        digest=hashlib.sha256(path.read_bytes()).hexdigest();assert hashlib.sha256(dest.read_bytes()).hexdigest()==digest
        manifest.append({'path':str(relative),'sha256':digest,'bytes':path.stat().st_size})
    (backup/'manifest.json').write_text(json.dumps({'created':now,'files':manifest,'scope':'Source/data/evaluations snapshot; runtime/models/index remain in installed E location.'},ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'report':'teacher/第九阶段验收记录.json','backup':str(backup),'verified_files':len(manifest),'goal':'active','token_budget':None},ensure_ascii=False))

if __name__=='__main__':main()
