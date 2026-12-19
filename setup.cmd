@echo off
setlocal
cd /d "%~dp0"
where uv >nul 2>nul || (
    echo Please install uv first: https://docs.astral.sh/uv/
    exit /b 1
)
if not exist ".runtime\Scripts\python.exe" uv venv --python 3.12 .runtime
if not exist ".runtime\Scripts\python.exe" exit /b 1
uv pip install --python .runtime\Scripts\python.exe -r requirements.txt "manim==0.22.1" "imageio-ffmpeg==0.6.0" || exit /b 1
if /i "%~1"=="--voice" (
    uv pip install --python .runtime\Scripts\python.exe -r requirements-voice.txt || exit /b 1
    .runtime\Scripts\python.exe -m manim_teacher.models || exit /b 1
)
powershell.exe -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $root=(Get-Location).Path; $link=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $root 'ManimTeacher.lnk')); $link.TargetPath=Join-Path $root '.runtime\Scripts\pythonw.exe'; $link.WorkingDirectory=$root; $link.Arguments='-m manim_teacher.ui'; $link.IconLocation=Join-Path $root 'manim_teacher\views\mark.ico'; $link.Save()" || exit /b 1
echo Open the management window: "%CD%\ManimTeacher.lnk"
echo MCP command: "%CD%\.runtime\Scripts\python.exe" -m manim_teacher.server
echo Working directory: "%CD%"
echo Build sample: .runtime\Scripts\python.exe -m manim_teacher build ip
