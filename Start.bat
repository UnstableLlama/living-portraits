@echo off
setlocal
cd /d "%~dp0"
if not exist runtime\portable.ready (echo Run Install.bat first. & pause & exit /b 1)
runtime\python_embeded\python.exe -s app.py
if errorlevel 1 pause
