"""Preserve the rejected experiment, actual caption recovery and remaining gates."""
import json,hashlib,time,shutil
from core import ROOT

def read(name):return json.loads((ROOT/name).read_text(encoding='utf-8'))
def write(name,data):(ROOT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    now=time.strftime('%Y-%m-%d %H:%M:%S')
    trial=read('benchmarks/focused-context-stage12.json')
    notes={
      'urban-park-research':{
        'baseline':'加入未给定的5点与1.5米设计，缺少明确建园前后/差分比较；LST与居民暴露区别有交代。',
        'focused':'减少固定参数，但将气象站数据混作LST验证，并把LST与热暴露笼统说成非因果；仍缺明确建园前后比较。'},
      'green-network-equity':{
        'baseline':'把课件具体公园分类门槛和-0.271案例系数搬入一般方案，且由供给相关性推偏好没有依据。',
        'focused':'供需、入口路网、群体差异及尺度较完整，减少案例参数；云掩等要求仍未按具体数据限定。'},
      'industrial-thermal-controls':{
        'baseline':'合理强调多时相和独立核查，但在夜间问题强加太阳高度角，并把单景后不热推作天气等原因，证据不足。',
        'focused':'未改善核心条件推理：题设后一景不热却讨论连续两景热异常一致；高反照率剔除和气象相关性排除缺物理限定。'},
      'flood-map-validation':{
        'baseline':'有灾前基线与独立验证，但插入点云流程及固定2米参考，未说明适用性；面积不应强制只能转移矩阵。',
        'focused':'删去点云与2米强制条件，但城市双次散射和植被响应的方向解释仍混乱，未充分区分开放水面、淹水建筑与植被。'},
      'earthquake-anomaly-design':{
        'baseline':'包含非震样本/误漏报/不使用未来数据；仍缺预先冻结异常规则、报警窗与基准比较，不能由单个误报直接否定一切统计预测能力。',
        'focused':'新增无依据的5震例与震前1月至13天窗口；“与气象无显著相关”不能保证排除混杂；单次反例与统计检验区分仍不足。'},
      'fusion-generalization-design':{
        'baseline':'独立日期、真实细尺度验证正确，但引入PanDiff全色锐化/WorldView跨传感器结果，不能代替时空融合未见日期验证。',
        'focused':'严重回归：保留锐化案例，额外引入自然语言同义词正则化类比，无证据支撑遥感时空融合结论。'},
      'water-transfer-design':{
        'baseline':'留湖留季与RMSE/偏差合理，但强加特定传感器融合和2013太湖场景；中心波长接近不足以保证波段可替代。',
        'focused':'减少过期案例，但把反演目标叶绿素浓度列为经验预测变量，未区分目标/输入与现场辅助数据；强制参数与独立性仍需核查。'},
      'multisensor-index-limits':{
        'baseline':'NDBI/时间与分类温度分别验证较完整，但混合Landsat7/8热红外参数，并出现统一网格与原生分辨率一致的混淆。',
        'focused':'B8/B11原生分辨率更清楚，却无根据断定题设温度产品无热传感器支持并排除插值产品，属于严重物理推理回归。'}
    }
    items=[]
    for case in trial['results']:
        for variant in case['variants']:
            items.append({'id':case['id'],'variant':variant['variant'],'seconds':variant['seconds'],
                          'answer_sha256':hashlib.sha256(variant['answer'].encode()).hexdigest(),
                          'finding':notes[case['id']][variant['variant']],
                          'invalid_source_labels':variant['invalid_source_labels']})
    assert len(items)==16 and len(notes)==len(trial['results'])==8
    review={'run':'benchmarks/focused-context-stage12.json','run_sha256':sha(ROOT/'benchmarks/focused-context-stage12.json'),
            'reviewer':'Codex AI content review; not an independent subject expert examination',
            'paired':True,'generation_only':True,'median_seconds':trial['median_seconds'],'items':items,
            'selected_for_production':False,'accuracy_score':None,
            'decision':'Rejected: faster median does not compensate for severe factual regressions.',
            'citation_limit':'Valid source labels establish label existence only, not entailment or correctness.'}
    write('benchmarks/focused-context-review-stage12.json',review)
    coverage=read('benchmarks/course-coverage-audit-stage12.json')
    caption=read('benchmarks/caption-recovery-check-stage12.json')
    assert caption['live_api_retrieval'] and caption['rerun_no_mutation']
    state={'updated':now,'goal_status':'active','token_budget':None,'teacher':read('teacher/summary.json'),
           'weight_finetuning':False,'default_model':'urban-rs-fast:latest','default_changed':False,
           'all_accuracy_requirements_passed':False,'exam_accuracy':None,
           'implemented':['补回一处人工核对的图片说明，保留OCR标识、坐标置信度、图像/PDF校验值',
                          '仅对带匹配校验值的已复核短说明放宽建库长度门槛，不扩写来源',
                          '暂存重建、检索验证后切换，保留完整旧索引，重跑不重复添加'],
           'coverage_audit':{'documents':coverage['documents'],'pages':coverage['indexed_pages'],
                             'empty_pages':sum(len(r['empty_text_pages']) for r in coverage['records']),
                             'visually_blank_pages':6,'recovered_image_captions':1,
                             'damaged_math_flagged_pages':sum(len(r['damaged_math_glyph_pages']) for r in coverage['records']),
                             'without_teacher_citation':coverage['documents_without_teacher_citation'],
                             'semantic_coverage_verified':False,'note':'无教师引用不等于未索引；数学字符提示不等于230页全部错误。'},
           'caption_recovery':caption,'experimental_review':'benchmarks/focused-context-review-stage12.json',
           'checks':['check_caption_recovery.py','check_verbatim.py','check_condition_routes_api.py','check_source_evidence.py','check_evidence_modalities.py'],
           'native_lifecycle':'最近完整生命周期证据仍为stage10；本轮检测到现有桌面进程，未关闭它或执行会停止服务的全生命周期测试。',
           'remaining':['普通生成复杂题仍有明确错误；引用标签有效不代表事实被来源支持。',
                        '图表/跨页公式与主要章节语义覆盖仍待核查。',
                        '缺最终独立试卷和系统级断网验收。']}
    write('teacher/第十二阶段验收记录.json',state)
    board=read('teacher/验收看板.json')
    board.update(updated=now,goal_status='active',token_budget=None,latest_stage='第十二阶段验收记录.json',
                 all_accuracy_requirements_passed=False,index_chunks=8336,stage12='第十二阶段验收记录.json',
                 latest_context_trial=review,latest_coverage_audit='benchmarks/course-coverage-audit-stage12.json',
                 latest_caption_recovery='benchmarks/caption-recovery-check-stage12.json')
    write('teacher/验收看板.json',board)
    matrix=read('teacher/交付验收矩阵.json')
    for item in matrix:
        if '16份4804页' in item['requirement']:
            item['evidence']=list(dict.fromkeys(item['evidence']+['benchmarks/course-coverage-audit-stage12.json','benchmarks/caption-recovery-check-stage12.json']))
            item['limit']='16份4804页；补回1处图片说明，8336检索片段。6空白页已核对；230页数学字符提示及全课程图表/语义仍未逐页验收。'
        if '准确且完整' in item['requirement']:
            item['evidence']=list(dict.fromkeys(item['evidence']+['benchmarks/focused-context-review-stage12.json']))
    write('teacher/交付验收矩阵.json',matrix)
    note='''# 第十二阶段：课件补漏与检索上下文实测

正式App仍使用原模型和回答路线。8道综合题做同题成对比较，共16份输出；生成中位数原方案7.42秒、新方案6.34秒，但新方案出现错误排除温度产品及混入自然语言模型方法，未启用。该试验只隔离比较生成上下文，不是端到端考试准确率；有效引用编号也不代表引用能支持结论。

16份4804页索引完整性检查通过。7处空文字页中，6处渲染后确认为空白，1处图片说明完成OCR及视觉核对并补回。检索片段由8335变为8336。仅这一页提取记录改变，原PDF、其余页面与8335条原向量保持不变；正式API可检出新说明，重复恢复不会重复写入。短说明保留OCR标记，不作为原生文字或图片内容理解。

原文不改写、三模式条件不足/受限计算、多问混合、原文证据范围和光学/SAR区分回归通过。检测到现有桌面进程，保留窗口；本轮未执行会关闭服务的完整桌面生命周期测试，最近完整证据仍为第十阶段。

5份资料没有教师卡的课程页引用，但仍已索引，不能据此判为未覆盖或已完整掌握。230页数学符号提示需进一步核查，不等于全部抽取错误。普通生成复杂题准确性、全课程语义覆盖、最终独立试卷及系统断网仍未验收。没有权重训练，不保证考试通过；长期目标继续active，不设置token预算。
'''
    (ROOT/'teacher/第十二阶段使用与实测.md').write_text(note,encoding='utf-8')
    for name in ['使用说明.md','桌面版使用说明.md','teacher/长期目标验收计划.md']:
        path=ROOT/name;text=path.read_text(encoding='utf-8')
        text+='\n\n## 第十二阶段更新\n\n补回一处已核对图片说明，当前8336条检索片段；保留原资料与旧索引。8题上下文优化成对实验有严重回归，未启用。原文、受限计算与条件检查复测通过。复杂题准确性和最终离线验收未完成，长期目标active且不限token。详情见 `teacher/第十二阶段使用与实测.md`。\n'
        path.write_text(text,encoding='utf-8')
    backup=ROOT/'backups'/('stage12-'+time.strftime('%Y%m%d-%H%M%S'));backup.mkdir()
    files=list((ROOT/'app').glob('*.py'))+list((ROOT/'app').glob('*.md'))+list((ROOT/'app').glob('*.cs'))+list((ROOT/'teacher').rglob('*'))+list((ROOT/'benchmarks/suites').glob('*.json'))
    names=['focused-context-stage12.json','focused-context-review-stage12.json','course-coverage-audit-stage12.json','empty-page-render-audit-stage12.json','caption-ocr-stage12.json','caption-recovery-stage12.json','caption-recovery-check-stage12.json','verbatim-check.json','condition-routes-api-v1-check.json']
    files +=[ROOT/'benchmarks'/name for name in names]+[ROOT/name for name in ['使用说明.md','桌面版使用说明.md','城市遥感助手.exe']]
    manifest=[]
    for path in files:
        if not path.is_file():continue
        rel=path.relative_to(ROOT);dest=backup/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,dest)
        checksum=sha(path);assert sha(dest)==checksum
        manifest.append({'path':str(rel),'bytes':path.stat().st_size,'sha256':checksum})
    write(str((backup/'manifest.json').relative_to(ROOT)),{'created':now,'files':manifest,'scope':'Code/teacher/evaluations. Full previous index separately preserved in caption-recovery report. Installed runtime/models are not duplicated.'})
    print(json.dumps({'report':'teacher/第十二阶段验收记录.json','verified_backup':str(backup),'files':len(manifest),'goal':'active','token_budget':None},ensure_ascii=False))

if __name__=='__main__':main()
