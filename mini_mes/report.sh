#!/usr/bin/env bash
# ==============================================================================
# FILENAME: report.sh
# VERSION: 1.00.00
# AUTHOR: Claude (pre Petra)
# DATE: 2026-11-23
# LAST_MODIFIED: 2026-11-23
# CHANGES: v1.00.00 - FEATURE: report behu do report.html (Linux, spoločný venv)
# DESCRIPTION:
#   Vytvorí report.html z mes.sqlite (aj keď MES nebeží) a otvorí ho v prehliadači,
#   ak beží grafické prostredie. Inak vypíše cestu.
# USAGE:
#   ./report.sh
# EXIT CODES:
#   0 = report vytvorený, 1 = chyba
# ==============================================================================
set -u
cd "$(dirname "$0")" || exit 1
source ./venv_lib.sh
venv_ensure || exit 1
"$VENV_PY" report.py --config config.yaml -o report.html || exit 1
if { [ -n "${DISPLAY:-}" ] || [ -n "${WAYLAND_DISPLAY:-}" ]; } && command -v xdg-open >/dev/null 2>&1; then
    xdg-open report.html >/dev/null 2>&1 &
else
    echo "Report: $(pwd)/report.html"
fi
exit 0
# ==============================================================================
# ========================= END OF FILE ========================================
# ==============================================================================
