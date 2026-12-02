#!/usr/bin/env python3
# ==============================================================================
# FILENAME: sim_plc.py
# VERSION: 1.06.00
# AUTHOR: Claude (pre Petra)
# DATE: 2026-11-14
# LAST_MODIFIED: 2026-11-14
# CHANGES: v1.06.00 - FEATURE: [S2] katalóg sa znovu načíta, keď sa zmení katalog.yaml alebo
# CHANGES:           katalog_upravy.yaml (editor variantov a časov v MES)
# CHANGES: v1.05.00 - FEATURE: [S1] núdzový stop (všetky stanice stoja ako pri poruche, po uvoľnení
# CHANGES:           dokončia operácie; ak bola zároveň porucha, platí jej režim)
# CHANGES: v1.04.00 - FEATURE: [S1] porucha ako prepínač (status 4, pauza operácie), po odstránení
# CHANGES:           podľa režimu dokončí / znova / nepodarok (status 5); jednorazový nepodarok;
# CHANGES:           náhodná chyba na kontrole = nepodarok; jednorazová "Porucha" zrušená
# CHANGES: v1.03.00 - FEATURE: [S1] time_factor stanice (násobok času z katalógu, 25–300 %),
# CHANGES:           set_params(time_factor, error_rate) nahrádza work_time_s v GUI
# CHANGES: v1.02.00 - FEATURE: [S1][S2] čas operácie podľa NC programu z katalógu; cyklus 0,02 s
# CHANGES:           (handshake v2: program, param) a zrýchlenie sim.time_scale
# CHANGES: v1.01.00 - FEATURE: [S1] zásahy inštruktora (porucha, reštart PLC, zaseknutie,
# CHANGES:           odpojenie, parametre), EventLog, snapshot() pre GUI
# CHANGES: v1.01.00 - FEATURE: [S2] webové GUI simulátora (sim_gui.py), prepínač --no-gui
# CHANGES: v1.00.00 - FEATURE: prvá verzia simulátora S7 PLC pre všetky stanice
# DESCRIPTION:
#   Simuluje PLC všetkých staníc z config.yaml. Každá stanica = samostatný
#   S7 server (snap7) na vlastnom porte s jedným DB s handshake.
#   Správanie stanice (strana PLC):
#     status=idle  a cmd=start  -> status=busy, začne "pracovať"
#     busy a uplynul čas programu -> status=done (alebo error podľa error_rate)
#       čas = katalóg[program] (montáž x param) x time_factor / time_scale;
#       neznámy program -> work_time_s stanice x time_factor
#     done/error  a ack=1        -> status=idle, ack=0
#   Zásahy inštruktora (cez GUI): porucha – prepínač (stroj stojí, po odstránení
#   dokončí / znova / nepodarok), nepodarok jednorazovo, reštart PLC (DB = 0),
#   zaseknutie (ignoruje štart), odpojenie (S7 server stop/start), čas, chybovosť.
#   NEROBÍ: žiadnu reálnu fyziku, senzory ani materiálové toky.
# USAGE:
#   python sim_plc.py [--config config.yaml] [--no-gui] [--verbose]
#   GUI: http://127.0.0.1:8001 (sekcia sim_gui v config.yaml)
#   Ukončenie: Ctrl+C
# EXIT CODES:
#   0 = ukončené používateľom, 1 = chyba pri štarte servera
# ==============================================================================

import argparse
import logging
import random
import struct
import sys
import threading
import time
from collections import deque
from pathlib import Path

import yaml
from snap7 import Server, SrvArea

from katalog import Katalog
from plc_adapter import (
    CMD_START,
    STATUS_BUSY,
    STATUS_DONE,
    STATUS_ERROR,
    STATUS_FAULT,
    STATUS_IDLE,
    STATUS_SCRAP,
    STATUS_TEXT,
    Handshake,
)

log = logging.getLogger("sim")

# ==============================================================================
# SECTION: 1 SIMULOVANÁ STANICA
# ==============================================================================

class EventLog:
    """Posledné udalosti strany PLC pre GUI (vláknovo bezpečné)."""

    def __init__(self, maxlen: int = 200):
        self._items = deque(maxlen=maxlen)
        self._lock = threading.Lock()

    def add(self, station: str, msg: str) -> None:
        with self._lock:
            self._items.appendleft({"time": time.strftime("%H:%M:%S"),
                                    "station": station, "msg": msg})

    def items(self) -> list:
        with self._lock:
            return list(self._items)


FAULT_MODES = {
    "finish": "dokončí operáciu",
    "restart": "operácia znova od začiatku",
    "scrap": "diel vyradený (nepodarok)",
}


