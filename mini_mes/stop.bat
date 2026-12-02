:: ==============================================================================
:: FILENAME: stop.bat
:: VERSION: 1.00.00
:: AUTHOR: Claude (pre Petra)
:: DATE: 2026-11-14
:: LAST_MODIFIED: 2026-11-14
:: CHANGES: v1.00.00 - FEATURE: ukoncenie simulatora PLC a MES
:: DESCRIPTION:
::   Zatvori okna "mini-MES - ..." spustene cez start.bat (aj s Pythonom v nich).
::   Data (zakazky, sklad) ostavaju v mes.sqlite.
:: USAGE:
::   dvojklik na stop.bat
:: ==============================================================================
@echo off
echo.
echo  Ukoncujem mini-MES ...
taskkill /FI "WINDOWTITLE eq mini-MES - simulator PLC*" /T /F >nul 2>nul
taskkill /FI "WINDOWTITLE eq mini-MES - MES*" /T /F >nul 2>nul
echo  Hotovo.
timeout /t 3 >nul

:: ==============================================================================
:: ========================= END OF FILE ========================================
:: ==============================================================================
