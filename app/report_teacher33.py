"""Release evidence for scoped calculations; retain unresolved examination requirements."""
import json,time,hashlib,statistics
from core import ROOT
from teaching import summary

def read(name):return json.loads((ROOT/'benchmarks'/name).read_text(encoding='utf-8'))

def main():
    ev=read('course-suite-transfer33-evidence.json');std=read('course-suite-transfer33-standard.json')
    api=read('calibrated-api-check.json');ui=read('calibrated-desktop-check.json');cold=read('desktop-check.json')
    med=lambda run:round(statistics.median(r['wall_seconds'] for r in run['results']),2)
    ids=['net-change-not-new','ndvi-offset-values','thermal-finish-vs-raw']
    for run in [ev,std]:
        for case_id,prefix in zip(ids,['5；8','NDVI = 0.2。','300 K = 26.85℃。']):
            row=next(r for r in run['results'] if r['id']==case_id)
            assert row['done']['calculation_checked'] and row['answer'].startswith(prefix)
            assert row['done']['tokens']==0
    audited=0
    for row in ev['results']:
        done=row['done']
        if not done.get('evidence_selection'):continue
        raw=(ROOT/'teacher/versions'/(done['teacher_bank_sha256']+'.json')).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==done['teacher_bank_sha256']
        cards={c['id']:c for c in json.loads(raw)['cards']}
        for f in done['selected_facts']:
            assert f['text'] in cards[f['card_id']]['lesson'] and f['text'] in row['answer']
            assert hashlib.sha256(f['text'].encode()).hexdigest()==f['sha256']
            assert done['teacher_cards'][int(f['label'][1:])-1]['id']==f['card_id']
            audited+=1
    night=next(r for r in ev['results'] if r['id']=='nightlight-without-overlap')
    assert any(f['card_id']=='night-economic' for f in night['done']['selected_facts'])
    assert '不等于GDP' in night['answer']
    requirements=[
      {'requirement':'原生桌面、双击启动环境及模型、退出释放资源','state':'verified_by_current_integration','evidence':['desktop-check.json','app/desktop_bootstrap.py','app/desktop_services.py'],'limit':'离屏原生窗口及真实服务；用户旧窗口仍需正常重开显示1.3。'},
      {'requirement':'16份4804页课程资料及原文答案优先保留','state':'verified_for_index_and_regressions','evidence':['index/documents.json','verbatim-check.json','desktop-check.json','calibrated-api-check.json'],'limit':'未逐页人工核对4804页的文字抽取、图表和公式；命中测试不能证明全部答案均能被检出。'},
      {'requirement':'程序、模型、缓存、日志和新增数据放E盘','state':'configured_and_observed','evidence':['app/desktop_services.py:environment','app/launcher.py','calibrated-desktop-check.json'],'limit':'应用路径与测试产物已核对，尚无独立文件系统写入追踪审计。'},
      {'requirement':'离线完整可用','state':'local_runtime_observed','evidence':['app/core.py','app/reranker.py','app/launcher.py','desktop-check.json'],'limit':'运行链路使用本地模型、索引及回环接口；尚未进行系统级断网下的完整验收。'},
      {'requirement':'填空、名词解释、简答和综合题准确且完整','state':'incomplete','evidence':['course-suite-transfer33-evidence.json','course-suite-transfer33-standard.json'],'limit':'三类明确输入计算已修复；标准生成仍有机理、因果、引用和条件错误，资料要点可能缺少题设结论。'},
      {'requirement':'本机输出速度足够使用','state':'measured_not_exam_certified','evidence':['course-suite-transfer33-evidence.json','course-suite-transfer33-standard.json','calibrated-api-check.json'],'limit':'小规模开发题实测，不能覆盖所有题长、输入写法和首次加载。'},
      {'requirement':'教师资料和必要时经验证有益的权重训练','state':'partial','evidence':['teacher/cards.json','teacher/sft-candidates.jsonl'],'limit':'28主题有来源教辅；没有权重微调，未把数据或提示强化宣称为训练完成。'},
      {'requirement':'与教师示例分离的最终冻结题、引用及准确性独立验收','state':'incomplete','evidence':['benchmarks/suites/course-v1.json','benchmarks/suites/course-transfer-v1.json'],'limit':'题目与示例不同、评分项未送模型，但已用于开发，不能充当最终独立验收。'}
    ]
    blockers=['标准生成仍有NDBI机理、经验模型物理依据及其他过强断言，引用语义支持仍需核查',
      '资料要点仍可能缺少针对题设的明确判断；未识别写法和额外小问会回退生成或只列依据',
      '4804页抽取与图表覆盖、系统断网验收、最终冻结题和独立准确性验收仍未完成']
    result={'updated':time.strftime('%Y-%m-%d %H:%M:%S'),'goal_status':'active','token_budget':None,
      'desktop_version':'1.3','teacher':summary(),'weight_finetuning':False,'all_accuracy_requirements_passed':False,
      'calculation_scope':['两波段明确共用仿射反射率标定的NDVI','已反演且质量合格、明确K单位及scale/offset的温度成品','同单位新增及损失面积、两空顺序明确的净变化题'],
      'three_calculations_same_across_modes':api,'native_calculation_ui':ui,'latest_cold_start_shutdown':cold,
      'transfer_development':{'evidence_median_seconds':med(ev),'standard_median_seconds':med(std),'evidence_max_seconds':max(r['wall_seconds'] for r in ev['results']),'standard_max_seconds':max(r['wall_seconds'] for r in std['results']),'run_ids':['transfer33-evidence','transfer33-standard'],'accuracy_score':None,'independent_exam':False},
      'fact_occurrences_audited':audited,'source_sentence_integrity_does_not_prove_correct_or_complete_answers':True,
      'arithmetic_checks':read('calibrated-math-check.json'),'requirements_audit':requirements,'release_blockers':blockers}
    (ROOT/'teacher/第五阶段验收记录.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT/'teacher/交付验收矩阵.json').write_text(json.dumps(requirements,ensure_ascii=False,indent=2),encoding='utf-8')
    path=ROOT/'teacher/验收看板.json';dashboard=json.loads(path.read_text(encoding='utf-8'))
    dashboard.update({'updated':result['updated'],'teacher':result['teacher'],'desktop_version':'1.3','stage5':'第五阶段验收记录.json','all_accuracy_requirements_passed':False,'release_blockers':blockers,'latest_transfer_development':result['transfer_development'],'requirements_audit':'交付验收矩阵.json'})
    path.write_text(json.dumps(dashboard,ensure_ascii=False,indent=2),encoding='utf-8')
    notes=f'''# 桌面版1.3：明确参数的计算题核算

长期目标保持执行中，不设token上限，尚未达到最终交付验收。默认模型不变，未进行权重微调。

## 本轮交付

新增三类程序核算：两波段明确共用缩放与偏移的NDVI、明确K单位及scale/offset的温度成品、同单位新增/损失/净变化面积。程序从题设读取参数并计算，不执行题目中的代码，不猜产品系数。输出填空顺序与正文一致，并保留标定条件、成品不重复反演及分类面积误差解释。

未识别的单位、重复或歧义参数、不同波段标定、额外小问会拒绝走这个快捷计算路径，回到完整作答；不是通用计算器，也不能保证所有自然语言写法都可识别。对反射率范围、零分母和负开尔文结果给出核对说明。

原生桌面显示“程序核算结果”，复制、导出、历史恢复保持同一正文。原课件完整答案仍优先原文直出，不被计算模块改写。

教师库新增夜光与GDP主题，关联课程PDF物理页47与95，并保留已有EOG资料来源；说明相关估算不等于经济量恒等式、回归形式和参数须校准、缺少数据不能编造产品断档。当前28主题、28道异题示例、45处课程页关联。

## 实测

- 三种作答模式共9次真实接口调用，三类数值一致且不消耗模型输出token；首次接口测试最慢{max(r['seconds'] for r in api['records'])}秒。三道原生桌面核算、复制、导出与历史恢复均通过，复测约0.02秒。
- 新8道迁移开发题：资料要点中位{med(ev)}秒，普通作答中位{med(std)}秒；这是开发题完成时间，不是正确率。所有评分要点未送入提示，但题目已用于修复，不能当独立盲测。
- 重新完成桌面版1.3的冷启动、预热、原文保留、PDF原页、历史收藏、停止生成及退出释放服务检查；普通生成{cold['generation_seconds']}秒，取消等待{cold['cancellation_seconds']}秒。测试后恢复本地后台。
- 本轮资料要点{audited}个事实出现位置的文字、哈希和教师卡标签一致；这不证明内容经过独立专家确认，也不证明全部小问覆盖。

## 仍未通过

普通生成的夜光题较前轮改善，但仍倾向把线性回归写成必要选择；水质题仍过强断言经验模型缺乏物理机制，NDBI题仍误讲成可见光或一般高反照率判据。资料要点的解混题给出非负约束，却没有直接代入负值下判断。三类计算的修复不解决所有数值题和综合推理。

完整要求逐项列在teacher/交付验收矩阵.json。4804页图表/公式覆盖、真正断网下的完整验收、最终冻结题和独立准确性验收仍需完成。

App入口：`E:\\城市遥感助手\\城市遥感助手.exe`。旧窗口正常关闭并重开可看到1.3及新的结果标题。不要把任何无出处、条件不全或与正文冲突的回答直接当成已核准答案。
'''
    (ROOT/'teacher/第五阶段使用与实测.md').write_text(notes,encoding='utf-8')
    print(json.dumps({'goal_status':'active','desktop':'1.3','teacher':summary()['version'],'transfer':result['transfer_development'],'accuracy_accepted':False},ensure_ascii=False))

if __name__=='__main__':main()
