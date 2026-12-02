#!/usr/bin/env bash
# ==============================================================================
# FILENAME: stop.sh
# VERSION: 1.00.00
# AUTHOR: Claude (pre Petra)
# DATE: 2026-11-23
# LAST_MODIFIED: 2026-11-23
# CHANGES: v1.00.00 - FEATURE: ukončenie MES a simulátora PLC spustených cez start.sh
# DESCRIPTION:
#   Pošle SIGTERM procesom z run/*.pid, počká max. 5 s, potom SIGKILL.
#   Dáta (zákazky, sklad) ostávajú v mes.sqlite.
# USAGE:
#   ./stop.sh
# EXIT CODES:
#   0 = zastavené (alebo nič nebežalo)
# ==============================================================================
set -u
cd "$(dirname "$0")" || exit 1
stopped=0
for name in web sim_plc; do                       # najprv MES, potom simulátor
    f="run/$name.pid"
    [ -f "$f" ] || continue
    pid=$(cat "$f")
    if kill -0 "$pid" 2>/dev/null; then
        kill "$pid" 2>/dev/null
        for _ in 1 2 3 4 5 6 7 8 9 10; do kill -0 "$pid" 2>/dev/null || break; sleep 0.5; done
        kill -0 "$pid" 2>/dev/null && kill -9 "$pid" 2>/dev/null
        echo "Zastavený $name (PID $pid)"
        stopped=1
    fi
    rm -f "$f"
done
[ "$stopped" = 1 ] || echo "mini-MES nebežal."
exit 0
# ==============================================================================
# ========================= END OF FILE ========================================
# ==============================================================================
