"""Publish measured progress without turning successful API calls into accuracy scores."""
from pathlib import Path
import json,statistics,hashlib,time
from core import ROOT
from teaching import summary

def main():
    folder=ROOT/'benchmarks'
    initial=json.loads((folder/'course-suite-teacher2-initial.json').read_text(encoding='utf-8'))
    filtered=folder/'course-suite-teacher2-filtered.json'
    latest=json.loads(filtered.read_text(encoding='utf-8')) if filtered.exists() else initial
    candidate=json.loads((folder/'teacher-exam-candidate35.json').read_text(encoding='utf-8'))
    reasoning=json.loads((folder/'teacher-exam-reason35.json').read_text(encoding='utf-8'))
    findings={
      'equity-denominator':'把某地老年群体供给较高的案例当作一般关系；引用支撑不足。',
      'heat-residual':'用LST反演/对比作为独立热通量验证的表述不充分；建筑模拟“精度高”没有限定。',
      'cluster-labels':'对非监督分类的批评夹带训练样区概念，可能误导其与监督分类的区别。',
      'flood-baseline':'水面低后向散射与“无水”的表述方向混乱；实际执行流程仍不够完整。',
      'resolution-tradeoff':'将高空间分辨率影像普遍说成缺近红外或低频观测，过度概括传感器能力。',
      'terms-fill':'插值被笼统描述为外推，且加入与本题无关的过强物理关系判断。',
      'fusion-leakage':'把训练验证重用称为“自回归”，术语错误；应称验证泄漏/重代入评估，不能据此证明泛化。',
      'thermal-unit-ambiguity':'正确拒绝乱套公式，但把不明产品DN断定为原始数字数；应先区分缩放成品与原始观测。'
    }
    reviews=[]
    for row in initial['results']:
        reviews.append({'id':row['id'],'answer_sha256':hashlib.sha256(row['answer'].encode()).hexdigest(),'reviewer':'AI教师审查，非独立人工阅卷','finding':findings.get(row['id'],'主要结论基本切题；仍需逐条核对引用，未授予全面正确结论。'),'source_support_independently_verified':False})
    (folder/'course-suite-teacher2-initial-review.json').write_text(json.dumps({'run':'course-suite-teacher2-initial.json','reviews':reviews,'note':'After-review judgments do not replace or alter original model answers.'},ensure_ascii=False,indent=2),encoding='utf-8')
    s=summary();timings=[r['wall_seconds'] for r in latest['results']]
    dashboard={'goal_status':'active','token_budget':None,'updated':time.strftime('%Y-%m-%d %H:%M:%S'),'teacher':s,'latest_suite':latest['summary'],'all_accuracy_requirements_passed':False,'model_default_changed':False,'current_default':'urban-rs-fast:latest','candidate_35_median_seconds':round(statistics.median(r['wall_seconds'] for r in candidate),2),'reasoning_trial':{'wall_seconds':reasoning[0]['wall_seconds'],'answer_empty':not reasoning[0]['answer'],'result':'rejected: latency and no final answer'},'candidate_9b':'download/assessment pending; not default','known_open_findings':findings,'latest_suite_median_seconds':round(statistics.median(timings),2),'release_blockers':['专业事实与引用仍有未解决错误','扩大题目后的逐条复核尚未完成','9B候选尚未完成本机速度和质量比较'],'weight_finetuning':False}
    targeted=folder/'course-suite-teacher21-equity.json'
    if targeted.exists():
        post=json.loads(targeted.read_text(encoding='utf-8'))['results'][0]
        dashboard['targeted_recheck']={'id':post['id'],'wall_seconds':post['wall_seconds'],'answer_sha256':hashlib.sha256(post['answer'].encode()).hexdigest(),'observation':'补上隐式绿地服务选题后，不再出现老年群体必然获得较多绿地的案例泛化；这只覆盖该题，非全面正确结论。'}
    dashboard['initial_observed_findings']=dashboard.pop('known_open_findings')
    ninth=folder/'teacher-exam-candidate9b.json'
    if ninth.exists():
        nine=json.loads(ninth.read_text(encoding='utf-8'))
        dashboard['candidate_9b']={'selected':False,'cases':len(nine),'wall_seconds':[r['wall_seconds'] for r in nine],'decision':'not selected: partly CPU-loaded, 21.12–50.96 seconds, remaining conceptual errors','default_restored':True}
    (ROOT/'teacher/验收看板.json').write_text(json.dumps(dashboard,ensure_ascii=False,indent=2),encoding='utf-8')
    text=f'''# 课程强化第二阶段：实际状态与下一步

长期目标保持 active，不设置 token 预算。系统可运行，尚未通过最终准确性验收。

## 当前可用版本

双击 `E:\\城市遥感助手\\城市遥感助手.exe`。默认仍为 Qwen3-4B-Instruct-2507，未悄悄替换为尚有问题的候选。原生App负责自动准备环境和模型。课程库仍为16份、4804页。

教师库现有{s['cards']}个主题、{s['examples']}道异题示例、41处课程页面关联及5项已核查网络资料。新增绿地可达性、公平性、人为热、工业热、监督与非监督分类、洪涝和作物物候。课程页关联不表示整段教师讲解就是该页原文。教师资料使用[T编号]，课程摘录使用[S编号]。

没有进行模型权重微调。候选蒸馏文件属于需继续复核的数据，不是已完成训练的证明。

## 本轮修复

- 明确UA/PA与错分/漏分误差互为补数，避免教师提示自身含糊。
- InSAR问题筛除仅谈地震红外异常的页面，保留干涉与形变证据。
- 一般问题减少输入具体案例的研究结果；明确询问案例时仍保留原摘录。右侧原文与PDF保持不变。
- 增加部分已观察错误的提示，涵盖矩阵混淆、DEM与大气、多时相与独立方向、无依据配准阈值。提示不等于全面事实验证。
- 子集复测会保留同报告内未复测的题目，不再覆盖整份结果。新的章节评测记录题库哈希、代码哈希及教师库版本，评分要点不进入作答提示。

## 实测

新增14道章节检查，覆盖4类题型。当前记录已完成{len(latest['results'])}题，耗时中位数{dashboard['latest_suite_median_seconds']}秒。首轮14题中位数7.38秒，范围0.08—11.87秒；其中原文定义直出0.08秒。接口正常和速度达标不代表事实全部正确。

Qwen3.5-4B的12题测试中位数{dashboard['candidate_35_median_seconds']}秒，仍出现UA混淆、变化面积错误、无关参数和引用问题，未选为默认。其推理模式首题耗时{reasoning[0]['wall_seconds']}秒，用尽4096输出额度仍无最终答案，已停止该测试路线。Qwen2.5-7B此前也未通过比较。9B候选正在下载，尚无质量或速度结论。

## 未完成

首轮章节检查仍发现：{ '；'.join(findings.values()) }

这些是AI教师的开发审查，不能替代独立人工阅卷或考试分数。具体原始回答、来源和时间在 `benchmarks\\course-suite-*.json`；事后审查另存，不把修正内容冒充模型一次答对。修改后再次使用的题目属于回归集，不能再称盲测。

后续以实际错误修复、候选模型比较、完整课程覆盖和可复核的冻结题目验收继续推进。当前不应标记长期目标完成。
'''
    (ROOT/'teacher/课程强化第二阶段.md').write_text(text,encoding='utf-8')
    print(json.dumps({k:dashboard[k] for k in ['goal_status','teacher','latest_suite_median_seconds','all_accuracy_requirements_passed']},ensure_ascii=False))

if __name__=='__main__':main()
