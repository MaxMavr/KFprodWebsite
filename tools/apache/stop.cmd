@echo off
chcp 65001 >nul
setlocal
set "KF_APACHE_RUNTIME=%~dp0.runtime"

powershell.exe -NoProfile -Command ^
  "$ErrorActionPreference = 'Stop';" ^
  "[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false);" ^
  "$apachePidFile = Join-Path $env:KF_APACHE_RUNTIME 'httpd.pid';" ^
  "if (-not (Test-Path -LiteralPath $apachePidFile)) { Write-Host 'Apache не запущен.'; exit 0 };" ^
  "$apacheProcessId = [int]([IO.File]::ReadAllText($apachePidFile).Trim());" ^
  "$apacheProcess = Get-Process -Id $apacheProcessId -ErrorAction SilentlyContinue;" ^
  "if ($null -eq $apacheProcess) { Write-Host 'Apache не запущен.'; exit 0 };" ^
  "$expectedExecutable = 'C:\Program Files\Apache\bin\httpd.exe';" ^
  "if (-not [string]::Equals($apacheProcess.Path, $expectedExecutable, [StringComparison]::OrdinalIgnoreCase)) { throw 'Этот PID принадлежит другой программе. Остановка отменена.' };" ^
  "$shutdownEvent = [Threading.EventWaitHandle]::OpenExisting(('ap{0}_shutdown' -f $apacheProcessId));" ^
  "try { [void]$shutdownEvent.Set() } finally { $shutdownEvent.Dispose() };" ^
  "if (-not $apacheProcess.WaitForExit(15000)) { throw 'Apache ещё не завершил работу. Подробности: tools\apache\.runtime\error.log.' };" ^
  "Write-Host 'Apache остановлен.';"

if errorlevel 1 (
    echo Для продолжения нажми любую клавишу.
    pause >nul
    exit /b 1
)
