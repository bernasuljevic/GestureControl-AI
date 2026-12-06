@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem venv'i "activate" ile degil dogrudan python.exe ile kullaniyoruz: proje tasinsa da calisir
set "PY=%~dp0venv\Scripts\python.exe"
if not exist "%PY%" (
  echo [HATA] venv bulunamadi. Proje klasorunde PowerShell'de:
  echo     python -m venv venv
  echo     venv\Scripts\python.exe -m pip install -r requirements.txt
  pause
  exit /b 1
)
"%PY%" -c "import ultralytics, cv2, yaml" 2>nul
if errorlevel 1 (
  echo [HATA] venv'de kutuphaneler eksik. Proje klasorunde PowerShell'de:
  echo     venv\Scripts\python.exe -m pip install -r requirements.txt
  pause
  exit /b 1
)
echo.
echo  KURU TEST - hicbir tusa basilmaz, sadece algilanan hareketler yazilir
echo.
"%PY%" el_kontrol.py --kuru
pause
