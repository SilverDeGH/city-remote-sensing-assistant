from pathlib import Path
import json,statistics
from core import ROOT,review_answer
def read(name):return json.loads((ROOT/'benchmarks'/name).read_text(encoding='utf-8'))
def merged(*groups):
    rows={}
    for group in groups:
        for row in group:rows[row['id']]=row
    return list(rows.values())
baseline=read('teacher-exam-baseline.json')
release=merged(read('teacher-exam-final.json'),read('teacher-exam-final-patched.json'))
transfer=merged(read('teacher-exam-transfer-initial.json'),read('teacher-exam-transfer.json'))
candidate=read('teacher-exam-candidate7b.json')
for row in release+transfer:
    row['post_audit_notes']=review_answer(row['question'],row['answer'])
    assert row.get('answer') and not row.get('error'),row['id']
for label,rows in [('release',release),('transfer-release',transfer)]:
    (ROOT/'benchmarks'/('teacher-exam-'+label+'.json')).write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
summary={'diagnostic_cases':len(release),'transfer_cases':len(transfer),'weight_finetuning':False,'baseline_median_seconds':round(statistics.median(r['wall_seconds'] for r in baseline),2),'release_median_seconds':round(statistics.median(r['wall_seconds'] for r in release),2),'release_generated_median_seconds':round(statistics.median(r['wall_seconds'] for r in release if not r.get('calculation_checked')),2),'candidate_7b_range_seconds':[min(r['wall_seconds'] for r in candidate),max(r['wall_seconds'] for r in candidate)],'candidate_7b_selected':False,'assessment':'diagnostic testing, not an official examination score or guarantee','remaining_observed_issues':['专业光学、热过程与几何表述仍可能出错','个别引用不能支持对应结论','综合题仍可能自行给出阈值或因果结论','规则校核只能覆盖已知模式，不能全面验证事实']}
(ROOT/'teacher/evaluation-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
text=f'''# 教师强化阶段记录

系统现已接入18个知识主题、18道异题示例、23处课程页面关联和5项实际获取并核查的网络资料。教师讲解以[T编号]单独展示，课程摘录以[S编号]展示，原文直出仍不经模型改写。

## 方法与实际训练状态

本轮采用课程证据检索、带出处的教师讲解、异题示例、适用范围受限的程序计算和已知错误提示。**没有执行模型权重微调**，不将提示或RAG称作LoRA训练完成。`sft-candidates.jsonl`是18条带来源的候选蒸馏样本，需要扩充并人工复核后才适合评估权重训练。

## 本机测评

- 12道诊断题覆盖温度、传感器、光谱混合、分类精度、因果设计、夜光、水质、InSAR、热岛、NDVI及变化面积。复测完成，无答题接口错误。
- 另6道不同措辞/数字的迁移题没有作为教师示例。测试中发现的错误继续用于纠错，因此这些结果是开发诊断，不是严格独立盲测。
- 原版诊断题完成时间中位数约{summary['baseline_median_seconds']}秒；当前诊断版本中位数约{summary['release_median_seconds']}秒，排除程序计算后生成题中位数约{summary['release_generated_median_seconds']}秒。均为预热后单机少量样题，不能保证实际考试每题耗时。
- Qwen2.5-7B候选4题约{summary['candidate_7b_range_seconds'][0]}—{summary['candidate_7b_range_seconds'][1]}秒，仍出现几何概念和案例套用错误，未选作默认。首次样题含模型加载时间。候选权重留在E盘，日常默认仍为4B。

## 已明确修复的功能问题

1. 计算NDVI后不会再跳过后续“DN存在偏移能否代入”的小问。
2. 对范围明确的Landsat C2 L2 ST_B10换算，使用已核对的缩放、偏移与Decimal数值计算。DN45000为302.8109K、29.6609℃；DN50000为319.901K、46.751℃。其他问题或不明产品不套该计算捷径。
3. 分类验证的教师卡不再误配到连续水质浓度回归，减少UA/PA替代RMSE的错误。
4. 方案题减少输入具体研究案例的精度、城市与年份；保留相关理论页面，并增加原始PDF表格列错位提示。
5. 针对已观察的热过程、InSAR几何、夜光参数、传感器能力和无依据方案参数提供明确校核提示。
6. 教师讲解、外部出处与课程原文分开显示；历史记录可保存并恢复教师卡。

## 尚未解决的精确性问题

本机4B仍会给出错误的专业细节、无充分支持的引用以及过强的因果结论。校核提示用于显露和纠正部分已知错误，不是全面事实验证。当前不能据此认定系统已达到“所有研究生结课题均可正确完成”的水平，也不能保证通过考试。正在以长期目标继续优化和扩大评测。

完整原始答题、耗时、失败与后续审查保存在`benchmarks/teacher-exam-*.json`。后续审查字段与当时的实际模型输出分开，未把事后修正冒充模型一次答对。

## 已查阅的可访问资料

- Copernicus Sentinel-2任务：https://sentiwiki.copernicus.eu/web/s2-mission
- Copernicus Sentinel-1应用：https://sentiwiki.copernicus.eu/web/s1-applications
- NASA NDVI：https://science.nasa.gov/earth/earth-observatory/measuring-vegetation-ndvi-evi/
- EOG夜光产品：https://eogdata.mines.edu/products/vnl/
- Landsat产品STAC：https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2

USGS网页请求受阻、Google目录超时；未将这些失败请求当成已读证据。NASA旧水质链接转到了通用页面，也未据此声称核查了专门水质讲义。论文DOI仅获取元数据，未声称读到全文。所有获取记录、文本与内容哈希在`teacher/references`。
'''
(ROOT/'teacher/强化与测评说明.md').write_text(text,encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False))
