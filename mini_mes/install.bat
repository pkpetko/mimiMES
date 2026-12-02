:: ==============================================================================
:: FILENAME: install.bat
:: VERSION: 1.00.00
:: AUTHOR: Claude (pre Petra)
:: DATE: 2026-11-14
:: LAST_MODIFIED: 2026-11-14
:: CHANGES: v1.00.00 - FEATURE: instalacia mini-MES na Windows (venv + balicky)
:: DESCRIPTION:
::   Najde Python 3.10+ (py launcher alebo python), vytvori virtualne prostredie
::   .venv v tomto priecinku a nainstaluje balicky z requirements.txt.
::   Internet je potrebny len pri instalacii. Spustit staci raz.
:: USAGE:
::   dvojklik na install.bat
:: EXIT CODES:
::   0 = nainstalovane, 1 = chyba (hlaska v okne)
:: ==============================================================================
@echo off
setlocal
cd /d "%~dp0"
title mini-MES - instalacia
echo.
echo  mini-MES - instalacia
echo  ---------------------

set "PY="
where py >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if not defined PY (
    where python >nul 2>nul
    if not errorlevel 1 set "PY=python"
)
if not defined PY goto :nopython

%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
if errorlevel 1 goto :oldpython
echo  Najdeny:
%PY% --version

echo.
echo  [1/3] Virtualne prostredie .venv ...
if not exist ".venv\Scripts\python.exe" %PY% -m venv .venv
if not exist ".venv\Scripts\python.exe" goto :fail

echo  [2/3] Aktualizacia pip ...
".venv\Scripts\python.exe" -m pip install --upgrade pip --disable-pip-version-check -q

echo  [3/3] Balicky (python-snap7, fastapi, uvicorn, pyyaml) ...
".venv\Scripts\python.exe" -m pip install -r requirements.txt --disable-pip-version-check
if errorlevel 1 goto :fail

".venv\Scripts\python.exe" -c "import snap7, fastapi, uvicorn, yaml; print('  Kontrola balickov: OK')"
if errorlevel 1 goto :fail

echo.
echo  Hotovo. Spusti start.bat
echo.
pause
exit /b 0

:nopython
echo.
echo  CHYBA: Python nie je nainstalovany alebo nie je v PATH.
echo  Stiahni Python 3.11 alebo novsi z https://www.python.org/downloads/
echo  a pri instalacii zaskrtni "Add python.exe to PATH". Potom spusti install.bat znova.
echo.
pause
exit /b 1

:oldpython
echo.
echo  CHYBA: Nasiel som len stary Python (potrebny je 3.10 alebo novsi, odporucany 3.11+),
echo  alebo je "python" len odkaz na Microsoft Store.
echo  Nainstaluj Python z https://www.python.org/downloads/ (zaskrtni "Add python.exe to PATH").
echo.
pause
exit /b 1

:fail
echo.
echo  CHYBA pri instalacii. Skontroluj pripojenie na internet a hlasky vyssie.
echo  Pri dalsom pokuse zmaz priecinok .venv a spusti install.bat znova.
echo.
pause
exit /b 1

:: ==============================================================================
:: ========================= END OF FILE ========================================
:: ==============================================================================
