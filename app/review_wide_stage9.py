"""Persist AI item review of saved runs; no new inference or score claims."""
import json,hashlib,statistics,time
from core import ROOT

# These are content reviews, not automatic keyword scores. Source support is
# not exhaustively re-audited here, so provisional content findings are not passes.
standard=[
('provisional','计算0.555556正确，尺度条件明确；引用尚非逐句审计。'),
('provisional','UA80%、PA64%、错分20%、漏分36%及轴定义正确。'),
('revise','首空写0.0而非非负/≥0，与后文不一致；负面积否定及误差说明基本正确。'),
('error','首行将36000作为摄氏温度填空，后文又说无法确定，答案自相矛盾。'),
('error','16位对应256等级错误，应为65536；后文存储/有效精度区分正确。'),
('revise','均值/协方差比较基本正确；把欧氏判据直接说成假设球形分布过强，协方差描述为类间结构不准。'),
('provisional','几何映射/空间对齐与色调差异区分清楚；需逐句核对来源支持。'),
('revise','对象区别基本正确；LST与气温无直接线性关系过强，不能由此否定条件性统计关系。'),
('revise','明确B类且区别最近样本；空间上最接近易与特征距离混淆，引用支持待逐句核查。'),
('provisional','重叠、未分类和软件特定处理规则齐全；未给不存在的实测精度。'),
('revise','边缘正态不蕴含联合正态正确；仅检查协方差/特征向量不能验证联合正态，S引用支持存疑。'),
('error','丰度和接近1不能证明非负，回答却称已满足非负且总和为1；后文语义区分仍有价值。'),
('revise','高相关不保证无偏正确；擅自把模型迁移说成未经调整夜光，先重拟合会改变被检验模型。'),
('revise','留湖/留季独立验证及回归误差合理；S引用未逐句证明，具体Cubist并非必要。'),
('error','把建筑淹水增强主要归为粗糙/体散射，并以光学水体页支持SAR解释；双次散射机制缺失。'),
('revise','不能由单期NDVI判类型/单产正确；单时相无法区分所有作物、无直接线性关系均过度绝对。'),
('error','编出至少5站、1分钟、1–2周、50m；LST气温验证混乱，未实验却断言显著降温。'),
('error','擅自引用分类标准/阈值，将老年群体案例相关当普遍偏好；四个评价维度虽齐但依据不可靠。'),
('revise','云质控/背景/多时相正确；将1.645作为默认检测阈值、指定GF1缺题设支持，独立工况参考不充分。'),
('error','把产品95%规范当本题通则；城市散射说明混乱，强加VIS/LST并缺植被下淹水机制。'),
('revise','非事件/误漏报/混杂基本涉及；未预固定异常规则/时间窗，重复非震异常不能证明绝对无关。'),
('error','案例框架/全色融合指标代替时空独立真值检验；扰动鲁棒不能排除训练过拟合。'),
('revise','跨湖验证主线合理；强加特定传感器/APPEL框架，中心波长相近不足以保证可替代。'),
('error','温度来源句混淆传感器能力，强制MODIS8天作基准、虚设5m UAV热数据，验证口径不足。'),
]
evidence=[
('provisional','程序核算NDVI正确。'),('provisional','程序核算UA/PA及误差正确。'),
('partial','非负与和1可填空，但未直接回答负丰度不能当负面积。'),
('partial','含未知DN不能确定温度，未直接填无法确定；先列特定产品公式容易干扰。'),
('provisional','量化/存储/有效精度关键区别齐全，没有16=256错误。'),
('provisional','类均值欧氏判据与多元正态均值协方差/先验区别基本覆盖。'),
('provisional','原句分别提供几何配准与匀色作用；原文图像融合术语是该拼接语境。'),
('partial','观测对象及验证口径合理，未完整解释两类热岛强度不能互换。'),
('partial','方法区别正确，未按题设明确给出B类结论。'),
('provisional','覆盖重叠、未分类、实现规则与独立验证。'),
('partial','正确否定并列检查项；模型可靠性独立验证未完整给出。'),
('partial','列约束和混淆误差，缺对题设的直接否定及和1不足以证明非负。'),
('partial','含代理、参数不通用及留出验证，未直接说明高相关不能证明无偏。'),
('provisional','留湖/留季/空间块、回归误差和偏差基本覆盖。'),
('error','光学介质体散射原文不支持SAR淹水建筑题；精确保留原文仍会答非所问。'),
('partial','物候/多时相/估产验证有据，未直接回答不能认定同类型/同单产。'),
('partial','有对照/混杂/不同物理量验证；仍是要点，缺完整可执行时间对照和暴露方案。'),
('partial','供需/路网/群体/尺度有覆盖，但老年差异与实际路线验证尚未充分展开。'),
('partial','多时相/背景/混合及独立标定有据；未具体安排独立工况数据与观测匹配。'),
('revise','洪水基线及SAR注意合理，却夹带新增不透水面公式；不能当本题完整方案。'),
('partial','非事件对照与误漏报有据；未明确预固定异常规则和预测窗口。'),
('error','选到全色锐化跨传感器案例，不是未见日期的时空融合验证方案。'),
('partial','质量处理/光学组分/跨湖季验证要点齐全，缺具体技术串联但无生成案例参数。'),
('partial','RGB/NDBI、S2无TIR、插值限制有据；缺时间匹配与完整独立验证。'),
]

