$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root
$Python = Join-Path $Root '.venv\Scripts\python.exe'
if (-not (Test-Path $Python)) {
    throw '尚未初始化环境。请先运行 .\setup.ps1。'
}
if (-not (Test-Path (Join-Path $Root 'index\chunks.json'))) {
    throw '缺少课程索引。请先准备课程资料并构建 index，或设置 URBAN_RS_INDEX 指向已有索引。'
}
if (-not (Test-Path (Join-Path $Root 'models\bge-small-zh\model_quantized.onnx'))) {
    throw '缺少 models\bge-small-zh 向量模型。'
}
if (-not (Test-Path (Join-Path $Root 'index\course.sqlite3'))) {
    throw '课程索引不完整。请导入课程 PDF 并构建索引后再启动。'
}
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = Join-Path $Root 'app'
& $Python (Join-Path $Root 'app\launcher.py')
