:: ==============================================================================
:: FILENAME: report.bat
:: VERSION: 1.00.00
:: AUTHOR: Claude (pre Petra)
:: DATE: 2026-11-14
:: LAST_MODIFIED: 2026-11-14
:: CHANGES: v1.00.00 - FEATURE: ulozenie reportu behu do suboru a jeho otvorenie
:: DESCRIPTION:
::   Vytvori report.html (Gantt, vytazenie, protokol, material) z mes.sqlite
::   a otvori ho v prehliadaci. Subor sa da poslat alebo archivovat, funguje offline.
::   Ide aj pocas behu MES (databazu len cita).
:: USAGE:
::   dvojklik na report.bat
:: EXIT CODES:
::   0 = report vytvoreny, 1 = chyba
:: ==============================================================================
@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo  Najprv spusti install.bat
    pause
    exit /b 1
)
".venv\Scripts\python.exe" report.py -o report.html
if errorlevel 1 (
    echo  Report sa nepodarilo vytvorit - bezala uz aspon raz simulacia?
    pause
    exit /b 1
)
start "" "report.html"
exit /b 0

:: ==============================================================================
:: ========================= END OF FILE ========================================
:: ==============================================================================
