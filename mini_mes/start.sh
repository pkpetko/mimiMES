#!/usr/bin/env bash
# ==============================================================================
# FILENAME: start.sh
# VERSION: 1.00.00
# AUTHOR: Claude (pre Petra)
# DATE: 2026-11-23
# LAST_MODIFIED: 2026-11-23
# CHANGES: v1.00.00 - FEATURE: spustenie simulátora PLC + MES na Linuxe na pozadí (spoločný venv)
# DESCRIPTION:
#   Overí spoločný venv (ak chýba, vytvorí ho a nainštaluje balíky), spustí na pozadí
#   sim_plc.py (simulátor PLC + jeho GUI) a web.py (MES). PID ukladá do run/,
#   výstup programov do logs/sim_plc.out a logs/web.out. Počká, kým MES odpovedá,
#   a otvorí stránky v prehliadači (ak beží grafické prostredie).
# USAGE:
#   ./start.sh                spustí simulátor + MES
#   ./start.sh --no-sim       len MES (reálne PLC alebo simulátor inde)
#   ./start.sh --no-browser   neotvárať prehliadač (server bez grafiky, SSH)
# EXIT CODES:
#   0 = beží, 1 = chyba (venv, port obsadený, MES sa nespustil)
# ==============================================================================
set -u
cd "$(dirname "$0")" || exit 1
source ./venv_lib.sh

# ==============================================================================
# SECTION: 1 PARAMETRE A KONTROLY
# ==============================================================================

SIM=1; BROWSER=1
for a in "$@"; do
    case "$a" in
        --no-sim) SIM=0 ;;
        --no-browser) BROWSER=0 ;;
        -h|--help) sed -n '/^# USAGE:/,/^# EXIT/p' "$0" | sed '1d;$d;s/^#   //'; exit 0 ;;
        *) echo "Neznámy parameter: $a (pozri ./start.sh --help)" >&2; exit 1 ;;
    esac
done

venv_ensure || exit 1
mkdir -p run logs

running() { [ -f "run/$1.pid" ] && kill -0 "$(cat "run/$1.pid")" 2>/dev/null; }

cfg() {   # cfg <sekcia> <kľúč> <predvolené>
    "$VENV_PY" - "$1" "$2" "$3" <<'PY'
import sys, yaml
sec, key, dflt = sys.argv[1:]
print((yaml.safe_load(open("config.yaml", encoding="utf-8")).get(sec) or {}).get(key, dflt))
PY
}
WEB_PORT=$(cfg web port 8000); GUI_PORT=$(cfg sim_gui port 8001)

# ==============================================================================
# END SECTION: 1
# ==============================================================================

# ==============================================================================
# SECTION: 2 SPUSTENIE
# ==============================================================================

start_one() {   # start_one <meno> <skript>
    if running "$1"; then
        echo "$1 už beží (PID $(cat "run/$1.pid"))"
        return 0
    fi
    nohup "$VENV_PY" "$2" --config config.yaml >>"logs/$1.out" 2>&1 &
    echo $! >"run/$1.pid"
    echo "Spúšťam $1 (PID $!) – výstup v logs/$1.out"
}

wait_http() {   # wait_http <port> <sekundy>
    "$VENV_PY" - "$1" "$2" <<'PY'
import sys, time, urllib.request
port, limit = int(sys.argv[1]), float(sys.argv[2])
end = time.time() + limit
while time.time() < end:
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=1); sys.exit(0)
    except Exception:
        time.sleep(0.5)
sys.exit(1)
PY
}

if [ "$SIM" = 1 ]; then
    start_one sim_plc sim_plc.py
    sleep 2
    running sim_plc || { echo "CHYBA: simulátor PLC skončil – pozri logs/sim_plc.out" >&2; tail -5 logs/sim_plc.out >&2; exit 1; }
fi
start_one web web.py
if ! wait_http "$WEB_PORT" 20; then
    echo "CHYBA: MES neodpovedá na porte $WEB_PORT – pozri logs/web.out" >&2
    tail -5 logs/web.out >&2
    exit 1
fi

# ==============================================================================
# END SECTION: 2
# ==============================================================================

# ==============================================================================
# SECTION: 3 PREHLIADAČ A ADRESY
# ==============================================================================

URLS="http://127.0.0.1:$WEB_PORT/ http://127.0.0.1:$WEB_PORT/linka"
[ "$SIM" = 1 ] && URLS="$URLS http://127.0.0.1:$GUI_PORT/"
if [ "$BROWSER" = 1 ] && { [ -n "${DISPLAY:-}" ] || [ -n "${WAYLAND_DISPLAY:-}" ]; } \
        && command -v xdg-open >/dev/null 2>&1; then
    for u in $URLS; do xdg-open "$u" >/dev/null 2>&1 & done
fi
echo
echo "MES:        http://127.0.0.1:$WEB_PORT/"
[ "$SIM" = 1 ] && echo "Simulátor:  http://127.0.0.1:$GUI_PORT/"
echo "Velín:      http://127.0.0.1:$WEB_PORT/linka"
echo "Report:     http://127.0.0.1:$WEB_PORT/report"
echo "Ukončenie:  ./stop.sh"
exit 0

# ==============================================================================
# END SECTION: 3
# ==============================================================================

# ==============================================================================
# ========================= END OF FILE ========================================
# ==============================================================================
