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
echo  [1/3] Hiz olcumu (Roboflow Inference vs yerel model, isi haritasi maliyeti)...
"%PY%" benchmark.py --isi
echo.
echo  [2/3] Isi haritalari (her hareketten 3 ornek)...
"%PY%" isi_haritasi.py --adet 3
echo.
echo  [3/3] Gercek dunya testi analizi...
"%PY%" analiz.py --haric 20261204-163329
echo.
echo  Bitti. Sonuclar: sonuclar\benchmark.csv, sonuclar\isi_haritalari\, sonuclar\gercek_test\
start "" "%~dp0sonuclar"
pause
