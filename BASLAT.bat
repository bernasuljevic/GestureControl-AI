@echo off
rem GestureControl-AI baslatici ve kullanim kilavuzunu acar
cd /d "%~dp0"
if exist "venv\Scripts\pythonw.exe" (
  start "" "venv\Scripts\pythonw.exe" baslatici.pyw
  exit /b
)
where pyw >nul 2>nul && (
  start "" pyw baslatici.pyw
  exit /b
)
where pythonw >nul 2>nul && (
  start "" pythonw baslatici.pyw
  exit /b
)
echo Python bulunamadi. https://www.python.org adresinden Python kurun.
pause
