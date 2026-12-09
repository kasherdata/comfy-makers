@echo off
cd /d "%~dp0"
where python >nul 2>nul && (python makers.py %* & goto :eof)
if exist "..\ComfyUI_windows_portable\python_embeded\python.exe" ("..\ComfyUI_windows_portable\python_embeded\python.exe" makers.py %* & goto :eof)
echo Python was not found. Install Python 3.10 or newer from python.org (tick "Add python.exe to PATH"), or put this folder next to ComfyUI_windows_portable.
pause
