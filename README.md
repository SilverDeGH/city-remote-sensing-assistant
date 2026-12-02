# 城市遥感助手

面向城市遥感课程资料的本地检索、原文引用和答题辅助工具。应用默认在 Windows 上运行，数据和模型保存在本机，不上传到远程服务。

## 快速开始

1. 安装 Python 3.11 或更高版本、Git 和 Ollama。
2. 克隆仓库并进入目录。
3. 在 PowerShell 中运行 `./setup.ps1`。
4. 运行 `ollama pull qwen3:4b-instruct`，再按 `app/Modelfile` 创建 `urban-rs-fast:latest`。
5. 将有权使用的 PDF 放进 `sources`，运行 `.venv\Scripts\python.exe app\build_index.py`。
6. 运行 `./run.ps1`。

`setup.ps1` 会安装 Python 依赖并下载 BGE 向量模型。课程 PDF、向量索引、教师资料和生成模型权重没有放进公开仓库，避免重新分发可能受版权保护的课程内容和大型模型文件。完整问答需要本地 Ollama 模型和至少一份可索引的 PDF。也可以通过 `URBAN_RS_INDEX` 指向已有索引目录。

应用使用以下模型资源。Ollama 使用其默认本地模型目录和默认端口。

- `models\bge-small-zh\model_quantized.onnx`
- `models\bge-small-zh\tokenizer.json`
- 可选的 `models\bge-reranker-base`，缺少时仍可使用基础检索
- Ollama 中的 `urban-rs-fast:latest`

完整使用说明见 [使用说明.md](使用说明.md)，第三方许可见 [app/THIRD_PARTY_NOTICES.md](app/THIRD_PARTY_NOTICES.md)。
