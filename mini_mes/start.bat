:: ==============================================================================
:: FILENAME: start.bat
:: VERSION: 1.00.00
:: AUTHOR: Claude (pre Petra)
:: DATE: 2026-11-14
:: LAST_MODIFIED: 2026-11-14
:: CHANGES: v1.00.00 - FEATURE: spustenie simulatora PLC + MES a otvorenie stranok
:: DESCRIPTION:
::   Otvori dve okna: "mini-MES - simulator PLC" (sim_plc.py) a "mini-MES - MES"
::   (web.py). Potom otvori v prehliadaci MES, simulator a velin linky.
::   Okna nechaj otvorene, kym pracujes. Ukoncenie: stop.bat.
:: USAGE:
::   dvojklik na start.bat (po jednorazovom install.bat)
:: EXIT CODES:
::   0 = spustene, 1 = chyba (chyba instalacia)
:: ==============================================================================
@echo off
setlocal
cd /d "%~dp0"
title mini-MES - start

if not exist ".venv\Scripts\python.exe" (
    echo.
    echo  Najprv spusti install.bat
    echo.
    pause
    exit /b 1
)

echo.
echo  Spustam simulator PLC ...
start "mini-MES - simulator PLC" cmd /k .venv\Scripts\python.exe sim_plc.py
timeout /t 3 /nobreak >nul

echo  Spustam MES ...
start "mini-MES - MES" cmd /k .venv\Scripts\python.exe web.py
timeout /t 5 /nobreak >nul

echo  Otvaram stranky v prehliadaci ...
start "" "http://127.0.0.1:8000/"
start "" "http://127.0.0.1:8001/"
start "" "http://127.0.0.1:8000/linka"

echo.
echo  MES:        http://127.0.0.1:8000/
echo  Simulator:  http://127.0.0.1:8001/
echo  Velin:      http://127.0.0.1:8000/linka
echo  Report:     http://127.0.0.1:8000/report
echo.
echo  Okna "mini-MES - simulator PLC" a "mini-MES - MES" nechaj otvorene.
echo  Ukoncenie: stop.bat (alebo zatvor obe okna).
echo.
timeout /t 15
exit /b 0

:: ==============================================================================
:: ========================= END OF FILE ========================================
:: ==============================================================================
