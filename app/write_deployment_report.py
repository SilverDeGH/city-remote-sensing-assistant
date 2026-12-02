from pathlib import Path
import json,requests,datetime
root=Path(__file__).resolve().parent.parent
standard=json.loads((root/'benchmarks/answers.json').read_text(encoding='utf-8'))['results']
deep=json.loads((root/'benchmarks/deep-answers.json').read_text(encoding='utf-8'))
s=requests.Session();s.trust_env=False
status=s.get('http://127.0.0.1:8765/api/status').json()
models=s.get('http://127.0.0.1:11439/api/ps').json()
(root/'benchmarks/final-service-status.json').write_text(json.dumps({'status':status,'models':models},ensure_ascii=False,indent=2),encoding='utf-8')
lines=['# 本地部署与质量检查记录','',f'记录时间：{datetime.datetime.now():%Y-%m-%d %H:%M:%S}','',
'访问：http://127.0.0.1:8765','项目根目录：E:\\城市遥感助手','',
'## 部署完成项','',
'- Ryzen 7 5800H / 16GB RAM / RTX 3060 Laptop 6GB。',
'- 独立 Python 3.12 环境、Ollama 0.40.16、模型与缓存全部放于本目录。',
'- 标准模型：Qwen3-4B-Instruct-2507 Q4_K_M；可选深入推理：Qwen3-4B-Thinking-2507。',
'- 6144 上下文；单次请求；Vulkan 显卡推理。最终模型约占 3.6GB，实测 100% GPU。',
'- 16 份 PDF、4804 页、8335 检索片段；原件与副本 SHA256 一致。',
'- 147 页补充 OCR，114 页增加文字；中文语义检索与关键词检索结合。',
'- 本机页面提供四类题型、标准/精简长度、标准/深入推理、原页预览、复制与停止。',
'- 本次未加入外部网络材料，默认答题完全本地，不需要在线模型账号。','',
'## 速度实测','',
'以下为少量代表题，不代表考试准确率，也不保证所有题目耗时。模型切换与首次加载会更慢。','',
'|题型/模式|首字（秒）|完成（秒）|达到上限|','|---|---:|---:|---|']
for r in standard[:4]+deep:
    lines.append(f"|{r['kind']} / {r.get('mode','标准参考')}|{r['first_token_seconds']}|{r['total_seconds']}|{r['truncated']}|")
lines+=['','## 准确性结论：尚不能满足无需核对的自动答题','',
'检索的 20 个代表题均有相关关键词命中，页面检索与 PDF 预览检查通过。但这不等于答案准确。',
'实际审读发现：标准与深入推理模型均可能混淆术语、给出错误波段编号、编造精度数字，或把不支持结论的片段标为引用。深入推理耗时明显增加，也未消除这些错误。',
'NDVI 标准公式与明确给定近红外/红光反射率的简单计算已加入固定公式和十进制校核。此功能不覆盖一般数值计算。',
'已增加资料不足提示、引用编号检查、常见术语校核提示，以及 ε 被误称为反照率时的更正。以上是局部规则，不能视为完整事实验证。',
'建议用法：先检索原文，再看模型参考答案；关键定义、公式、波段、数值与论证依据逐条核对原页。不要把模型输出直接当标准答案。','',
'## 检查文件','',
'benchmarks/retrieval.json：20 题检索记录。',
'benchmarks/answers.json：标准模式真实输出，包含仍存在的错误。',
'benchmarks/deep-answers.json：深入模式真实输出，包含仍存在的错误。',
'benchmarks/ui-check.json：检索与原页预览。',
'benchmarks/generation-ui-check.json：数值题生成与复制。',
'benchmarks/final-service-status.json：最终服务与显卡加载信息。','',
'模型主体 SHA256：85e4a5b7b8ef0e48af0e8658f5aaab9c2324c76c1641493f4d1e25fce54b18b9。']
(root/'部署与实测报告.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('Report saved on E drive.')
