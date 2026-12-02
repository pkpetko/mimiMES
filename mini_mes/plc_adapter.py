# ==============================================================================
# FILENAME: plc_adapter.py
# VERSION: 1.03.00
# AUTHOR: Claude (pre Petra)
# DATE: 2026-11-14
# LAST_MODIFIED: 2026-11-14
# CHANGES: v1.03.00 - FEATURE: [S1] stavy PLC 4 = porucha (stroj stojí), 5 = nepodarok
# CHANGES: v1.02.00 - FEATURE: [S2][S3] handshake v2 – program (NC/operácia) a param
# CHANGES: v1.01.00 - FEATURE: [S3] clear_cmd() na zrušenie príkazu pri timeoute
# CHANGES: v1.00.00 - FEATURE: prvá verzia adaptéra na S7 handshake cez snap7
# DESCRIPTION:
#   Jediné miesto v MES, ktoré vie o PLC. Číta a zapisuje handshake jednej
#   stanice v dátovom bloku (DB) cez protokol S7 (knižnica python-snap7).
#   Zapisuje vždy len vlastné bajty (cmd, order_id, ack) — nikdy celý DB,
#   aby neprepísal status, ktorý píše PLC.
#   NEROBÍ: žiadnu logiku zákaziek (tá je v mes_core.py).
# USAGE:
#   from plc_adapter import StationPLC, Handshake
#   plc = StationPLC(station_cfg, Handshake.from_config(cfg["handshake"]))
#   plc.connect(); state = plc.read_state(); plc.write_start(42)
# ==============================================================================

import logging
import struct
from dataclasses import dataclass

import snap7

log = logging.getLogger("plc")

# ==============================================================================
# SECTION: 1 KONŠTANTY
# ==============================================================================

STATUS_IDLE = 0
STATUS_BUSY = 1
STATUS_DONE = 2
STATUS_ERROR = 3       # operácia skončila chybou (treba reset úlohy v MES)
STATUS_FAULT = 4       # porucha stroja – stojí, neprijíma príkazy (po odstránení pokračuje)
STATUS_SCRAP = 5       # operácia skončila nepodarkom – diel vyradený

STATUS_TEXT = {
    STATUS_IDLE: "idle",
    STATUS_BUSY: "busy",
    STATUS_DONE: "done",
    STATUS_ERROR: "error",
    STATUS_FAULT: "porucha",
    STATUS_SCRAP: "nepodarok",
}

CMD_NONE = 0
CMD_START = 1

# ==============================================================================
# END SECTION: 1
# ==============================================================================

# ==============================================================================
# SECTION: 2 LAYOUT HANDSHAKE
# ==============================================================================


@dataclass(frozen=True)
class Handshake:
    """Layout handshake v DB (offsety v bajtoch). Zdroj: config.yaml."""

    db_number: int
    size: int
    off_cmd: int
    off_order_id: int
    off_status: int
    off_ack: int
    off_program: int
    off_param: int

    @classmethod
    def from_config(cls, hs: dict) -> "Handshake":
        o = hs["offsets"]
        return cls(
            db_number=int(hs["db_number"]),
            size=int(hs["size"]),
            off_cmd=int(o["cmd"]),
            off_order_id=int(o["order_id"]),
            off_status=int(o["status"]),
            off_ack=int(o["ack"]),
            off_program=int(o["program"]),
            off_param=int(o["param"]),
        )

    def decode(self, raw: bytearray) -> dict:
        """Rozbalí surový obsah DB na slovník. INT je v S7 big-endian."""
        return {
            "cmd": raw[self.off_cmd],
            "order_id": struct.unpack_from(">h", raw, self.off_order_id)[0],
            "status": raw[self.off_status],
            "ack": raw[self.off_ack],
            "program": struct.unpack_from(">h", raw, self.off_program)[0],
            "param": struct.unpack_from(">h", raw, self.off_param)[0],
        }


# ==============================================================================
# END SECTION: 2
# ==============================================================================

# ==============================================================================
# SECTION: 3 ADAPTÉR STANICE
# ==============================================================================


class StationPLC:
    """Spojenie na PLC jednej stanice a operácie nad handshake."""

    def __init__(self, station: dict, hs: Handshake):
        self.id = station["id"]
        self.ip = station["ip"]
        self.port = int(station.get("port", 102))
        self.rack = int(station.get("rack", 0))
        self.slot = int(station.get("slot", 2))
        self.hs = hs
        self.client = snap7.Client()

    # --- spojenie --------------------------------------------------------------
    def connect(self) -> bool:
        """Pripojí sa, ak ešte nie je pripojený. Vráti True pri úspechu."""
        try:
            if self.client.get_connected():
                return True
        except Exception:
            pass
        try:
            self.client = snap7.Client()
            self.client.connect(self.ip, self.rack, self.slot, tcp_port=self.port)
            log.info("[%s] pripojené %s:%s", self.id, self.ip, self.port)
            return True
        except Exception as exc:
            log.debug("[%s] pripojenie zlyhalo: %s", self.id, exc)
            return False

    def disconnect(self) -> None:
        try:
            self.client.disconnect()
        except Exception:
            pass

    # --- čítanie / zápis -------------------------------------------------------
    def read_state(self) -> dict:
        """Prečíta celý handshake. Pri chybe vyhodí výnimku (volajúci rieši)."""
        raw = self.client.db_read(self.hs.db_number, 0, self.hs.size)
        return self.hs.decode(raw)

    def _write_byte(self, offset: int, value: int) -> None:
        self.client.db_write(self.hs.db_number, offset, bytearray([value & 0xFF]))

    def _write_int(self, offset: int, value: int) -> None:
        self.client.db_write(self.hs.db_number, offset, bytearray(struct.pack(">h", value)))

    def write_start(self, order_id: int, program: int = 0, param: int = 0) -> None:
        """Najprv údaje (zákazka, program, param), až potom príkaz štart."""
        self._write_int(self.hs.off_order_id, order_id)
        self._write_int(self.hs.off_program, program)
        self._write_int(self.hs.off_param, param)
        self._write_byte(self.hs.off_cmd, CMD_START)

    def clear_cmd(self) -> None:
        """Zruší príkaz bez potvrdenia (pri timeoute / stratenom kroku)."""
        self._write_byte(self.hs.off_cmd, CMD_NONE)

    def write_ack(self) -> None:
        """Potvrdí prevzatie výsledku a zruší príkaz."""
        self._write_byte(self.hs.off_cmd, CMD_NONE)
        self._write_byte(self.hs.off_ack, 1)


# ==============================================================================
# END SECTION: 3
# ==============================================================================

# ==============================================================================
# ========================= END OF FILE ========================================
# ==============================================================================