class SimStation:
    """Jeden S7 server s DB handshake, logikou stanice a zásahmi inštruktora.

    Porucha je prepínač: zapnutá -> stroj zastaví (status 4, bežiaca operácia sa
    pozastaví), vypnutá -> podľa fault_mode operáciu dokončí, začne znova alebo
    ju ukončí nepodarkom (status 5)."""

    def __init__(self, station: dict, hs: Handshake, events: EventLog,
                 katalog=None, time_scale: float = 1.0):
        self.id = station["id"]
        self.name = station.get("name", self.id)
        self.port = int(station["port"])
        sim = station.get("sim", {})
        self.work_time_s = float(sim.get("work_time_s", 3.0))   # len pre neznámy program
        self.time_factor = float(sim.get("time_factor", 1.0))   # 1.0 = časy z katalógu
        self.katalog = katalog
        self.time_scale = float(time_scale)
        self.op_time_s = self.work_time_s    # reálne trvanie bežiacej operácie
        self.error_rate = float(sim.get("error_rate", 0.0))
        self.hs = hs
        self.db = bytearray(hs.size)   # zdieľaný buffer = obsah DB v "PLC"
        self.server = None
        self.busy_since = 0.0
        self.events = events
        self.lock = threading.Lock()   # sim slučka vs. zásahy z GUI
        # zásahy inštruktora
        self.can_scrap = self.id != "sklad"   # sklad nevyrába, nepodarok nedáva zmysel
        self.fault = False             # prepínač poruchy
        self.estop = False             # núdzový stop linky (všetky stanice naraz)
        self.pause_fault = False       # pozastavenie zahŕňalo poruchu (inak len núdzový stop)
        self.fault_mode = "finish"     # čo sa stane s operáciou po odstránení poruchy
        self.paused = None             # {"elapsed", "op_time"} operácia zastavená poruchou
        self.jammed = False            # ignoruje príkaz štart
        self.offline = False           # S7 server zastavený
        self.scrap_next = False        # jednorazovo: ďalšia operácia skončí nepodarkom

    # --- S7 server -------------------------------------------------------------
    def _start_server(self) -> None:
        # Po stop() sa vždy vytvorí nový server (čistý stav spojení).
        self.server = Server(log=False)
        self.server.register_area(SrvArea.DB, self.hs.db_number, self.db)
        self.server.start(tcp_port=self.port)

    def start(self) -> None:
        self._start_server()
        log.info("[%s] simulované PLC beží na porte %s", self.id, self.port)

    def stop(self) -> None:
        try:
            if self.server:
                self.server.stop()
        except Exception:
            pass

    # --- pomocné ---------------------------------------------------------------
    def _log(self, msg: str) -> None:
        self.events.add(self.name, msg)
        log.info("[%s] %s", self.id, msg)

    def _order(self) -> int:
        return struct.unpack_from(">h", self.db, self.hs.off_order_id)[0]

    def _int(self, offset: int) -> int:
        return struct.unpack_from(">h", self.db, offset)[0]

    def _op_time(self) -> float:
        """Reálne trvanie operácie: čas z katalógu podľa programu / zrýchlenie.
        Neznámy program -> work_time_s stanice (bez zrýchlenia). Oboje x time_factor."""
        program, param = self._int(self.hs.off_program), self._int(self.hs.off_param)
        t = self.katalog.program_time(program, param) if self.katalog else None
        if t is None:
            return self.work_time_s * self.time_factor
        return t * self.time_factor / self.time_scale

    def _set_status(self, value: int, note: str = "") -> None:
        self.db[self.hs.off_status] = value
        self._log(f"úloha {self._order()} -> {STATUS_TEXT[value]}" + (f" ({note})" if note else ""))

    # --- cyklus PLC ------------------------------------------------------------
    def step(self) -> None:
        """Jeden cyklus PLC (ako OB1)."""
        with self.lock:
            if self.offline:
                return
            now = time.monotonic()
            status = self.db[self.hs.off_status]

            if self.fault or self.estop:                     # porucha / núdzový stop: stroj stojí
                self.pause_fault = self.pause_fault or self.fault
                if status == STATUS_BUSY:
                    self.paused = {"elapsed": now - self.busy_since, "op_time": self.op_time_s}
                    self._set_status(STATUS_FAULT, "operácia pozastavená")
                elif status == STATUS_IDLE:
                    self._set_status(STATUS_FAULT, "stanica nepripravená")
                elif status in (STATUS_DONE, STATUS_ERROR, STATUS_SCRAP) and self.db[self.hs.off_ack] == 1:
                    self.db[self.hs.off_ack] = 0
                    self._set_status(STATUS_FAULT)
                return

            if status == STATUS_FAULT:                       # porucha / núdzový stop odstránený
                p, self.paused = self.paused, None
                mode = self.fault_mode if self.pause_fault else "finish"   # po N-STOP stroj dokončí
                self.pause_fault = False
                if p is None:
                    self._set_status(STATUS_IDLE, "porucha odstránená")
                elif mode == "finish":
                    self.busy_since, self.op_time_s = now - p["elapsed"], p["op_time"]
                    self._set_status(STATUS_BUSY, "porucha odstránená – dokončuje operáciu")
                elif mode == "restart":
                    self.busy_since, self.op_time_s = now, p["op_time"]
                    self._set_status(STATUS_BUSY, "porucha odstránená – operácia znova od začiatku")
                else:
                    self._set_status(STATUS_SCRAP, "porucha odstránená – diel vyradený")
                return

            if status == STATUS_IDLE and self.db[self.hs.off_cmd] == CMD_START:
                if self.jammed:
                    return
                self.op_time_s = self._op_time()
                self.busy_since = now
                self._set_status(STATUS_BUSY)
            elif status == STATUS_BUSY:
                if now - self.busy_since >= self.op_time_s:
                    if self.scrap_next:
                        self.scrap_next = False
                        self._set_status(STATUS_SCRAP, "nepodarok (zásah inštruktora)")
                    elif random.random() < self.error_rate:
                        # náhodná chyba: na kontrole = nepodarok, inde chyba operácie
                        self._set_status(STATUS_SCRAP if self.id == "kontrola" else STATUS_ERROR)
                    else:
                        self._set_status(STATUS_DONE)
            elif status in (STATUS_DONE, STATUS_ERROR, STATUS_SCRAP) and self.db[self.hs.off_ack] == 1:
                self.db[self.hs.off_ack] = 0
                self._set_status(STATUS_IDLE)

    # --- zásahy inštruktora (volá GUI) -----------------------------------------
    def set_fault(self, on: bool) -> None:
        """Prepínač poruchy. Samotný prechod stavu urobí najbližší cyklus step()."""
        with self.lock:
            if on == self.fault:
                return
            self.fault = on
            self._log("PORUCHA ZAPNUTÁ – stroj stojí" if on else
                      f"porucha vypnutá – {FAULT_MODES[self.fault_mode]}")

    def set_estop(self, on: bool) -> None:
        with self.lock:
            if on == self.estop:
                return
            self.estop = on
            self._log("NÚDZOVÝ STOP" if on else "núdzový stop uvoľnený – pokračuje")

    def set_fault_mode(self, mode: str) -> None:
        if mode not in FAULT_MODES:
            raise ValueError(f"Neznámy režim: {mode}")
        if mode == "scrap" and not self.can_scrap:
            raise ValueError(f"{self.name}: nepodarok tu nie je možný")
        with self.lock:
            self.fault_mode = mode
            self._log(f"po poruche: {FAULT_MODES[mode]}")

    def scrap(self) -> None:
        """Jednorazovo: bežiaca operácia skončí nepodarkom, inak ďalšia."""
        if not self.can_scrap:
            raise ValueError(f"{self.name}: nepodarok tu nie je možný")
        with self.lock:
            if self.db[self.hs.off_status] == STATUS_BUSY:
                self._set_status(STATUS_SCRAP, "nepodarok (zásah inštruktora)")
            else:
                self.scrap_next = True
                self._log("ďalšia operácia skončí nepodarkom")

    def reboot(self) -> None:
        """Reštart PLC: DB sa vynuluje (neretentívne dáta), rozpracovaná operácia sa stratí."""
        with self.lock:
            self.db[:] = bytes(len(self.db))   # na mieste, server drží ten istý buffer
            self.busy_since = 0.0
            self.paused = None
            self.scrap_next = False
            self._log("REŠTART PLC – DB vynulovaný")

    def set_jammed(self, on: bool) -> None:
        with self.lock:
            if on == self.jammed:
                return
            self.jammed = on
            self._log("ZASEKNUTÁ – ignoruje štart" if on else "zaseknutie odstránené")

    def set_offline(self, on: bool) -> None:
        with self.lock:
            if on == self.offline:
                return
            self.offline = on
        if on:
            self.stop()
            self._log("ODPOJENÁ – S7 server zastavený")
        else:
            self._start_server()
            self._log("pripojená – S7 server beží")

    def set_params(self, time_factor: float, error_rate: float) -> None:
        """time_factor: násobok času operácie (0,25–3,0), error_rate: 0–1."""
        with self.lock:
            self.time_factor = min(max(float(time_factor), 0.25), 3.0)
            self.error_rate = min(max(float(error_rate), 0.0), 1.0)
            self._log(f"čas operácie {self.time_factor:.0%} katalógu, chybovosť {self.error_rate:.0%}")

    def snapshot(self) -> dict:
        with self.lock:
            status = self.db[self.hs.off_status]
            progress = 0.0
            if status == STATUS_BUSY and not self.offline:
                progress = min((time.monotonic() - self.busy_since) / max(self.op_time_s, 1e-6), 1.0)
            elif status == STATUS_FAULT and self.paused:
                progress = min(self.paused["elapsed"] / max(self.paused["op_time"], 1e-6), 1.0)
            return {
                "id": self.id,
                "name": self.name,
                "port": self.port,
                "status": STATUS_TEXT.get(status, "?"),
                "status_code": status,
                "cmd": self.db[self.hs.off_cmd],
                "order_id": self._order(),
                "ack": self.db[self.hs.off_ack],
                "raw": self.db.hex(" "),
                "progress": progress,
                "fault": self.fault,
                "estop": self.estop,
                "fault_mode": self.fault_mode,
                "paused": self.paused is not None,
                "can_scrap": self.can_scrap,
                "jammed": self.jammed,
                "offline": self.offline,
                "scrap_next": self.scrap_next,
                "time_factor": self.time_factor,
                "error_rate": self.error_rate,
                "program": self._int(self.hs.off_program),
                "param": self._int(self.hs.off_param),
                "op_time_sim_s": self.op_time_s * self.time_scale,
            }

