@echo off
rem Anki knowledge-ordering window launcher
setlocal
set "PORT=8765"
if not "%ANKI_ORDER_PORT%"=="" set "PORT=%ANKI_ORDER_PORT%"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0launch.ps1" -Port %PORT%
endlocal
