#!/usr/bin/env bash
# ==============================================================================
# FILENAME: venv_lib.sh
# VERSION: 1.00.00
# AUTHOR: Claude (pre Petra)
# DATE: 2026-11-23
# LAST_MODIFIED: 2026-11-23
# CHANGES: v1.00.00 - FEATURE: spoločný venv z config.yaml (python.venv), vytvorenie ak chýba,
# CHANGES:           doinštalovanie balíkov z requirements.txt
# DESCRIPTION:
#   Pomocné funkcie pre install.sh, start.sh a report.sh (načítava sa cez "source").
#   venv_path    - cesta k venv z config.yaml (sekcia python, kľúč venv); ~ = $HOME,
#                  relatívna cesta je od priečinka mini-MES; predvolene ~/venv
#   venv_ensure  - ak na ceste nie je venv, vytvorí ho (python3 -m venv); ak chýbajú
#                  balíky mini-MES, nainštaluje requirements.txt (pip do spoločného venv)
#   Python na vytvorenie venv: premenná PYTHON (predvolene python3), min. 3.10.
#   NEROBÍ: nemaže ani neaktualizuje cudzie balíky v spoločnom venv.
# USAGE:
#   source "$(dirname "$0")/venv_lib.sh"; venv_ensure || exit 1; "$VENV_PY" web.py
# ==============================================================================

# ==============================================================================
# SECTION: 1 CESTA K VENV
# ==============================================================================

MES_DIR="${MES_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)}"

venv_path() {
    # python.venv z config.yaml bez PyYAML (systémový Python ho nemusí mať)
    local raw
    raw=$(awk '
        /^[^[:space:]#]/ { sec = $1 }
        sec == "python:" && $1 == "venv:" {
            sub(/^[^:]*:[[:space:]]*/, ""); sub(/[[:space:]]+#.*$/, "")
            gsub(/^["'\'']|["'\'']$/, ""); print; exit
        }' "$MES_DIR/config.yaml")
    [ -z "$raw" ] && raw="~/venv"
    case "$raw" in
        "~")   raw="$HOME" ;;
        "~/"*) raw="$HOME/${raw#\~/}" ;;
        /*)    ;;
        *)     raw="$MES_DIR/$raw" ;;
    esac
    printf '%s\n' "${raw%/}"
}

# ==============================================================================
# END SECTION: 1
# ==============================================================================

# ==============================================================================
# SECTION: 2 VYTVORENIE A BALÍKY
# ==============================================================================

venv_create() {
    local py="${PYTHON:-python3}"
    if ! command -v "$py" >/dev/null 2>&1; then
        echo "CHYBA: nenašiel som $py. Nainštaluj Python 3.10+ (napr. sudo apt install python3 python3-venv)." >&2
        return 1
    fi
    if ! "$py" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'; then
        echo "CHYBA: $("$py" --version 2>&1) je starý, treba Python 3.10+ (alebo PYTHON=python3.12 ./install.sh)." >&2
        return 1
    fi
    echo "Vytváram venv: $VENV  ($("$py" --version 2>&1))"
    mkdir -p "$(dirname "$VENV")" || return 1
    if ! "$py" -m venv "$VENV"; then
        echo "CHYBA: venv sa nepodarilo vytvoriť. Na Debian/Ubuntu: sudo apt install python3-venv" >&2
        return 1
    fi
}

venv_packages_ok() {
    "$VENV_PY" -c 'import snap7, fastapi, uvicorn, yaml' >/dev/null 2>&1
}

venv_install() {
    echo "Inštalujem balíky mini-MES do $VENV ..."
    "$VENV_PY" -m pip install --upgrade pip >/dev/null || return 1
    "$VENV_PY" -m pip install -r "$MES_DIR/requirements.txt" || {
        echo "CHYBA: inštalácia balíkov zlyhala (internet? proxy?)." >&2; return 1; }
}

venv_ensure() {
    # $1 = "force" -> balíky nainštalovať/aktualizovať aj keď už sú
    VENV="$(venv_path)"
    VENV_PY="$VENV/bin/python"
    if [ ! -x "$VENV_PY" ]; then
        if [ -e "$VENV" ] && [ -n "$(ls -A "$VENV" 2>/dev/null)" ]; then
            echo "CHYBA: $VENV existuje, ale nie je to venv (chýba bin/python). Oprav python.venv v config.yaml." >&2
            return 1
        fi
        venv_create || return 1
        venv_install || return 1
    elif [ "${1:-}" = "force" ] || ! venv_packages_ok; then
        venv_install || return 1
    fi
    export VENV VENV_PY
}

# ==============================================================================
# END SECTION: 2
# ==============================================================================

# ==============================================================================
# ========================= END OF FILE ========================================
# ==============================================================================
