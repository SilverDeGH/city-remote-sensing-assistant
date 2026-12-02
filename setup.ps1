$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    throw '需要先安装 Python 3.11 或更高版本，并确保 py 命令可用。'
}

$Venv = Join-Path $Root '.venv'
if (-not (Test-Path (Join-Path $Venv 'Scripts\python.exe'))) {
    py -3 -m venv $Venv
}
$Python = Join-Path $Venv 'Scripts\python.exe'
& $Python -m pip install --upgrade pip
& $Python -m pip install -r (Join-Path $Root 'requirements.txt')

foreach ($Folder in @('cache','logs','temp','desktop-data','models','index')) {
    New-Item -ItemType Directory -Force -Path (Join-Path $Root $Folder) | Out-Null
}

Write-Host ''
Write-Host '依赖安装完成。'
if (-not (Test-Path (Join-Path $Root 'index\chunks.json'))) {
    Write-Host '尚未检测到课程索引。请将自己的课程资料导入后运行 app\library_update.py，或设置 URBAN_RS_INDEX 指向已有索引。' -ForegroundColor Yellow
}
if (-not (Test-Path (Join-Path $Root 'models\bge-small-zh\model_quantized.onnx'))) {
    Write-Host '尚未检测到向量模型。请准备 models\bge-small-zh 和本地 Ollama 模型后再启动。' -ForegroundColor Yellow
}
Write-Host '运行 .\run.ps1 启动应用。'