# ==============================================================================
# END SECTION: 1
# ==============================================================================

# ==============================================================================
# SECTION: 2 HLAVNÁ SLUČKA
# ==============================================================================

def _kat_stamp(kat_path: str) -> tuple:
    """Čas zmeny katalógu a súboru úprav (0 = neexistuje)."""
    out = []
    for p in (Path(kat_path), Katalog.overlay_path(kat_path)):
        try:
            out.append(p.stat().st_mtime)
        except OSError:
            out.append(0)
    return tuple(out)


def _sim_loop(stations: list, stop: threading.Event, cycle_s: float, kat_path: str = None) -> None:
    stamp = _kat_stamp(kat_path) if kat_path else None
    last_check = time.monotonic()
    while not stop.is_set():
        for st in stations:
            st.step()
        if kat_path and time.monotonic() - last_check > 1.0:   # zmena katalógu z editora MES
            last_check = time.monotonic()
            now = _kat_stamp(kat_path)
            if now != stamp:
                stamp = now
                try:
                    kat = Katalog.load(kat_path)
                    for st in stations:
                        st.katalog = kat
                    log.info("Katalóg znovu načítaný (zmena variantov/časov)")
                except Exception as exc:
                    log.warning("Katalóg sa nepodarilo načítať: %s", exc)
        time.sleep(cycle_s)


