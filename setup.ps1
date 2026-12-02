$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw '需要先安装 Python 3.11 或更高版本，并确保 python 命令可用。'
}
$Version = & python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
if ([version]$Version -lt [version]'3.11') { throw "需要 Python 3.11 或更高版本，当前版本为 $Version。" }

$Venv = Join-Path $Root '.venv'
if (-not (Test-Path (Join-Path $Venv 'Scripts\python.exe'))) {
    python -m venv $Venv
}
$Python = Join-Path $Venv 'Scripts\python.exe'
& $Python -m pip install --upgrade pip
& $Python -m pip install -r (Join-Path $Root 'requirements.txt')

foreach ($Folder in @('cache','logs','temp','desktop-data','models','index','sources')) {
    New-Item -ItemType Directory -Force -Path (Join-Path $Root $Folder) | Out-Null
}

$Encoder = Join-Path $Root 'models\bge-small-zh'
New-Item -ItemType Directory -Force -Path $Encoder | Out-Null
$EncoderFiles = @{
    'model_quantized.onnx' = 'https://huggingface.co/Xenova/bge-small-zh-v1.5/resolve/main/onnx/model_quantized.onnx'
    'tokenizer.json' = 'https://huggingface.co/Xenova/bge-small-zh-v1.5/resolve/main/tokenizer.json'
}
foreach ($Name in $EncoderFiles.Keys) {
    $Target = Join-Path $Encoder $Name
    if (-not (Test-Path $Target)) { Invoke-WebRequest -Uri $EncoderFiles[$Name] -OutFile $Target }
}

Write-Host ''
Write-Host '依赖安装完成。'
if (-not (Test-Path (Join-Path $Root 'index\chunks.json'))) {
    Write-Host '尚未检测到课程索引。请将自己的课程资料导入后运行 app\library_update.py，或设置 URBAN_RS_INDEX 指向已有索引。' -ForegroundColor Yellow
}
Write-Host '已安装向量模型。'
Write-Host '请安装 Ollama，准备本地 Qwen3 4B Instruct 模型并按 app\Modelfile 创建 urban-rs-fast:latest。'
Write-Host '将可用的 PDF 放入 sources，然后运行 .\.venv\Scripts\python.exe app\build_index.py 构建检索索引。'
Write-Host '准备好模型和索引后，运行 .\run.ps1 启动应用。'
