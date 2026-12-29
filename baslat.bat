@echo off
cd /d "%~dp0"
if not exist data\webrulebench_html\gt_values.jsonl (
  powershell -NoProfile -Command "$z = Get-ChildItem $env:USERPROFILE\Downloads\webrulebench_all_*.zip | Sort-Object LastWriteTime | Select-Object -Last 1; if ($z) { Expand-Archive $z.FullName data\webrulebench_html -Force }"
)
python -m pip install -q -r requirements.txt
start "" cmd /c "timeout /t 8 >nul & start http://localhost:5000"
python demo_app.py
pause