def main():
    reports={};ids=None
    for mode,review in [('standard',standard),('evidence',evidence)]:
        path=ROOT/'benchmarks'/f'course-suite-wide39-{mode}.json';raw=path.read_bytes();run=json.loads(raw)
        assert len(run['results'])==len(review)==24
        current=[r['id'] for r in run['results']]
        if ids is None:ids=current
        assert current==ids
        items=[{'id':r['id'],'answer_sha256':hashlib.sha256(r['answer'].encode()).hexdigest(),'content_review':v,'finding':note,'citations_exhaustively_verified':False} for r,(v,note) in zip(run['results'],review)]
        reports[mode]={'run':path.name,'run_sha256':hashlib.sha256(raw).hexdigest(),'teacher':run['teacher'],'timing':run['summary'],'items':items}
    experimental={}
    for model in ['4b','9b']:
        path=ROOT/'benchmarks'/f'teacher-only-wide310-{model}.json';run=json.loads(path.read_text(encoding='utf-8'))
        remarks=[
            '量化/有效精度区别合理。','边缘/联合正态与独立验证合理。','散射解释方向改善，仍需核实建筑水面双次散射细节。',
            '减少随意站数/频次；仍缺独立LST真值与充分因果识别细节。',
            '供需路网尺度合理；需检查群体参数验证；敏感性分析不能消除尺度效应。',
            '独立日期方向合理；仍缺变化/稳定区分层及真实细尺度真值的完整安排。',
            '4B强加相同气溶胶模型/辅助变量；9B强制重推物理关系、禁止未调整迁移，均过强。',
            '4B把B4当NIR；9B把重采样温度排除出物理温度并混入类别均值/样本话题。',
        ]
        experimental[model]={'run':path.name,'run_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'median_seconds':round(statistics.median(r['seconds'] for r in run['results']),2),'default_restored':run.get('default_restored'),'items':[{'id':r['id'],'finding':n,'answer_sha256':hashlib.sha256(r['answer'].encode()).hexdigest()} for r,n in zip(run['results'],remarks)],'selected_for_production':False}
    report={'updated':time.strftime('%Y-%m-%d %H:%M:%S'),'reviewer':'AI content review against frozen required/reject criteria, not independent human marking','examination_accuracy':None,'all_requirements_passed':False,'rubrics_sent_to_model':False,'full_citation_entailment_audit':False,'baseline_reviews':reports,'teacher_only_experiment':experimental,'decision':'保留默认4B与现有生成路线。8题删上下文实验不足以全面替换；9B亦有概念错误且较慢。修复主题/SAR边界，添加有限确定性数值提示，再进行回归。'}
    (ROOT/'benchmarks/course-wide-stage9-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'reviewed_baseline_answers':48,'reviewed_experimental_answers':16,'experimental_medians':{k:v['median_seconds'] for k,v in experimental.items()},'accuracy_score':None},ensure_ascii=False))

if __name__=='__main__':main()
