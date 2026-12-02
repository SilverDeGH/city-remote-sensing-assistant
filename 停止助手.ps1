$ErrorActionPreference='Stop'
$taskRoot=Split-Path -Parent $MyInvocation.MyCommand.Path
$taskRecord=Join-Path $taskRoot 'logs\processes.json'
if (Test-Path -LiteralPath $taskRecord) {
    $taskProcesses=Get-Content -LiteralPath $taskRecord -Raw | ConvertFrom-Json
    foreach($taskName in @('web','ollama')) {
        $taskEntry=$taskProcesses.$taskName
        if (-not $taskEntry) {continue}
        $taskProcess=Get-CimInstance Win32_Process -Filter "ProcessId=$($taskEntry.pid)" -ErrorAction SilentlyContinue
        if ($taskProcess -and $taskProcess.ExecutablePath -eq $taskEntry.executable -and $taskProcess.ExecutablePath.StartsWith($taskRoot+'\',[StringComparison]::OrdinalIgnoreCase)) {
            Stop-Process -Id $taskEntry.pid -ErrorAction SilentlyContinue
        }
    }
}
Write-Output '助手服务已停止。'