def run(config_path: str, gui: bool = True, cycle_s: float = 0.02) -> int:
    with open(config_path, encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    hs = Handshake.from_config(cfg["handshake"])
    events = EventLog()
    kat_path = cfg.get("mes", {}).get("katalog", "katalog.yaml")
    kat = Katalog.load(kat_path)
    scale = float(cfg.get("sim", {}).get("time_scale", 1.0))
    stations = [SimStation(st, hs, events, kat, scale) for st in cfg["stations"]]
    log.info("Zrýchlenie času: %gx", scale)

    try:
        for st in stations:
            st.start()
    except Exception as exc:
        log.error("Server sa nepodarilo spustiť: %s", exc)
        for st in stations:
            st.stop()
        return 1

    stop = threading.Event()
    loop = threading.Thread(target=_sim_loop, args=(stations, stop, cycle_s, kat_path),
                            name="sim", daemon=True)
    loop.start()
    log.info("Simulátor beží (%d staníc). Ctrl+C = koniec.", len(stations))
    try:
        if gui:
            import uvicorn
            from sim_gui import create_app
            gcfg = cfg.get("sim_gui", {})
            host = gcfg.get("host", "127.0.0.1")
            port = int(gcfg.get("port", 8001))
            log.info("GUI simulátora: http://%s:%s", host, port)
            uvicorn.run(create_app(stations, events), host=host, port=port,
                        log_level="warning")
        else:
            while True:
                time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        log.info("Ukončujem simulátor...")
        stop.set()
        loop.join(timeout=1)
        for st in stations:
            st.stop()
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Simulátor S7 PLC pre mini-MES")
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--no-gui", action="store_true", help="bez webového GUI")
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(name)s %(message)s",
        datefmt="%H:%M:%S",
    )
    return run(args.config, gui=not args.no_gui)


if __name__ == "__main__":
    sys.exit(main())

# ==============================================================================
# END SECTION: 2
# ==============================================================================

# ==============================================================================
# ========================= END OF FILE ========================================
# ==============================================================================
