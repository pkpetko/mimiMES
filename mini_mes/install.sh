#!/usr/bin/env bash
# ==============================================================================
# FILENAME: install.sh
# VERSION: 1.00.00
# AUTHOR: Claude (pre Petra)
# DATE: 2026-11-23
# LAST_MODIFIED: 2026-11-23
# CHANGES: v1.00.00 - FEATURE: inštalácia mini-MES na Linux do spoločného venv (config.yaml python.venv)
# DESCRIPTION:
#   Vytvorí spoločný venv (ak na ceste z config.yaml ešte nie je) a nainštaluje alebo
#   aktualizuje balíky z requirements.txt. Nastaví spúšťacie práva skriptov.
#   Internet treba len pri inštalácii.
# USAGE:
#   ./install.sh            (alebo: bash install.sh)
#   PYTHON=python3.12 ./install.sh   - iný Python na vytvorenie venv
# EXIT CODES:
#   0 = nainštalované, 1 = chyba (hláška vypísaná)
# ==============================================================================
set -u
cd "$(dirname "$0")" || exit 1
source ./venv_lib.sh

echo "mini-MES – inštalácia (Linux)"
echo "-----------------------------"
echo "venv z config.yaml: $(venv_path)"
venv_ensure force || exit 1
chmod +x ./*.sh 2>/dev/null
"$VENV_PY" -c 'import snap7, fastapi, uvicorn, yaml; print("Balíky OK, Python", __import__("sys").version.split()[0])' || exit 1
echo
echo "Hotovo. Spustenie: ./start.sh   Ukončenie: ./stop.sh   Report: ./report.sh"
exit 0
# ==============================================================================
# ========================= END OF FILE ========================================
# ==============================================================================
