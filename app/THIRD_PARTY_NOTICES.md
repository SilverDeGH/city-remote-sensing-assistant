# 桌面版使用的开源项目

本项目的原生桌面层实际使用下列组件，不是将其它考试助手的界面直接改名：

- PySide6 / Qt for Python 6.8.3：https://github.com/pyside/pyside-setup 。使用动态安装的 Qt 库；适用组件的 LGPL/GPL 及第三方条款见已安装发行包和 third-party 中的许可证副本。运行环境可独立替换，没有将 Qt 静态链接进启动器。
- QtAwesome 1.4.0：https://github.com/spyder-ide/qtawesome ，MIT；所含字体、图标的各自授权见发行包中的许可证。
- Qt Material 2.17：https://github.com/UN-GCPDS/qt-material ，BSD-2-Clause。
- QtPy 2.4.3：https://github.com/spyder-ide/qtpy ，MIT。
- Ollama：https://github.com/ollama/ollama ，MIT；模型权重遵循各模型自身许可证。

主题与图标均通过这些组件实际加载；答题、检索、原文直出与自动环境管理复用和扩展本项目已有实现。没有宣称采用 PapyrusLM、AnythingLLM 或 BookMind 的代码，也没有将其效果作为本项目的实测。

本项目新增应用图标由本地几何绘图生成，不来自第三方商标。详细版本与许可证副本位于 app/third-party。

历史上的真实微调试验使用过独立训练环境；该环境、训练底座和候选权重已按最终模型选择删除，以下仅列明评测时实际使用过的组件：

- PyTorch 2.5.1+cu121：https://github.com/pytorch/pytorch ，BSD-3-Clause 及发行包第三方条款。
- Transformers 4.56.2：https://github.com/huggingface/transformers ，Apache-2.0。
- PEFT 0.17.1：https://github.com/huggingface/peft ，Apache-2.0；实际用于 LoRA 训练和候选对照。
- Accelerate 1.10.1：https://github.com/huggingface/accelerate ，Apache-2.0。
- bitsandbytes 0.48.1：https://github.com/bitsandbytes-foundation/bitsandbytes ，MIT；实际使用 NF4 内核。
- safetensors 0.6.2：https://github.com/huggingface/safetensors ，Apache-2.0。
- Qwen3-4B-Instruct-2507：https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507 ，Apache-2.0；固定版本与文件校验见 downloads/qwen3-hf-training-manifest.json。

候选未通过课程质量比较，因此当前运行只需 Ollama 正式主模型；正式运行不依赖训练组件。
