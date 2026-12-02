# 城市遥感助手

面向城市遥感课程资料的本地检索、原文引用和答题辅助工具。应用默认在 Windows 上运行，数据和模型保存在本机，不上传到远程服务。

## 快速开始

1. 安装 Python 3.11 或更高版本。
2. 克隆仓库并进入目录。
3. 在 PowerShell 中运行 `.\setup.ps1`。
4. 准备课程索引和本地模型后运行 `.\run.ps1`。

课程 PDF、向量索引、教师资料和模型权重没有放进公开仓库。它们通常包含受版权保护的课程内容或体积较大的模型文件。可以将自己的 PDF 放入 `sources`，再运行 `.\.venv\Scripts\python.exe app\library_update.py` 构建索引。也可以通过 `URBAN_RS_INDEX` 指向已有索引目录。

应用需要以下模型资源。

- `models\bge-small-zh\model_quantized.onnx`
- `models\bge-small-zh\tokenizer.json`
- 可选的 `models\bge-reranker-base`
- 本地 Ollama 中的 `urban-rs-fast:latest`

完整使用说明见 [使用说明.md](使用说明.md)，第三方许可见 [app/THIRD_PARTY_NOTICES.md](app/THIRD_PARTY_NOTICES.md)。
