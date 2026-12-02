$ErrorActionPreference='Stop'
$taskRoot=Split-Path -Parent $MyInvocation.MyCommand.Path
$env:PYTHONUTF8='1'
$env:PYTHONPYCACHEPREFIX=Join-Path $taskRoot 'cache\pycache'
$env:TEMP=Join-Path $taskRoot 'temp'
$env:TMP=$env:TEMP
Start-Process -FilePath (Join-Path $taskRoot '城市遥感助手.exe') -WorkingDirectory $taskRoot
