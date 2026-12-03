@echo off
setlocal EnableExtensions
rem Service maintenance (single entry): install | start | stop | restart | status | uninstall

cd /d "%~dp0"

if exist "%~dp0scripts\install_service_win.bat" (
  set "WIN_DIR=%~dp0scripts"
) else if exist "%~dp0windows\install_service_win.bat" (
  set "WIN_DIR=%~dp0windows"
) else (
  echo ERROR: install_service_win.bat not found
  exit /b 1
)

if "%~1"=="" goto :usage

set "ACTION=%~1"
shift

if /i "%ACTION%"=="install" (
  call "%WIN_DIR%\install_service_win.bat" %*
  if errorlevel 1 exit /b %ERRORLEVEL%
  call :write_record
  if errorlevel 1 exit /b 1
  echo installed
  exit /b 0
)
if /i "%ACTION%"=="start" (
  call "%WIN_DIR%\start_service_win.bat" %*
  exit /b %ERRORLEVEL%
)
if /i "%ACTION%"=="stop" (
  call "%WIN_DIR%\stop_service_win.bat" %*
  exit /b %ERRORLEVEL%
)
if /i "%ACTION%"=="restart" (
  call "%WIN_DIR%\restart_service_win.bat" %*
  exit /b %ERRORLEVEL%
)
if /i "%ACTION%"=="status" (
  call "%WIN_DIR%\install_service_win.bat" --status %*
  exit /b %ERRORLEVEL%
)
if /i "%ACTION%"=="uninstall" (
  call "%WIN_DIR%\install_service_win.bat" --uninstall %*
  if errorlevel 1 exit /b %ERRORLEVEL%
  call :remove_record
  echo uninstalled
  exit /b 0
)

echo Unknown action: %ACTION%
goto :usage

:usage
echo Usage: service.bat install^|start^|stop^|restart^|status^|uninstall
exit /b 1

:write_record
powershell -NoProfile -ExecutionPolicy Bypass -Command "$root='%~dp0'.TrimEnd('\'); $m=Get-Content -Raw -Encoding UTF8 (Join-Path $root 'product.json') | ConvertFrom-Json; $id=[string]$m.id; if ($id -notmatch '^[A-Za-z0-9_-]+$') { exit 1 }; $dir=if ($env:MXONEPEER_SERVICES_DIR) { $env:MXONEPEER_SERVICES_DIR } else { Join-Path $env:USERPROFILE '.mxonepeer\services' }; New-Item -ItemType Directory -Force -Path $dir | Out-Null; $path=Join-Path $dir ($id+'.json'); $now=[DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ssZ'); $installed=$now; if (Test-Path $path) { try { $old=Get-Content -Raw -Encoding UTF8 $path | ConvertFrom-Json; if ($old.installedAt) { $installed=[string]$old.installedAt } } catch {} }; $port=0; if ($m.port) { $port=[int]$m.port }; $health='/'; if ($m.healthPath) { $health=[string]$m.healthPath }; $record=[ordered]@{ productId=$id; title=[string]$m.title; subtitle=[string]$m.subtitle; version=[string]$m.version; installDir=$root; port=$port; healthPath=$health; serviceScript='service.bat'; installedAt=$installed; updatedAt=$now }; [IO.File]::WriteAllText($path, ($record | ConvertTo-Json -Compress))"
exit /b %ERRORLEVEL%

:remove_record
powershell -NoProfile -ExecutionPolicy Bypass -Command "$m=Get-Content -Raw -Encoding UTF8 '%~dp0product.json' | ConvertFrom-Json; $id=[string]$m.id; if ($id -match '^[A-Za-z0-9_-]+$') { $dir=if ($env:MXONEPEER_SERVICES_DIR) { $env:MXONEPEER_SERVICES_DIR } else { Join-Path $env:USERPROFILE '.mxonepeer\services' }; Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path $dir ($id+'.json')) }"
exit /b 0

