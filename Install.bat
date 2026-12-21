@echo off
setlocal
cd /d "%~dp0"
echo Living Portraits - Windows NVIDIA setup
echo Downloads about 20 GB and needs 32 GB free for a new installation.
echo Use a short local folder, for example C:\LivingPortraits
echo Models come from Comfy-Org on Hugging Face. See README.md for licenses.
pause
where nvidia-smi >nul 2>&1 || (echo NVIDIA driver not found. Please update your driver first. & goto fail)
nvidia-smi --query-gpu=name,memory.total --format=csv
if not exist runtime mkdir runtime
if exist runtime\portable.ready goto weights
if exist runtime\ComfyUI (echo Existing incomplete runtime. Move the runtime folder aside before retrying. & goto fail)
call :fetch "https://www.7-zip.org/a/7zr.exe" "runtime\7zr.exe" "256feca8e274e5da655e2a284fabafd9f554365eb164862089dacd4e8276d282"
if errorlevel 1 goto fail
call :fetch "https://github.com/Comfy-Org/ComfyUI/releases/download/v0.49.0/ComfyUI_windows_portable_nvidia_cu126.7z" "runtime\portable.7z" "5ee30187506bd2414dc83d8cc5d48002aa91b93d04f2bba8a2a40df2339ffc9c"
if errorlevel 1 goto fail
runtime\7zr.exe x runtime\portable.7z -oruntime\unpacked -y
if errorlevel 1 goto fail
for /d %%D in (runtime\unpacked\*) do if exist "%%D\python_embeded\python.exe" (
  move "%%D\python_embeded" runtime\python_embeded
  move "%%D\ComfyUI" runtime\ComfyUI
)
if not exist runtime\python_embeded\python.exe goto fail
if not exist runtime\ComfyUI\main.py goto fail
echo v0.49.0>runtime\portable.ready
:weights
runtime\python_embeded\python.exe -s -c "import torch,sys; print(torch.__version__); sys.exit(0 if torch.cuda.is_available() else 1)"
if errorlevel 1 (echo CUDA unavailable. Check your NVIDIA driver. & goto fail)
runtime\python_embeded\python.exe -s engine.py
if errorlevel 1 goto fail
echo Setup complete. Double-click Start.bat.
pause
exit /b 0
:fetch
if not exist "%~2" (
  curl.exe -fL --retry 4 -C - -o "%~2.part" "%~1"
  if errorlevel 1 exit /b 1
  move /y "%~2.part" "%~2"
)
powershell.exe -NoProfile -Command "if ((Get-FileHash -Algorithm SHA256 -LiteralPath '%~2' -ErrorAction Stop).Hash -ne '%~3') {throw 'Checksum mismatch. Remove %~2 and retry.'}"
exit /b %errorlevel%
:fail
echo Setup stopped. Read the message above before retrying.
pause
exit /b 1
