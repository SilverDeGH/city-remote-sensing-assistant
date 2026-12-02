"""Publish bounded-rule and lifecycle evidence without claiming full accuracy."""
import json,hashlib,statistics,time,shutil
from core import ROOT
from teaching import summary

def read(name):return json.loads((ROOT/name).read_text(encoding='utf-8'))
def write(name,data):(ROOT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')

def main():
    now=time.strftime('%Y-%m-%d %H:%M:%S')
    api=read('benchmarks/condition-routes-api-v1-check.json')
    ui=read('benchmarks/condition-routes-desktop-v1-check.json')
    lifecycle=read('benchmarks/desktop-check-stage10.json')
    recheck=read('benchmarks/course-suite-stage10-numeric-fix.json')
    candidate=read('benchmarks/teacher-only-guidance-stage10-4b.json')
    findings={
      'radiometric-bit-depth':'量化与有效精度区分正确，未生成错误等级数。',
      'gaussian-assumption':'正确否定边缘推联合；仍可能使读者误以为协方差和代表性足以支持联合正态。',
      'sar-water-counterexample':'建筑结构在水下或水体扰动的解释不充分，不能准确替代墙面-水面双次反射机制。',
      'urban-park-research':'温差符号反向但定义自洽；插入题设未给的3℃，前后设计及独立暴露验证不充分。',
      'green-network-equity':'仍编出1.2m/s和50m/100m；将老年密集区当可达性真值，复制检查清单。',
      'fusion-generalization-design':'仍编造训练日期前后各1个月；把题设融合强行当温度预测。',
      'water-transfer-design':'仍强加6S/FLAASH并把独立样本与不同水体类型/季节/光照混淆；未澄清训练和固定模型验证。',
      'multisensor-index-limits':'把S2 SWIR1写成B12（应为B11），强制温度来源为Landsat；不采纳实验路线。',
    }
    experiment={'run':'benchmarks/teacher-only-guidance-stage10-4b.json','run_sha256':hashlib.sha256((ROOT/'benchmarks/teacher-only-guidance-stage10-4b.json').read_bytes()).hexdigest(),'selected_for_production':False,'median_seconds':round(statistics.median(r['seconds'] for r in candidate['results']),2),'reviewer':'AI content review, not expert exam marking','items':[{'id':r['id'],'answer_sha256':hashlib.sha256(r['answer'].encode()).hexdigest(),'finding':findings[r['id']]} for r in candidate['results']]}
    blockers=[
      '普通生成仍有数值、专业细节、案例泛化与引用问题；仅有限量化/未知产品题已改成完整匹配时的确定路径。',
      '资料要点仍可能缺直接结论或全部小问；主题匹配、原文保留不证明整题正确。',
      '综合方案和多传感器问题的实验改写仍出错，未采用；需继续改进有证据的完整答题。',
      'OCR、公式、表格、跨页资料及主要课程章节覆盖仍待扩大验证。',
      '最终独立试卷、全部引用逐句核查和Windows系统级断网验收未完成。',
    ]
    report={'updated':now,'goal_status':'active','token_budget':None,'desktop_version':'1.7','teacher':summary(),'weight_finetuning':False,'default_model':'urban-rs-fast:latest','all_accuracy_requirements_passed':False,'factual_accuracy':None,'implemented':['完整匹配的1至32位理想整数编码等级计算与存储/有效精度区别','严格识别产品级别/单位/缩放信息缺失时先答无法确定','原文优先，三模式共用，模型未就绪可用，多问保留单独条件检查类别','原生条件检查标题及复制导出历史恢复'],'scope_limit':'只接受一个明确位数且所有文字在支持范围内，额外量化间隔/信息熵/其他子问回退。未知热红外检查要求明确的缺失信息、一个整数DN和受支持的整题措辞；不擅自推广至其他未知产品。','live_api_cases':len(api['records']),'live_api_seconds':[r['seconds'] for r in api['records']],'live_api_zero_model_tokens':all(r['done']['tokens']==0 for r in api['records']),'model_unavailable_test':api['model_unavailable_no_generation'],'native':ui,'lifecycle':lifecycle,'original_error_recheck':[{'id':r['id'],'seconds':r['wall_seconds'],'answer':r['answer'],'done':r['done']} for r in recheck['results']],'rejected_prompt_experiment':experiment,'release_blockers':blockers}
    write('teacher/第十阶段验收记录.json',report)
    board=read('teacher/验收看板.json');board.update({'updated':now,'goal_status':'active','token_budget':None,'desktop_version':'1.7','latest_stage':'第十阶段验收记录.json','all_accuracy_requirements_passed':False,'release_blockers':blockers,'latest_lifecycle':'benchmarks/desktop-check-stage10.json','condition_routes':'benchmarks/condition-routes-api-v1-check.json','stage10_rejected_experiment':experiment})
    write('teacher/验收看板.json',board)
    matrix=read('teacher/交付验收矩阵.json')
    for item in matrix:
        if item['requirement'].startswith('原生桌面'):
            item.update({'state':'full_lifecycle_1_7_and_new_routes_verified','limit':'1.7冷启动、预热、原文、普通生成、停止推理、PDF、历史收藏及退出停止本项目服务通过；深推停止仍需约14秒。'})
            item['evidence']=list(dict.fromkeys(item['evidence']+['benchmarks/desktop-check-stage10.json','benchmarks/condition-routes-desktop-v1-check.json']))
        if '准确且完整' in item['requirement']:
            item['state']='incomplete';item['evidence']=list(dict.fromkeys(item['evidence']+['benchmarks/course-suite-stage10-numeric-fix.json','benchmarks/condition-routes-api-v1-check.json']))
            item['limit']='两类严重错误有受限的确定性处理，额外条件回退；综合生成和资料完整性仍未通过。'
        if item['requirement'].startswith('与教师示例分离'):
            item['state']='incomplete';item['limit']='开发集已有AI审阅和已暴露题重测，仍缺独立最终冻结试卷与全引用逐句验收；不得把开发回归当盲测准确率。'
    write('teacher/交付验收矩阵.json',matrix)
    note=f'''# 第十阶段：完整题意范围内的确定性回答（桌面版1.7）

更新：{now}。目标继续进行，不设token预算。默认仍为4B，教师3.10资料不变，未修改模型权重。

## 改进

针对位数/等级题增加受限计算。仅一个明确1至32位数字、题目所有文字均属于支持范围时，直接给2^b的程序计算和存储位数/有效测量精度区别。未说明传感器原始位数时，不能把文件编码容量当测量精度。量化间隔、信息熵、不同位数比较或额外研究问题不在该路径范围，回到完整作答。

对明确缺失产品级别、单位、缩放参数的热红外DN题，在支持的完整题意范围内直接回答“无法确定；不能套其他产品公式”，说明所需元数据及成品/原始观测的不同处理。它是产品条件检查，不是数值反演，也不是课件原文。已知产品、额外小问、多个/小数DN等不强行套用此路径。

完整课件答案和定义仍先原文返回。三模式和多问共用新规则；模型未就绪时也可处理。原生窗口显示“产品条件检查”或“程序核算结果”，历史、复制及导出保留结果和标识。

## 验证

- 8组位数/等级数数值、额外条件、已知产品与否定范围反例通过。
- 真实API单题及原文/条件/计算混合题，三模式共9次零模型token，耗时{report['live_api_seconds']}秒。
- 已暴露的原始16位/未知DN错误题重测分别{[r['wall_seconds'] for r in recheck['results']]}秒，先前错误首行不再出现。这是开发回归，不是独立准确率。
- 原生条件题、13位计算与混合题的标题、复制、导出、历史恢复通过；没有关闭用户窗口。
- 1.7从服务全停状态冷启动、预热、原文不改写、PDF第345页、历史收藏、16份资料、普通生成和退出停止服务通过。一次普通生成{lifecycle['generation_seconds']}秒，停止深入推理{lifecycle['cancellation_seconds']}秒。属于有限本机实测，不保证全部题同速。
- 32主题的教师、现有计算器和多问路由回归通过。

## 未采用的实验

使用完整教师讲解/易错点但不提供异题案例的8题生成实验，中位{experiment['median_seconds']}秒。仍编造固定时间窗口/步行速度、把S2 SWIR1写成B12、强制温度来源为Landsat等，未接入正式作答。原始输出和逐题发现保存在第十阶段验收记录，不将更换提示称为训练完成。

综合题事实、引用、题意完整性仍未通过最终验收；课程公式表格、主要章节覆盖、独立最终试卷和系统级断网验收仍待完成。没有保证零错误或考试通过。系统运行文件与本阶段全部产物均在E盘。
'''
    (ROOT/'teacher/第十阶段使用与实测.md').write_text(note,encoding='utf-8')
    for name in ['使用说明.md','桌面版使用说明.md']:
        path=ROOT/name;text=path.read_text(encoding='utf-8')
        text+='\n\n## 桌面版1.7：量化等级与缺失产品条件\n\n支持范围完整匹配时，理想量化等级数用程序计算，明确未知产品的热红外DN先答“无法确定”。额外条件或未识别题意仍走完整作答，不能视为所有未知题/计算均已解决。原文优先规则不变，多问分别显示条件检查与计算；复制导出和历史保留标识。1.7完整冷启动/预热/普通生成/退出检查通过，详见 `teacher/第十阶段使用与实测.md`。正常关闭旧窗口后再双击EXE载入新版。最终准确性验收仍未完成。\n'
        path.write_text(text,encoding='utf-8')
    path=ROOT/'teacher/长期目标验收计划.md';text=path.read_text(encoding='utf-8')
    text=text.replace('教师强化：28个知识主题、28道异题示例、48处课程页面、5项已核查网络资料','教师强化：32个知识主题、32道异题示例、53处课程页面、8项已核查网络资料')
    text+='\n\n## 第十阶段更新\n\n1.7完整生命周期通过，增加受限量化数值与缺失产品条件的确定性回答。8题新提示实验仍有明确错误，未采用。最终准确性、章节覆盖、独立试卷与系统断网仍待验收；目标active，无token预算。\n'
    path.write_text(text,encoding='utf-8')
    backup=ROOT/'backups'/('stage10-'+time.strftime('%Y%m%d-%H%M%S'));backup.mkdir()
    files=list((ROOT/'app').glob('*.py'))+list((ROOT/'app').glob('*.md'))+list((ROOT/'app').glob('*.cs'))+list((ROOT/'teacher').rglob('*'))+list((ROOT/'benchmarks/suites').glob('*.json'))
    files +=[ROOT/name for name in ['使用说明.md','桌面版使用说明.md','城市遥感助手.exe']]
    names=['condition-routes-api-v1-check.json','condition-routes-desktop-v1-check.json','desktop-check-stage10.json','course-suite-stage10-numeric-fix.json','teacher-only-guidance-stage10-4b.json','course-wide-stage9-review.json']
    files +=[ROOT/'benchmarks'/name for name in names]+list((ROOT/'benchmarks').glob('desktop-*-stage10.png'))
    manifest=[]
    for path in files:
        if not path.is_file():continue
        rel=path.relative_to(ROOT);dest=backup/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,dest)
        digest=hashlib.sha256(path.read_bytes()).hexdigest();assert hashlib.sha256(dest.read_bytes()).hexdigest()==digest
        manifest.append({'path':str(rel),'bytes':path.stat().st_size,'sha256':digest})
    (backup/'manifest.json').write_text(json.dumps({'created':now,'files':manifest,'note':'Verified sources, teacher data, reports and selected tests; installed models/runtime/index remain at E root.'},ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'report':'teacher/第十阶段验收记录.json','backup':str(backup),'verified_files':len(manifest),'goal':'active'},ensure_ascii=False))

if __name__=='__main__':main()
