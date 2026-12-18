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
echo  SUNUM MODU - slaytlari elinle yonet
echo  Avuc: ileri   Basparmak asagi: geri
echo  Sag ustte kucuk kamera balonu acilir: surukle = tasi, cift tik = buyut, sag tik = menu (cikis)
echo  Simdi PowerPoint sunumunu acip F5 ile tam ekran baslatin.
echo.
"%PY%" el_kontrol.py --mod sunum --balon
if errorlevel 1 pause
