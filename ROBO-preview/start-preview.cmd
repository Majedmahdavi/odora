@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%~dp0..\.robo-preview-deps;%~dp0..\ROBO_reference_2026-11-10\src"
set "PYTHONIOENCODING=utf-8"
python -B study\server.py --port 5512
if errorlevel 1 pause
