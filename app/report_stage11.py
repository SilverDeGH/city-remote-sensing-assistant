"""Record physics evidence, coverage fixes and unsuccessful generation experiments."""
import json,hashlib,time,statistics,shutil
from core import ROOT
from teaching import summary

def read(name):return json.loads((ROOT/name).read_text(encoding='utf-8'))
def write(name,value):(ROOT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
def digest(name):return hashlib.sha256((ROOT/name).read_bytes()).hexdigest()

def main():
    now=time.strftime('%Y-%m-%d %H:%M:%S');teacher=summary()
    repair=read('benchmarks/repair-draft-stage11.json');candidate=read('benchmarks/teacher-only-stage11-qwen35-guidance.json')
    assert len(repair['results'])==len(candidate['results'])==8 and candidate['default_restored']
    native=read('benchmarks/comprehensive-native-stage11-check.json')
    review_repair={
      'sar-water-counterexample':'保留淹水建筑体散射误解，未纠正主要错误。',
      'urban-park-research':'仍保留至少5站/1分钟/1–2周/50米及尚未实验便显著降温的结论。',
      'green-network-equity':'仍套用特定分类标准与年龄/尺度数值，缺该题依据。',
      'industrial-thermal-controls':'阈值解释和指定传感器仍不足；无必要保留1.645与未限定置信水平的说明。',
      'flood-map-validation':'去掉95%必需门槛并改成水体集合有进步，城市植被散射解释及强制限制仍错误。',
      'earthquake-anomaly-design':'未预固定规则/窗口，仍把多个非震异常简单判为无关，加入不必要传感器/反射率处理。',
      'fusion-generalization-design':'删去扰动鲁棒性证明排除过拟合的说法，但仍套全色锐化指标与案例方法。',
      'multisensor-index-limits':'仍有未提供S引用、强制MODIS8天基准；新增只有Sentinel2才能算NDBI的错误限制。',
    }
    review_candidate={
      'radiometric-bit-depth':'主要定义合理，仍用LaTex且未标出处。',
      'gaussian-assumption':'主要否定结论正确；代表性满足多元正态假设措辞不严谨。',
      'sar-water-counterexample':'双次散射解释有改善；人口暴露数据不是水面判别真值，参照数据需区分用途。',
      'urban-park-research':'没有编固定站数，但ΔT解释为热释放减少缺依据，居民实际气温/湿度/风/辐射与暴露验证仍不足。',
      'green-network-equity':'供需路网尺度和独立路线较完整，没有给固定步速；仍需逐句来源与适用条件核对。',
      'fusion-generalization-design':'独立日期与真值较清楚，但输入模型预测结果措辞可能混淆验证/输入，分层方案尚不充分。',
      'water-transfer-design':'跨湖实测与回归误差较合理；唯一途径表述过强，仍不构成最终专家验收。',
      'multisensor-index-limits':'波段较准确，却用温度/无人机热数据分别验证NDBI分类与温度产品，验证物理量混淆。',
    }
    experiments=[]
    for name,run,notes in [('repair-draft-stage11.json',repair,review_repair),('teacher-only-stage11-qwen35-guidance.json',candidate,review_candidate)]:
        experiments.append({'run':'benchmarks/'+name,'sha256':digest('benchmarks/'+name),'selected_for_production':False,'median_seconds':round(statistics.median(r['seconds'] for r in run['results']),2),'items':[{'id':r['id'],'answer_sha256':hashlib.sha256(r['answer'].encode()).hexdigest(),'finding':notes[r['id']]} for r in run['results']]})
    review_physics={
      'sar-water-counterexample':'标准参考虽改对建筑双次散射，仍混入光学水体内部体散射的解释；资料要点包含已核对的机制与限制，但仍需看全题覆盖。',
      'multisensor-index-limits':'标准参考仍把B8/B11分辨率混写并声称Landsat/MODIS均无热红外；教师3.11十条要点上限仍遗漏RGB与时间验证。本轮3.12与综合题16条上限修正资料要点覆盖，未据此宣称普通生成已修复。',
    }
    assert all(r['id'] in review_physics for r in read('benchmarks/course-suite-stage11-physics-standard.json')['results'])
    blockers=[
      '标准参考仍可能出现错误物理解释、卫星能力混淆、引用不足；自我纠错未可靠修复，实验未采用。',
      '综合资料要点容量和关键条件有改善，但不保证直接回答所有题设或形成完整方案。',
      '当前开发题已暴露，不能将其回归当独立考试成绩；尚缺最终冻结试卷和全面引用蕴含审计。',
      '主要章节覆盖、OCR/表格/跨页公式及系统级断网验收仍待完成。',
    ]
    report={'updated':now,'goal_status':'active','token_budget':None,'desktop_version':'1.7','teacher':teacher,'course_page_links':53,'verified_web_references':9,'weight_finetuning':False,'default_model':'urban-rs-fast:latest','default_changed':False,'all_accuracy_requirements_passed':False,'exam_accuracy':None,'physics_evidence':'teacher/references/physics-passage-verification.json','physics_review':review_physics,'implemented':['补充NASA SAR不同散射机制与观测条件，保留教师补充和课程原文区别','核对Sentinel2波段和原生分辨率，补充时间匹配与分别验证目标物理量','综合题教师要点最多16条，其余单题10条，原课程摘录仍最多4条','独立参考优先恢复；已选洪水/变化主题才补回题目要求的灾前基线和地图面积条件'],'experimental_reviews':experiments,'source_and_rule_checks':['check_physics_sources.py','check_teacher.py','check_teacher2.py','check_evidence_modalities.py','check_condition_routes.py','check_source_evidence.py','check_composite.py','check_evidence_coverage.py'],'native':native,'regression_reports':['benchmarks/evidence-mode-check.json','benchmarks/composite-api-check.json','benchmarks/condition-routes-api-v1-check.json'],'release_blockers':blockers,'comparison_limits':'3.5候选采用教师3.11与无案例实验提示；不能把与旧版3.10的差异全归因于模型，未作正式默认替换。当前3.12教师增强仍未改模型权重。'}
    write('teacher/第十一阶段验收记录.json',report)
    board=read('teacher/验收看板.json');board.update({'updated':now,'goal_status':'active','token_budget':None,'teacher':teacher,'latest_stage':'第十一阶段验收记录.json','release_blockers':blockers,'all_accuracy_requirements_passed':False,'comprehensive_evidence':'benchmarks/comprehensive-native-stage11-check.json','latest_experimental_reviews':experiments})
    write('teacher/验收看板.json',board)
    matrix=read('teacher/交付验收矩阵.json')
    for item in matrix:
        if item['requirement']=='教师资料和必要时经验证有益的权重训练':
            item['limit']='教师3.12：32主题、32示例、53关联页、9项核查网络资料；新增官方SAR与MSI证据。没有权重微调，候选与修复实验未通过。'
        if '准确且完整' in item['requirement']:
            item['evidence']=list(dict.fromkeys(item['evidence']+['benchmarks/comprehensive-native-stage11-check.json','teacher/第十一阶段验收记录.json']))
            item['state']='incomplete';item['limit']='资料要点补上综合容量、基线和分别验证的缺项；普通生成仍有明确错误，自纠错与3.5候选未可靠解决。'
    write('teacher/交付验收矩阵.json',matrix)
    note=f'''# 第十一阶段：官方物理依据与综合要点覆盖

更新：{now}。桌面1.7、教师3.12，默认4B不变，长期目标继续进行且无token预算。本阶段没有权重训练。

教师仍为32主题、32示例、53处课程页关联，核查网络资料增至9项。保存NASA Earthdata SAR说明，并逐句记录5处官方依据的原文位置与校验值；同时核对Copernicus Sentinel-2 B4/B8/B8A/B11/B12与10/20米网格。讲解中的建筑-水面解释是教师整理，不伪装NASA逐字原文。资料位于teacher/references，原文答案优先规则不变。

补充雷达表面/冠层体/双次散射、阴影叠掩、波长极化几何条件；补充跨波段网格、时间匹配和分类/温度分别使用对应真值。原先综合题最多10条教师要点，会挤掉多传感器题中的RGB、时间和验证条件，现综合题上限16条，其余单题仍10条，纯课程摘录仍最多4条。对已经选中的洪水/变化主题，按题目恢复灾前基线和地图面积条件；优先补回明确独立参考语句，不自动把无关候选塞入答案。

原生多传感器题实测{native['records'][0]['seconds']}秒，保留{native['records'][0]['facts']}条，包含RGB、波段、日期和分别验证；洪水题{native['records'][1]['seconds']}秒、{native['records'][1]['facts']}条，补上原有水体基线与地图面积。显示、复制、导出、历史及语句校验值检查通过。它们仍是教师要点，不等于题设全部逻辑和完整方案已经被验证。当前完整冷启动/退出的最近证据仍为第十阶段1.7；本轮修改部分做针对性回归。

8份旧错误初稿的二次自纠错中位{experiments[0]['median_seconds']}秒，仍保留错误散射、随意参数和未经实验的显著结论。另8题Qwen3.5-4B实验中位{experiments[1]['median_seconds']}秒（含首次加载），虽减少部分数字编造，仍混淆分类与温度验证；已恢复默认模型。这些实验未接入正式路线，也不能作为模型准确率。普通生成的两道物理复测仍有错误，记录保留，不把教师资料更新称为生成已全部修复。

教师/来源/范围限制检查、原文优先、混合多问、三模式程序计算、未知产品条件路径与真实原生界面回归通过。主要课程覆盖、OCR公式表格、最终独立试卷、全面引用核查及系统级断网验收仍未完成，不保证零错误或考试通过。全部应用、资料、日志和本轮产物保存在E盘。
'''
    (ROOT/'teacher/第十一阶段使用与实测.md').write_text(note,encoding='utf-8')
    for filename in ['使用说明.md','桌面版使用说明.md']:
        path=ROOT/filename;text=path.read_text(encoding='utf-8').replace('32个主题、32道异题示例、53处课程页关联和8项已核查网络资料','32个主题、32道异题示例、53处课程页关联和9项已核查网络资料')
        text+='\n\n## 第十一阶段：综合资料要点覆盖\n\n当前教师3.12，补充NASA SAR机制、Copernicus波段与分别验证要求，9项核查网络资料，未修改权重。综合题可选最多16条教师要点，其余10条，纯课件摘录仍4条；根据已选主题恢复洪水基线/地图面积条件。原生两题约2.7/5.4秒，复制导出历史通过。普通生成仍有错误，自纠错和3.5候选未采用；详情见 `teacher/第十一阶段使用与实测.md`。全题准确性及最终离线验收仍未完成。\n'
        path.write_text(text,encoding='utf-8')
    plan=ROOT/'teacher/长期目标验收计划.md';text=plan.read_text(encoding='utf-8').replace('53处课程页面、8项已核查网络资料','53处课程页面、9项已核查网络资料')
    text+='\n\n## 第十一阶段更新\n\n教师3.12补充官方物理依据，综合资料要点容量和基线/验证条件已改进；普通生成和两种实验仍有错误。当前目标active，未完成最终准确性、全章节覆盖与系统断网验收。\n';plan.write_text(text,encoding='utf-8')
    backup=ROOT/'backups'/('stage11-'+time.strftime('%Y%m%d-%H%M%S'));backup.mkdir()
    files=list((ROOT/'app').glob('*.py'))+list((ROOT/'app').glob('*.md'))+list((ROOT/'app').glob('*.cs'))+list((ROOT/'teacher').rglob('*'))+list((ROOT/'benchmarks/suites').glob('*.json'))
    names=['repair-draft-stage11.json','teacher-only-stage11-qwen35-guidance.json','course-suite-stage11-physics-standard.json','course-suite-stage11-physics-evidence.json','course-suite-stage11-support-evidence.json','comprehensive-native-stage11-check.json','evidence-mode-check.json','composite-api-check.json','condition-routes-api-v1-check.json','desktop-comprehensive-stage11.png']
    files +=[ROOT/'benchmarks'/name for name in names]+[ROOT/name for name in ['使用说明.md','桌面版使用说明.md','城市遥感助手.exe']]
    manifest=[]
    for path in files:
        if not path.is_file():continue
        rel=path.relative_to(ROOT);dest=backup/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,dest)
        sha=hashlib.sha256(path.read_bytes()).hexdigest();assert hashlib.sha256(dest.read_bytes()).hexdigest()==sha
        manifest.append({'path':str(rel),'bytes':path.stat().st_size,'sha256':sha})
    (backup/'manifest.json').write_text(json.dumps({'created':now,'files':manifest,'scope':'Source, teacher and selected evidence snapshot; installed runtime/models/index not duplicated.'},ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'report':'teacher/第十一阶段验收记录.json','backup':str(backup),'verified_files':len(manifest),'goal':'active','token_budget':None},ensure_ascii=False))

if __name__=='__main__':main()
