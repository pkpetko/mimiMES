# ==============================================================================
# FILENAME: mes_core.py
# VERSION: 1.11.01
# AUTHOR: Claude (pre Petra)
# DATE: 2026-11-14
# LAST_MODIFIED: 2026-11-14
# CHANGES: v1.11.01 - FEATURE: [S4] pravidelný prepočet plánu počas výroby (mes.opt_refresh_s, sim. s)
# CHANGES: v1.11.00 - FEATURE: [S4] editor katalógu: varianty dosky/držiaka (pridať, upraviť, vyradiť,
# CHANGES:           zmazať nepoužitý), spoločné časy; uloženie do katalog_upravy.yaml + reload
# CHANGES: v1.11.00 - FEATURE: [S4] expedícia hotových výrobkov (všetky / po zákazke); inventúra aj počas
# CHANGES:           výroby (bez Stopu); zákazka s vyradeným variantom sa nedá zadať
# CHANGES: v1.10.00 - FEATURE: [S2] orders.seq (poradie z optimalizátora) + migrácia
# CHANGES: v1.10.00 - FEATURE: [S4] stratégia "opt": poradie zákaziek z optimalizátora (optimizer.py),
# CHANGES:           cieľ makespan / priority, vlákno prepočtu (automaticky pri zmene aj tlačidlom),
# CHANGES:           predikcia a porovnanie s FIFO a Prioritou (plan_view)
# CHANGES: v1.10.00 - FIX: [S4] _plan_parts zruší nezačaté výrobné úlohy, ktoré sú navyše (stav cancelled)
# CHANGES: v1.09.00 - FEATURE: [S4] sklad pri novej simulácii: auto (náhodne podľa seed) / manuál (počty
# CHANGES:           položiek); set_stock_pos() = ručná úprava pozície (inventúra) pri zastavenej výrobe
# CHANGES: v1.09.00 - FIX: [S4] velín: "v rade" len palety bez dôvodu blokovania
# CHANGES: v1.08.00 - FEATURE: [S2][S2B] log výroby: tabuľka prodlog + denný súbor logs/vyroba_RRRRMMDD.log
# CHANGES: v1.08.00 - FEATURE: [S3] záznam do logu: štart/koniec operácie, porucha, nereaguje, spojenie
# CHANGES: v1.08.00 - FEATURE: [S4] záznam riadenia, zákaziek, potreby, zmien stavu/dôvodu čakania úloh;
# CHANGES:           strážca "linka stojí" (alarm so zhrnutím príčin); polotovary v potrebe dielov;
# CHANGES:           sklad vo velíne s popisom pozícií; log_view() pre web a report
# CHANGES: v1.07.00 - FEATURE: [S2] orders.priority, stock.origin, jobs.for_order + migrácia starej DB
# CHANGES: v1.07.00 - FEATURE: [S4] neskoré priradenie dielov: diely spoločné podľa variantu, montáž
# CHANGES:           ich berie pri dispatchi; _plan_parts() = čistá potreba s re-peggingom
# CHANGES: v1.07.00 - FEATURE: [S4] priorita zákazky, stratégia fifo/priority, Auto/Manuál, Štart/Stop
# CHANGES: v1.06.00 - FEATURE: [S3] automatický rozbeh: porucha stroja (PLC 4) = čakanie, zaseknutie
# CHANGES:           = príkaz ostáva + príznak "nereaguje", stratený krok = operácia znova;
# CHANGES:           blokovanie stanice a release_station zrušené
# CHANGES: v1.06.00 - FEATURE: [S4] nepodarok (PLC 5) na ľubovoľnej stanici okrem skladu: náhradné
# CHANGES:           úlohy; pri montáži nový výrobok (doska + držiak + montáž)
# CHANGES: v1.05.01 - FIX: [S3] po timeoute štartu sa stanica zablokuje (žiadne ďalšie úlohy,
# CHANGES:           koniec kaskády chýb pri zaseknutej stanici); [S4] release_station()
# CHANGES:           uvoľní stanicu a resetuje úlohu, ktorá blokovanie spôsobila
# CHANGES: v1.05.00 - FEATURE: [S4] line_view() pre velín: semafory, aktivita, časovače, rad,
# CHANGES:           priebeh kus/zákazka/všetko (vážený plánom), odhad konca, úlohy s chybou
# CHANGES: v1.04.01 - FIX: [S4] poradie operácií podľa zákazky (náhrada po nepodarku nejde na koniec)
# CHANGES: v1.04.01 - FIX: [S4] _blocker() bez vedľajších účinkov + _refresh_waiting(): dôvod čakania
# CHANGES:           aj pred obsadenou stanicou (presnejšia štatistika čakania v reporte)
# CHANGES: v1.04.00 - FEATURE: [S2] tabuľka events (história stavov úloh pre report)
# CHANGES: v1.04.00 - FEATURE: [S4] _ev() záznam zmien stavu/poznámky úloh, reset_all(seed)
# CHANGES:           (nová simulácia cez slučku MES), meta time_scale, seed v snapshote
# CHANGES: v1.03.02 - FIX: [S4] zásobník: kontrola potrebného počtu kusov (opakované voliteľné diely)
# CHANGES: v1.03.01 - FIX: [S4] obnova po páde MES vráti diely prerušenej montáže do zásobníkov
# CHANGES: v1.03.01 - FIX: [S4] snapshot: po uplynutí dopravy úloha "v rade: <stanica>"
# CHANGES: v1.03.00 - REFACTOR: [S2] nový dátový model – zákazky/kusy/úlohy/operácie, sklad
# CHANGES:           (48 pozícií, rezervácie), zásobníky, meta (t0, seed)
# CHANGES: v1.03.00 - FEATURE: [S3] stanica berie operácie od engine (program, param)
# CHANGES: v1.03.00 - FEATURE: [S4] plánovanie podľa katalógu: diel zo skladu alebo výroba,
# CHANGES:           montáž až keď sú diely, doprava, palety, nepodarok -> nová doska,
# CHANGES:           náhodný počiatočný stav (seed), doplnenie zásobníkov/polotovarov,
# CHANGES:           reset_job (nahrádza reset_order)
# CHANGES: v1.01.00 - FEATURE: [S2][S4] reset chybnej zákazky (reset_order)
# CHANGES: v1.01.00 - FIX: [S2] kroky 'running' z prerušeného behu -> 'error' pri štarte
# CHANGES: v1.01.00 - FIX: [S3] timeout v STARTING (PLC nereaguje na štart) -> krok error
# CHANGES: v1.01.00 - FIX: [S3] stratený krok v BUSY (PLC idle > N s, napr. reštart PLC) -> krok error
# CHANGES: v1.00.00 - FEATURE: prvá verzia jadra MES (zákazky, trasy, stavový automat)
# DESCRIPTION:
#   Jadro mini-MES:
#     - Database: zákazky, kusy, úlohy, operácie, sklad, zásobníky v SQLite
#     - StationController: stavový automat jednej stanice nad handshake
#         IDLE -> STARTING -> BUSY -> FINISHING -> IDLE   (+ OFFLINE)
#     - MesEngine: plánovanie a dispečing + cyklus staníc v samostatnom vlákne
#   Zákazka "N x D2-H4-T-P" -> N kusov. Doska/držiak sa zoberie zo skladu,
#   ak tam je, inak vznikne výrobná úloha (sklad -> stroj [-> kontrola] -> sklad).
#   Montážna úloha (sklad -> sklad -> montáž -> sklad) čaká na diely,
#   zásobníky a palety. Stanica dostane pripravenú operáciu najstaršej zákazky.
#   Robustnosť: po poruche, zaseknutí aj reštarte PLC sa stanica rozbehne sama;
#   nepodarok -> náhradné úlohy; obnova po páde MES; reset chybnej úlohy.
#   Report (Gantt, vyťaženie, čakanie) generuje report.py z tejto databázy.
#   Log výroby: každá udalosť ide do tabuľky prodlog a do súboru logs/vyroba_RRRRMMDD.log;
#   strážca vyhlási ALARM, keď výroba beží, sú otvorené úlohy a nič sa nehýbe.
#   NEROBÍ: prihlasovanie, optimalizáciu poradia.
# USAGE:
#   from mes_core import MesEngine, load_config
#   eng = MesEngine(load_config("config.yaml")); eng.start()
#   eng.create_order("D2-H4-T-P", 3); eng.reset_job(7); eng.snapshot(); eng.reset_all(42)
# ==============================================================================

import logging
import random
import sqlite3
import threading
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import yaml

from katalog import (PROG_ASSEMBLY, PROG_INSPECT, PROG_RETRIEVE, PROG_STORE, Katalog, fmt_time,
                     parse_time)
from optimizer import OBJECTIVES, capture, optimize

from plc_adapter import (
    STATUS_BUSY,
    STATUS_DONE,
    STATUS_ERROR,
    STATUS_FAULT,
    STATUS_IDLE,
    STATUS_SCRAP,
    STATUS_TEXT,
    Handshake,
    StationPLC,
)

log = logging.getLogger("mes")

# ==============================================================================
# SECTION: 1 KONFIGURÁCIA A POMOCNÉ FUNKCIE
# ==============================================================================

# Stavy riadiaceho automatu stanice (strana MES)
ST_OFFLINE = "OFFLINE"
ST_IDLE = "IDLE"
ST_STARTING = "STARTING"    # poslaný štart, čakáme na busy
ST_BUSY = "BUSY"
ST_FINISHING = "FINISHING"  # poslaný ack, čakáme na idle

MAX_ORDER_ID = 32767        # číslo úlohy ide do PLC ako S7 INT (16 bit so znamienkom)


def load_config(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


# ==============================================================================
# END SECTION: 1
# ==============================================================================

# ==============================================================================
# SECTION: 2 DATABÁZA ZÁKAZIEK
# ==============================================================================

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS orders (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    code        TEXT NOT NULL,          -- kód výrobku, napr. D2-H4-T-P
    qty         INTEGER NOT NULL,
    status      TEXT NOT NULL,          -- open / done
    t_created   REAL NOT NULL,          -- reálny čas (time.time)
    t_finished  REAL,
    priority    INTEGER NOT NULL DEFAULT 3,  -- 1 = najvyššia ... 5 = najnižšia
    seq         INTEGER                 -- poradie z optimalizátora (stratégia opt)
);
CREATE TABLE IF NOT EXISTS units (           -- jeden kus výrobku
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id    INTEGER NOT NULL,
    code        TEXT NOT NULL,
    status      TEXT NOT NULL,          -- waiting / assembling / done
    src0        TEXT,                   -- doska: sklad / výroba
    src1        TEXT,                   -- držiak: sklad / výroba
    t_created   REAL NOT NULL,
    t_finished  REAL
);
CREATE TABLE IF NOT EXISTS stock (           -- sklad, 1 pozícia = 1 paleta = 1 kus
    pos         INTEGER PRIMARY KEY,
    item        TEXT,                   -- blank0 / blank1 / part0:D2 / part1:H4 / product:<kód>
    unit_id     INTEGER,                -- rezervované pre kus výrobku (držiak pred montážou, výrobok)
    job_id      INTEGER,                -- zámok: prebieha operácia skladu na tejto pozícii
    origin      TEXT                    -- init = počiatočný sklad, vyroba = vyrobené počas behu
);
CREATE TABLE IF NOT EXISTS magazines (       -- zásobníky pri montáži
    part        TEXT PRIMARY KEY,
    qty         INTEGER NOT NULL,
    capacity    INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS jobs (            -- výrobná úloha = sekvencia operácií
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    unit_id     INTEGER NOT NULL,       -- 0 = výroba dielu na sklad (neskoré priradenie)
    kind        TEXT NOT NULL,          -- part0 / part1 / assembly
    variant     INTEGER,
    status      TEXT NOT NULL,          -- waiting / transport / running / done / error / scrapped /
                                        -- cancelled (diel navyše, zrušený pri prepočte potreby)
    step        INTEGER NOT NULL DEFAULT 0,
    pallets     INTEGER NOT NULL DEFAULT 0,
    t_ready     REAL NOT NULL DEFAULT 0,
    t_created   REAL NOT NULL,
    t_start     REAL,
    t_finished  REAL,
    note        TEXT,
    for_order   INTEGER                 -- diel: pre potrebu ktorej zákazky (poradie dispečingu)
);
CREATE TABLE IF NOT EXISTS ops (             -- operácia úlohy na stanici
    job_id      INTEGER NOT NULL,
    idx         INTEGER NOT NULL,
    station     TEXT NOT NULL,
    program     INTEGER NOT NULL,
    arg         TEXT,                   -- čo vyskladniť / naskladniť
    param       INTEGER,                -- pozícia skladu / počet montáží (pri dispatch)
    status      TEXT NOT NULL,          -- waiting / running / done / error
    t_start     REAL,
    t_finished  REAL,
    PRIMARY KEY (job_id, idx)
);
CREATE TABLE IF NOT EXISTS prodlog (         -- log výroby (aj v súbore logs/vyroba_*.log)
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    t           REAL NOT NULL,          -- reálny čas
    level       TEXT NOT NULL,          -- INFO / VAROVANIE / ALARM
    src         TEXT,                   -- stanica / mes / zakazka
    msg         TEXT NOT NULL,
    order_id    INTEGER,
    job_id      INTEGER
);
CREATE TABLE IF NOT EXISTS events (          -- história stavov úloh (pre report)
    t           REAL NOT NULL,          -- reálny čas zmeny
    job_id      INTEGER NOT NULL,
    status      TEXT NOT NULL,
    note        TEXT,
    t_ready     REAL                    -- koniec dopravy (pri status transport)
);
"""


class Database:
    """Tenký obal nad SQLite. Logiku drží MesEngine pod zámkom `lock`."""

    def __init__(self, path: str):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.lock = threading.RLock()
        with self.lock:
            self.conn.executescript(SCHEMA)
            self._migrate()
            self.conn.commit()

    def _migrate(self) -> None:
        """Doplní stĺpce pridané v novších verziách do existujúcej databázy."""
        add = {"orders": [("priority", "INTEGER NOT NULL DEFAULT 3"), ("seq", "INTEGER")],
               "stock": [("origin", "TEXT")],
               "jobs": [("for_order", "INTEGER")]}
        for table, cols in add.items():
            have = {r["name"] for r in self.conn.execute(f"PRAGMA table_info({table})")}
            for name, decl in cols:
                if name not in have:
                    self.conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {decl}")

    def q(self, sql: str, args=()) -> list:
        return self.conn.execute(sql, args).fetchall()

    def one(self, sql: str, args=()):
        return self.conn.execute(sql, args).fetchone()

    def x(self, sql: str, args=()):
        return self.conn.execute(sql, args)

    def commit(self) -> None:
        self.conn.commit()

    def meta_get(self, key: str, default=None):
        row = self.one("SELECT value FROM meta WHERE key=?", (key,))
        return row["value"] if row else default

    def meta_set(self, key: str, value) -> None:
        self.x("INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)", (key, str(value)))

# ==============================================================================
# END SECTION: 2
# ==============================================================================

# ==============================================================================
# SECTION: 2B LOG VÝROBY
# ==============================================================================

LOG_LEVELS = ("INFO", "VAROVANIE", "ALARM")


def fmt_sim(sec) -> str:
    """Sim. sekundy -> h:mm:ss."""
    if sec is None:
        return "-"
    sec = max(int(sec), 0)
    return f"{sec // 3600}:{sec // 60 % 60:02d}:{sec % 60:02d}"


class ProdLog:
    """Log výroby: riadok do tabuľky prodlog (UI, report) a do denného textového
    súboru logs/vyroba_RRRRMMDD.log (ostáva aj po novej simulácii a reštarte).
    Zápis do DB necommituje – commit robí volajúci alebo slučka MES."""

    def __init__(self, db: Database, log_dir: str):
        self.db = db
        self.dir = Path(log_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self._fh = None
        self._day = None

    def path_for(self, day: str) -> Path:
        return self.dir / f"vyroba_{day}.log"

    def _file(self, t: float):
        day = datetime.fromtimestamp(t).strftime("%Y%m%d")
        if day != self._day:
            if self._fh:
                self._fh.close()
            self._fh = open(self.path_for(day), "a", encoding="utf-8")
            self._day = day
        return self._fh

    def write(self, t: float, sim_s, level: str, src: str, msg: str,
              order_id: int = None, job_id: int = None) -> None:
        with self.db.lock:
            self.db.x("INSERT INTO prodlog(t, level, src, msg, order_id, job_id) "
                      "VALUES (?, ?, ?, ?, ?, ?)", (t, level, src, msg, order_id, job_id))
            fh = self._file(t)
            fh.write(f"{datetime.fromtimestamp(t):%Y-%m-%d %H:%M:%S} | sim {fmt_sim(sim_s):>8} | "
                     f"{level:<9} | {src or '-':<10} | {msg}\n")
            fh.flush()

    def close(self) -> None:
        if self._fh:
            self._fh.close()
            self._fh = None

# ==============================================================================
# END SECTION: 2B
# ==============================================================================

# ==============================================================================
# SECTION: 3 STAVOVÝ AUTOMAT STANICE
# ==============================================================================

class StationController:
    """Riadi jednu stanicu cez handshake. Volá sa periodicky z MesEngine.
    Operácie berie od engine (next_op) a výsledok mu vracia (op_finished).

    Automatický rozbeh (bez zásahu v MES):
      - porucha stroja (PLC status 4): operácia čaká, po odstránení PLC pokračuje
      - zaseknutie (PLC nereaguje na štart): príkaz ostáva, stanica je označená
        "nereaguje"; keď PLC ožije, operácia sa rozbehne
      - stratený krok (napr. reštart PLC): operácia sa pošle znova od začiatku"""

    def __init__(self, station: dict, hs: Handshake, engine,
                 start_timeout_s: float = 10.0, lost_timeout_s: float = 5.0):
        self.id = station["id"]
        self.name = station.get("name", self.id)
        self.plc = StationPLC(station, hs)
        self.engine = engine
        self.start_timeout_s = start_timeout_s  # po tomto čase bez reakcie = "nereaguje"
        self.lost_timeout_s = lost_timeout_s    # max. trvanie idle v stave BUSY
        self.state = ST_OFFLINE
        self.plc_status = None
        self.current = None          # (job_id, idx, program, param) práve bežiaca operácia
        self.started_at = 0.0        # monotonic čas odoslania štartu
        self.idle_since = None       # monotonic čas, odkedy PLC hlási idle v BUSY
        self.no_response = False     # PLC nereaguje na štart (zaseknutá stanica)
        self._was_fault = False      # pre záznam začiatku/konca poruchy do logu
        self._ever_online = False

    def _jlog(self, level: str, msg: str, job_id: int = None) -> None:
        self.engine.jlog(level, self.id, msg, job_id=job_id)

    @property
    def fault(self) -> bool:
        return self.plc_status == STATUS_FAULT

    def tick(self) -> None:
        if not self.plc.connect():
            self._go_offline("PLC nedostupné – spojenie stratené")
            return
        try:
            hs = self.plc.read_state()
        except Exception as exc:
            log.warning("[%s] čítanie zlyhalo: %s", self.id, exc)
            self.plc.disconnect()
            self._go_offline(f"čítanie z PLC zlyhalo ({exc})")
            return
        self.plc_status = hs["status"]
        st = hs["status"]
        now = time.monotonic()
        if self.fault != self._was_fault:
            self._was_fault = self.fault
            if self.fault:
                self._jlog("VAROVANIE", "PORUCHA stroja (PLC hlási poruchu)"
                           + (", operácia stojí" if self.current else ""),
                           self.current[0] if self.current else None)
            else:
                self._jlog("INFO", "porucha odstránená")

        if self.state == ST_OFFLINE:
            # Po (znovu)pripojení: ak bola operácia rozbehnutá, pokračujeme v nej.
            # Ak PLC medzitým reštartovalo (hlási idle), zachytí to kontrola
            # strateného kroku v stave BUSY.
            self._jlog("INFO", "PLC pripojené" if not self._ever_online else "spojenie s PLC obnovené")
            self._ever_online = True
            self.state = ST_BUSY if self.current else ST_IDLE
            self.idle_since = None

        if self.state == ST_IDLE:
            self._on_idle(hs)
        elif self.state == ST_STARTING:
            if st == STATUS_BUSY:
                if self.no_response:
                    log.info("[%s] stanica opäť reaguje", self.id)
                    self._jlog("INFO", "stanica opäť reaguje, operácia beží", self.current[0])
                self.no_response = False
                self.state = ST_BUSY
                self.idle_since = None
            elif st in (STATUS_DONE, STATUS_ERROR, STATUS_SCRAP):
                self._finish(st)
            elif st == STATUS_FAULT:
                self.started_at = now                  # porucha: čakáme bez timeoutu
            elif hs["cmd"] == 0:
                self._resend("príkaz sa v PLC stratil")  # napr. reštart PLC pred štartom
            elif now - self.started_at > self.start_timeout_s and not self.no_response:
                self.no_response = True
                log.warning("[%s] PLC nereaguje na štart – čakám, kým sa stanica uvoľní", self.id)
                self._jlog("VAROVANIE", f"PLC nereaguje na štart ({self.start_timeout_s:g} s) – "
                           "stanica zaseknutá, čakám", self.current[0] if self.current else None)
        elif self.state == ST_BUSY:
            if st in (STATUS_DONE, STATUS_ERROR, STATUS_SCRAP):
                self._finish(st)
            elif st == STATUS_IDLE:
                if self.idle_since is None:
                    self.idle_since = now
                elif now - self.idle_since > self.lost_timeout_s:
                    self._resend("stratený krok – operácia znova od začiatku")
            else:                                      # busy alebo porucha
                self.idle_since = None
        elif self.state == ST_FINISHING:
            if st == STATUS_IDLE:
                self.state = ST_IDLE

    def _go_offline(self, msg: str) -> None:
        if self.state != ST_OFFLINE and self._ever_online:
            self._jlog("VAROVANIE", msg, self.current[0] if self.current else None)
        self.state = ST_OFFLINE

    def _on_idle(self, hs: dict) -> None:
        if hs["status"] in (STATUS_DONE, STATUS_ERROR, STATUS_SCRAP):
            # Zvyšok z minulého behu bez operácie v MES -> len potvrdiť.
            self.plc.write_ack()
            self.state = ST_FINISHING
            return
        if hs["status"] != STATUS_IDLE:                # porucha -> nič neposielať
            return
        op = self.engine.next_op(self.id)
        if op is None:
            return
        job_id, idx, program, param = op
        self.current = op
        try:
            self.plc.write_start(job_id, program, param)
        except Exception as exc:
            log.warning("[%s] zápis štartu zlyhal: %s", self.id, exc)
            self.engine.op_finished(job_id, idx, ok=False, reason="zápis do PLC zlyhal")
            self.current = None
            self.plc.disconnect()
            self._go_offline(f"zápis štartu do PLC zlyhal ({exc})")
            return
        self.started_at = time.monotonic()
        self.state = ST_STARTING
        log.info("[%s] štart úlohy %s op %s (program %s, param %s)",
                 self.id, job_id, idx, program, param)
        self._jlog("INFO", f"štart: {self.engine.op_text(job_id, idx)}", job_id)

    def _resend(self, reason: str) -> None:
        """Pošle bežiacu operáciu do PLC znova (od začiatku)."""
        if not self.current:
            self.state = ST_IDLE
            return
        job_id, idx, program, param = self.current
        log.warning("[%s] úloha %s op %s: %s", self.id, job_id, idx, reason)
        self._jlog("VAROVANIE", f"{reason}: {self.engine.op_text(job_id, idx)}", job_id)
        try:
            self.plc.clear_cmd()
            self.plc.write_start(job_id, program, param)
        except Exception as exc:
            log.warning("[%s] opakovaný štart zlyhal: %s", self.id, exc)
            self.plc.disconnect()
            self._go_offline(f"opakovaný štart zlyhal ({exc})")
            return
        self.started_at = time.monotonic()
        self.idle_since = None
        self.state = ST_STARTING

    def _finish(self, plc_status: int) -> None:
        ok = plc_status == STATUS_DONE
        scrap = plc_status == STATUS_SCRAP
        if self.current:
            job_id, idx = self.current[0], self.current[1]
            reason = None if ok else ("nepodarok" if scrap else f"stanica {self.name} hlási chybu")
            text = self.engine.op_text(job_id, idx)
            self.engine.op_finished(job_id, idx, ok=ok, reason=reason, scrap=scrap)
            if ok:
                self._jlog("INFO", f"hotovo: {text}", job_id)
            else:
                self._jlog("VAROVANIE", f"{'NEPODAROK' if scrap else 'CHYBA'}: {text}", job_id)
            log.info("[%s] úloha %s op %s -> %s", self.id, job_id, idx,
                     "OK" if ok else ("NEPODAROK" if scrap else "CHYBA"))
        self.current = None
        self.no_response = False
        self.plc.write_ack()
        self.state = ST_FINISHING

    def info(self) -> dict:
        cur = self.current
        return {
            "id": self.id,
            "name": self.name,
            "state": self.state,
            "plc_status": STATUS_TEXT.get(self.plc_status, "-"),
            "job_id": cur[0] if cur else None,
            "program": cur[2] if cur else None,
            "param": cur[3] if cur else None,
            "fault": self.fault,
            "no_response": self.no_response,
        }

# ==============================================================================
# END SECTION: 3
# ==============================================================================

# ==============================================================================
# SECTION: 4 MES ENGINE
# ==============================================================================

REQUIRED_STATIONS = ("sklad", "frezovacka", "sustruh", "kontrola", "montaz")
ACTIVE_JOB = ("waiting", "transport", "running", "error")


class MesEngine:
    """Plánovanie a dispečing výroby + cyklus staníc v samostatnom vlákne.

    Zákazka "N x kód" -> N kusov (units). Každý kus potrebuje dosku a držiak:
    zo skladu (rezervácia), alebo vznikne výrobná úloha. Montážna úloha čaká,
    kým sú oba diely na sklade, zásobníky nie sú prázdne a je voľná paleta.
    Všetky časy v DB sú reálne (time.time); sim. čas = (t - t0) * time_scale.
    """

    def __init__(self, cfg: dict):
        self.cfg = cfg
        mcfg = cfg["mes"]
        self.kat_path = mcfg.get("katalog", "katalog.yaml")
        self.kat = Katalog.load(self.kat_path)
        self.scale = float(cfg.get("sim", {}).get("time_scale", 1.0))
        self.transport_real = self.kat.transport_s / self.scale
        self.db = Database(mcfg["db_path"])
        hs = Handshake.from_config(cfg["handshake"])
        start_to = float(mcfg.get("start_timeout_s", 10.0))
        lost_to = float(mcfg.get("step_lost_timeout_s", 5.0))
        self.stations = [StationController(st, hs, self, start_to, lost_to)
                         for st in cfg["stations"]]
        missing = set(REQUIRED_STATIONS) - {s.id for s in self.stations}
        if missing:
            raise ValueError(f"V config.yaml chýbajú stanice: {sorted(missing)}")
        self.poll_s = float(mcfg.get("poll_interval_s", 0.1))
        self.default_mode = mcfg.get("mode", "auto")            # auto / manual
        self.default_strategy = mcfg.get("strategy", "fifo")    # fifo / priority
        self._last_ev = {}               # job_id -> (status, note) posledná zapísaná udalosť
        self._last_reason = {}           # job_id -> posledný dôvod čakania zapísaný do logu
        self.journal = ProdLog(self.db, mcfg.get("log_dir", "logs"))
        self.stall_s = float(mcfg.get("stall_alarm_s", 60))   # sim. s bez pohybu -> ALARM
        self.opt_budget_s = float(mcfg.get("opt_budget_s", 1.5))  # čas hľadania poradia (reálne s)
        self.opt_refresh_s = float(mcfg.get("opt_refresh_s", 600))  # pravidelný prepočet (sim. s, 0 = nie)
        self.opt_result = None           # posledný výsledok optimalizátora (predikcia, porovnanie)
        self.opt_busy = False
        self._opt_req = threading.Event()
        self._opt_reason = ""
        self._opt_thread = None
        self._quiet_since = None         # reálny čas, odkedy sa linka nehýbe
        self.alarm = None                # aktívny alarm "linka stojí"
        self._reset_req = None           # (seed, položky) požadovaného resetu (vykoná slučka MES)
        self._reset_done = threading.Event()
        with self.db.lock:
            if self.db.meta_get("t0") is None:
                self._init_state(int(mcfg.get("seed", 0)))
            self.t0 = float(self.db.meta_get("t0"))
            self.db.meta_set("time_scale", self.scale)
            self.mode = self.db.meta_get("mode", self.default_mode)
            self.strategy = self.db.meta_get("strategy", self.default_strategy)
            self.objective = self.db.meta_get("objective", mcfg.get("objective", "makespan"))
            self.running = self.db.meta_get("running", "0") == "1"
            self._recover_interrupted()
            self._plan_parts(time.time())
            self.jlog("INFO", "mes", f"MES spustený (seed {self.db.meta_get('seed')}, zrýchlenie "
                      f"{self.scale:g}x, režim {self.mode}, stratégia {self.strategy}, výroba "
                      f"{'beží' if self.running else 'zastavená'})")
            self.db.commit()
        self._stop = threading.Event()
        self._thread = None

    # --- inicializácia -----------------------------------------------------------
    def _init_state(self, seed: int, items: list = None) -> None:
        """Nová databáza, plné zásobníky. Sklad: items = None -> náhodne podľa seed (auto),
        inak zadané položky na pozície 1, 2, 3 ... (manuál)."""
        rng = random.Random(seed)
        n = self.kat.stock_positions
        if items is None:
            items = ["blank0"] * rng.randint(6, 12) + ["blank1"] * rng.randint(6, 12)
            items += [f"part0:D{rng.choice(self.kat.variants('part0', True))}"
                      for _ in range(rng.randint(1, 4))]
            items += [f"part1:H{rng.choice(self.kat.variants('part1', True))}"
                      for _ in range(rng.randint(1, 5))]
            positions = rng.sample(range(1, n + 1), len(items))
            self.db.meta_set("stock_mode", "auto")
        else:
            positions = list(range(1, len(items) + 1))
            self.db.meta_set("stock_mode", "manual")
        self.db.x("DELETE FROM stock")
        self.db.conn.executemany("INSERT INTO stock(pos) VALUES (?)", [(p,) for p in range(1, n + 1)])
        self.db.conn.executemany("UPDATE stock SET item=?, origin='init' WHERE pos=?",
                                 list(zip(items, positions)))
        self.db.x("DELETE FROM magazines")
        for part, cap in self.kat.magazine_capacity.items():
            self.db.x("INSERT INTO magazines(part, qty, capacity) VALUES (?, ?, ?)", (part, cap, cap))
        self.db.meta_set("t0", time.time())
        self.db.meta_set("seed", seed)
        log.info("Nový stav: seed %s, sklad %d/%d obsadených", seed, len(items), n)

    def _recover_interrupted(self) -> None:
        """Operácie 'running' z minulého behu MES nemajú vlastníka -> error."""
        rows = self.db.q("SELECT o.job_id, o.program, j.unit_id FROM ops o "
                         "JOIN jobs j ON j.id = o.job_id WHERE o.status='running'")
        jobs = [r["job_id"] for r in rows]
        if not jobs:
            return
        now = time.time()
        for r in rows:
            if r["program"] == PROG_ASSEMBLY:   # diely sa nespotrebovali (ako v _op_failed)
                for part in self._options(r["unit_id"]):
                    self.db.x("UPDATE magazines SET qty=MIN(qty+1, capacity) WHERE part=?", (part,))
        self.db.x("UPDATE ops SET status='error', t_finished=? WHERE status='running'", (now,))
        for jid in jobs:
            self.db.x("UPDATE jobs SET status='error', note='prerušené (reštart MES)' WHERE id=?", (jid,))
            self.db.x("UPDATE stock SET job_id=NULL WHERE job_id=?", (jid,))
            self._ev(jid)
        log.warning("Obnova po prerušení: úlohy %s označené ako chybné", jobs)
        self.jlog("VAROVANIE", "mes", f"obnova po reštarte MES: rozbehnuté úlohy {jobs} sú chybné "
                  "(treba Reset)")

    # --- životný cyklus -----------------------------------------------------------
    def start(self) -> None:
        self._thread = threading.Thread(target=self._loop, name="mes", daemon=True)
        self._thread.start()
        self._opt_thread = threading.Thread(target=self._opt_loop, name="opt", daemon=True)
        self._opt_thread.start()
        self.request_plan("štart MES")
        log.info("MES engine beží (%d staníc, zrýchlenie %gx)", len(self.stations), self.scale)

    def stop(self) -> None:
        self._stop.set()
        self._opt_req.set()
        if self._thread:
            self._thread.join(timeout=2)
        for st in self.stations:
            st.plc.disconnect()
        self.journal.close()

    def _loop(self) -> None:
        cycle = 0
        while not self._stop.is_set():
            cycle += 1
            if self._reset_req is not None:       # reset sa robí tu, medzi cyklami staníc
                (seed, items), self._reset_req = self._reset_req, None
                try:
                    self._do_reset(seed, items)
                finally:
                    self._reset_done.set()
            for st in self.stations:
                try:
                    st.tick()
                except Exception as exc:
                    log.exception("[%s] neočakávaná chyba: %s", st.id, exc)
            if cycle % 5 == 0:                    # dôvody čakania pred obsadenými stanicami
                try:
                    self._refresh_waiting()
                    self._check_stall()
                except Exception as exc:
                    log.exception("refresh čakania / strážca: %s", exc)
            with self.db.lock:                    # zápisy logu zo staníc
                self.db.commit()
            time.sleep(self.poll_s)

    def sim(self, t) -> float:
        """Reálny čas -> simulované sekundy od začiatku (t0)."""
        return None if t is None else (t - self.t0) * self.scale

    def reset_all(self, seed: int, counts: dict = None) -> None:
        """Nová simulácia: zmaže zákazky, úlohy, históriu a naplní sklad – náhodne podľa
        seed (counts = None), alebo ručne zadanými počtami {položka: ks}."""
        seed = int(seed)
        items = None
        if counts is not None:
            items = []
            for item, cnt in counts.items():
                cnt = int(cnt)
                if cnt < 0:
                    raise ValueError(f"Záporný počet: {item}")
                items += [self.stock_item(item)] * cnt
            if len(items) > self.kat.stock_positions:
                raise ValueError(f"Sklad má {self.kat.stock_positions} pozícií, zadané {len(items)} ks")
        if self._thread and self._thread.is_alive():
            self._reset_done.clear()
            self._reset_req = (seed, items)
            if not self._reset_done.wait(5):
                raise ValueError("Reset sa nepodaril – MES neodpovedá")
        else:
            self._do_reset(seed, items)

    def stock_item(self, item: str) -> str:
        """Overí a normalizuje položku skladu: blank0, blank1, part0:D<v>, part1:H<v>, product:<kód>."""
        item = (item or "").strip()
        if item in ("blank0", "blank1"):
            return item
        kind, _, val = item.partition(":")
        val = val.strip().upper()
        if kind == "part0" and val[:1] == "D" and val[1:].isdigit() \
                and int(val[1:]) in self.kat.var["part0"]:
            return f"part0:D{int(val[1:])}"
        if kind == "part1" and val[:1] == "H" and val[1:].isdigit() \
                and int(val[1:]) in self.kat.var["part1"]:
            return f"part1:H{int(val[1:])}"
        if kind == "product":
            return f"product:{self.kat.parse_code(val).code}"
        raise ValueError(f"Neznáma položka skladu: {item!r}")

    def set_stock_pos(self, pos: int, item) -> None:
        """Ručná úprava pozície skladu (inventúra), aj počas výroby; pozícia nesmie byť
        rezervovaná ani v operácii. Potom sa prepočíta potreba dielov."""
        pos = int(pos)
        new = self.stock_item(item) if item else None
        with self.db.lock:
            row = self.db.one("SELECT * FROM stock WHERE pos=?", (pos,))
            if row is None:
                raise ValueError(f"Pozícia {pos} neexistuje")
            if row["job_id"]:
                raise ValueError(f"Na pozícii {pos} prebieha operácia úlohy {row['job_id']}")
            if row["unit_id"]:
                raise ValueError(f"Pozícia {pos} je rezervovaná pre kus {row['unit_id']}")
            if new == row["item"]:
                return
            self.db.x("UPDATE stock SET item=?, origin=? WHERE pos=?",
                      (new, "init" if new else None, pos))
            self.jlog("INFO", "obsluha", f"inventúra: pozícia {pos}: {self.item_text(row['item'])} -> "
                      f"{self.item_text(new)}")
            self._plan_parts(time.time())
            self.db.commit()
        self.request_plan("inventúra skladu")

    def _do_reset(self, seed: int, items: list = None) -> None:
        with self.db.lock:
            for table in ("orders", "units", "jobs", "ops", "events", "meta", "prodlog"):
                self.db.x(f"DELETE FROM {table}")
            try:
                self.db.x("DELETE FROM sqlite_sequence")   # čísla úloh znova od 1
            except sqlite3.OperationalError:
                pass
            self._init_state(seed, items)
            self.db.meta_set("time_scale", self.scale)
            self.t0 = float(self.db.meta_get("t0"))
            self.running = False                      # nová simulácia stojí, kým sa nespustí
            self._save_control()
            self.alarm, self._quiet_since = None, None
            self.opt_result = None
            sklad = Counter((r["item"] or "").split(":")[0] for r in self.db.q("SELECT item FROM stock"))
            how = "ručne zadaný" if items is not None else f"náhodný (seed {seed})"
            self.jlog("INFO", "mes", f"=== NOVÁ SIMULÁCIA, sklad {how} === polotovar dosky "
                      f"{sklad['blank0']}, polotovar držiaka {sklad['blank1']}, dosky {sklad['part0']}, "
                      f"držiaky {sklad['part1']}, výrobky {sklad['product']}; výroba zastavená")
            self.db.commit()
        self._last_ev.clear()
        self._last_reason.clear()
        for st in self.stations:              # rozbehnuté operácie starého behu zabudnúť
            st._ever_online = False
            st.current = None
            st.no_response = False
            st.idle_since = None
            st.state = ST_OFFLINE
        log.info("Nová simulácia, seed %s", seed)

    # --- riadenie výroby (Auto/Manuál, Štart/Stop, stratégia, priorita) ---------------
    def _save_control(self) -> None:
        self.db.meta_set("mode", self.mode)
        self.db.meta_set("strategy", self.strategy)
        self.db.meta_set("objective", self.objective)
        self.db.meta_set("running", "1" if self.running else "0")

    def control(self) -> dict:
        return {"mode": self.mode, "running": self.running, "strategy": self.strategy,
                "objective": self.objective}

    def set_mode(self, mode: str) -> None:
        if mode not in ("auto", "manual"):
            raise ValueError("Režim: auto alebo manual")
        with self.db.lock:
            self.mode = mode
            self._save_control()
            self.jlog("INFO", "riadenie", f"režim: {'Auto' if mode == 'auto' else 'Manuál'}")
            self.db.commit()
        log.info("Režim výroby: %s", mode)

    def set_running(self, on: bool) -> None:
        """Štart / Stop (mäkký: rozbehnuté operácie dobehnú, nové sa nezačnú)."""
        with self.db.lock:
            if self.running != bool(on):
                self.jlog("INFO", "riadenie", "ŠTART výroby" if on else
                          "STOP výroby (rozbehnuté operácie dobehnú)")
            self.running = bool(on)
            self._save_control()
            self.db.commit()
        log.info("Výroba %s", "ŠTART" if on else "STOP")

    STRATEGY_NAMES = {"fifo": "Poradie zadania (FIFO)", "priority": "Priorita",
                      "opt": "Optimalizované poradie"}

    def set_strategy(self, strategy: str) -> None:
        if strategy not in self.STRATEGY_NAMES:
            raise ValueError("Stratégia: fifo, priority alebo opt")
        with self.db.lock:
            self.strategy = strategy
            self._save_control()
            self.jlog("INFO", "riadenie", "stratégia: " + self.STRATEGY_NAMES[strategy])
            self._plan_parts(time.time())
            self.db.commit()
        log.info("Stratégia plánovania: %s", strategy)
        self.request_plan("zmena stratégie")

    def set_objective(self, objective: str) -> None:
        if objective not in OBJECTIVES:
            raise ValueError("Cieľ optimalizácie: makespan alebo priority")
        with self.db.lock:
            self.objective = objective
            self._save_control()
            self.jlog("INFO", "riadenie", f"cieľ optimalizácie: {OBJECTIVES[objective]}")
            self.db.commit()
        self.request_plan("zmena cieľa")

    # --- optimalizátor (vlákno "opt") -----------------------------------------------
    def request_plan(self, reason: str) -> None:
        """Vyžiada prepočet plánu (predikcia + pri stratégii opt nové poradie zákaziek)."""
        self._opt_reason = reason
        self._opt_req.set()

    def _opt_loop(self) -> None:
        while not self._stop.is_set():
            reason = None
            if self._opt_req.wait(timeout=1.0):
                if self._stop.is_set():
                    return
                time.sleep(0.3)                   # viac zmien naraz -> jeden prepočet
                self._opt_req.clear()
                reason = self._opt_reason
            elif self._refresh_due():
                reason = "pravidelný prepočet"
            if reason is None:
                continue
            try:
                self.compute_plan(reason)
            except Exception as exc:
                log.exception("optimalizátor: %s", exc)
                self.jlog("VAROVANIE", "plan", f"optimalizátor zlyhal: {exc}")

    def _refresh_due(self) -> bool:
        """Výroba beží, sú otvorené zákazky a plán je starší ako opt_refresh_s (sim.)."""
        if self.opt_refresh_s <= 0 or not self.running or self.opt_busy:
            return False
        res = self.opt_result
        if res is None:
            with self.db.lock:
                return bool(self.db.one("SELECT 1 FROM orders WHERE status != 'done'"))
        return (time.time() - res["t"]) * self.scale >= self.opt_refresh_s

    def compute_plan(self, reason: str = "tlačidlo") -> dict:
        """Snímka stavu -> hľadanie poradia -> pri stratégii opt zapíše poradie (orders.seq)."""
        self.opt_busy = True
        try:
            state = capture(self)
            if not state["orders"]:
                self.opt_result = None
                return None
            res = optimize(state, self.objective, budget_s=self.opt_budget_s)
            res["t"] = time.time()
            res["reason"] = reason
            res["strategy"] = self.strategy
            with self.db.lock:
                if self.strategy == "opt":
                    for i, oid in enumerate(res["seq"], start=1):
                        self.db.x("UPDATE orders SET seq=? WHERE id=?", (i, oid))
                    self._plan_parts(time.time())
                p = res["plans"]
                fmt = lambda v: fmt_sim(v - res["now"]) if v is not None else "nedokončí"
                self.jlog("INFO", "plan",
                          f"plán ({reason}, cieľ {OBJECTIVES[self.objective]}): poradie "
                          + ", ".join(f"Z{o}" for o in res["seq"])
                          + f"; predikcia do konca: optimalizované {fmt(p['opt']['makespan'])}, "
                          f"FIFO {fmt(p['fifo']['makespan'])}, priorita {fmt(p['priority']['makespan'])}"
                          + ("" if self.strategy == "opt" else " (poradie sa nepoužije – stratégia "
                             f"{self.STRATEGY_NAMES[self.strategy]})"))
                self.db.commit()
            self.opt_result = res
            return res
        finally:
            self.opt_busy = False

    def plan_view(self, bars: bool = False):
        """Výsledok optimalizátora pre web: poradie, predikované konce (sim. s od teraz)."""
        res = self.opt_result
        if not res:
            return {"busy": self.opt_busy, "result": None}
        now = res["now"]
        rel = lambda v: None if v is None else v - now
        plans = {}
        for k, p in res["plans"].items():
            plans[k] = {"seq": p["seq"], "makespan": rel(p["makespan"]), "weighted": p["weighted"],
                        "unfinished": p["unfinished"],
                        "finish": {str(o): rel(v) for o, v in p["finish"].items()}}
            if bars:
                plans[k]["bars"] = [dict(b, start=b["start"] - now, end=b["end"] - now)
                                    for b in p["bars"]]
        return {"busy": self.opt_busy, "result": {
            "objective": res["objective"], "objective_name": OBJECTIVES[res["objective"]],
            "strategy": res["strategy"], "reason": res["reason"], "t": res["t"],
            "age_s": (time.time() - res["t"]) * self.scale, "evals": res["evals"],
            "calc_s": res["time_s"], "seq": res["seq"], "plans": plans,
            "orders": {str(o): v for o, v in res["orders"].items()}}}

    def set_priority(self, order_id: int, priority: int) -> None:
        priority = int(priority)
        if not 1 <= priority <= 5:
            raise ValueError("Priorita 1 (najvyššia) až 5")
        with self.db.lock:
            if not self.db.one("SELECT 1 FROM orders WHERE id=?", (order_id,)):
                raise ValueError(f"Zákazka {order_id} neexistuje")
            old = self.db.one("SELECT priority FROM orders WHERE id=?", (order_id,))["priority"]
            self.db.x("UPDATE orders SET priority=? WHERE id=?", (priority, order_id))
            self.jlog("INFO", "zakazka", f"Z{order_id}: priorita {old} -> {priority}", order_id=order_id)
            self._plan_parts(time.time())
            self.db.commit()
        log.info("Zákazka %s: priorita %s", order_id, priority)
        self.request_plan(f"priorita Z{order_id}")

    def _rank_sql(self) -> str:
        """ORDER BY podľa stratégie (ord = zákazka, prio = priorita, seq = poradie z plánu)."""
        return {"priority": "prio, ord, j.id", "opt": "seq, ord, j.id"}.get(self.strategy, "ord, j.id")

    def _ev(self, job_id: int) -> None:
        """Zapíše udalosť, ak sa zmenil stav alebo poznámka úlohy (volať pod db.lock)."""
        row = self.db.one("SELECT status, note, t_ready FROM jobs WHERE id=?", (job_id,))
        if row is None:
            return
        key = (row["status"], row["note"])
        prev = self._last_ev.get(job_id)
        if prev == key:
            return
        self._last_ev[job_id] = key
        self.db.x("INSERT INTO events(t, job_id, status, note, t_ready) VALUES (?, ?, ?, ?, ?)",
                  (time.time(), job_id, row["status"], row["note"], row["t_ready"]))
        # do logu: zmena dôvodu čakania, chyba, nepodarok, koniec úlohy
        st, note = row["status"], row["note"]
        msg, level = None, "INFO"
        if st in ("waiting", "transport") and note and self._last_reason.get(job_id) != note:
            self._last_reason[job_id] = note          # opakovaný ten istý dôvod sa nezapisuje
            msg = f"čaká – {note}"
        elif st == "error":
            msg, level = f"CHYBA – {note} (čaká na Reset)", "VAROVANIE"
        elif st == "scrapped":
            msg, level = note, "VAROVANIE"
        elif st == "done":
            msg = "úloha dokončená"
        elif st == "cancelled":
            msg = note
        if msg:
            tag, oid = self.job_tag(job_id)
            self.jlog(level, "uloha", f"{tag}: {msg}", order_id=oid, job_id=job_id)

    # --- log výroby ---------------------------------------------------------------------
    def jlog(self, level: str, src: str, msg: str, order_id: int = None, job_id: int = None) -> None:
        """Zápis do logu výroby (DB + súbor). Chyba logu nesmie zastaviť výrobu."""
        try:
            now = time.time()
            if order_id is None and job_id is not None:
                order_id = self.job_tag(job_id)[1]
            self.journal.write(now, self.sim(now), level, src, msg, order_id, job_id)
        except Exception as exc:
            log.warning("zápis do logu výroby zlyhal: %s", exc)

    def job_tag(self, job_id: int):
        """Krátky popis úlohy pre log -> ("Z3 úloha 12 (doska D1 na sklad)", order_id)."""
        with self.db.lock:
            r = self.db.one("SELECT j.id, j.kind, j.variant, j.unit_id, u.code, "
                            "COALESCE(u.order_id, j.for_order) AS ord FROM jobs j "
                            "LEFT JOIN units u ON u.id = j.unit_id WHERE j.id=?", (job_id,))
        if r is None:
            return f"úloha {job_id}", None
        if r["kind"] == "part0":
            what = f"doska D{r['variant']}"
        elif r["kind"] == "part1":
            what = f"držiak H{r['variant']}"
        else:
            what = f"montáž {r['code']}, kus {r['unit_id']}"
        if not r["unit_id"]:
            what += " na sklad"
        return (f"Z{r['ord']} " if r["ord"] else "") + f"úloha {r['id']} ({what})", r["ord"]

    def op_text(self, job_id: int, idx: int) -> str:
        """Popis operácie pre log: úloha + program + pozícia skladu / počet montáží."""
        with self.db.lock:
            op = self.db.one("SELECT program, arg, param FROM ops WHERE job_id=? AND idx=?",
                             (job_id, idx))
        tag = self.job_tag(job_id)[0]
        if op is None:
            return tag
        name = self.kat.programs.get(op["program"], {}).get("nazov", f"program {op['program']}")
        extra = ""
        if op["program"] in (PROG_RETRIEVE, PROG_STORE):
            extra = f", pozícia {op['param']}" + (f", {self.item_text(op['arg'])}" if op["arg"] else "")
        elif op["program"] == PROG_ASSEMBLY:
            n = op["param"] or 0
            extra = f", {n} " + ("montáž" if n == 1 else "montáže" if 2 <= n <= 4 else "montáží")
        return f"{tag} · {name} [prog {op['program']}{extra}]"

    def item_text(self, item: str) -> str:
        """Položka skladu ľudsky: blank0 -> polotovar dosky, part0:D2 -> doska D2 ..."""
        if not item:
            return "prázdne"
        if item.startswith("unit:"):
            return "doska" if item.endswith("0") else "držiak"
        names = {"blank0": "polotovar dosky", "blank1": "polotovar držiaka"}
        if item in names:
            return names[item]
        kind, _, val = item.partition(":")
        return {"part0": f"doska {val}", "part1": f"držiak {val}",
                "product": f"výrobok {val}"}.get(kind, item)

    def log_view(self, limit: int = 200, level: str = None, after_id: int = 0) -> list:
        """Posledné riadky logu výroby (najnovšie prvé) pre web/report."""
        levels = {"INFO": LOG_LEVELS, "VAROVANIE": LOG_LEVELS[1:], "ALARM": LOG_LEVELS[2:]}
        lv = levels.get(level or "INFO", LOG_LEVELS)
        marks = ",".join("?" * len(lv))
        with self.db.lock:
            rows = self.db.q(f"SELECT * FROM prodlog WHERE level IN ({marks}) AND id > ? "
                             "ORDER BY id DESC LIMIT ?", (*lv, int(after_id), int(limit)))
        return [{"id": r["id"], "t": r["t"], "sim_s": self.sim(r["t"]), "level": r["level"],
                 "src": r["src"], "msg": r["msg"], "order_id": r["order_id"], "job_id": r["job_id"]}
                for r in rows]

    def log_files(self) -> list:
        return sorted((p.name for p in self.journal.dir.glob("vyroba_*.log")), reverse=True)

    # --- strážca "linka stojí" ------------------------------------------------------------
    STALL_HINTS = (("chýba materiál", "naskladni polotovary"),
                   ("prázdny zásobník", "doplň zásobník"),
                   ("sklad plný", "uvoľni miesto v sklade"),
                   ("CHYBA", "reset chybnej úlohy"),
                   ("čaká na paletu", "palety sú obsadené – možné zablokovanie"),
                   ("bez spojenia", "skontroluj PLC / sieť"))

    def _check_stall(self) -> None:
        """Výroba beží, sú otvorené úlohy, žiadna stanica nepracuje a nič nie je na ceste
        dlhšie ako stall_alarm_s (sim.) -> ALARM so zhrnutím príčin (raz do logu)."""
        now = time.time()
        with self.db.lock:
            open_jobs = self.db.q("SELECT id, status, note, t_ready FROM jobs WHERE status IN "
                                  "('waiting','transport','running','error')")
            moving = (any(st.state not in (ST_IDLE, ST_OFFLINE) for st in self.stations)
                      or any(j["status"] == "running" or
                             (j["status"] == "transport" and j["t_ready"] > now) for j in open_jobs))
            quiet = self.running and open_jobs and not moving
            if not quiet:
                if self.alarm:
                    dur = (now - self.alarm["t"]) * self.scale
                    self.jlog("INFO", "strazca", f"linka sa znova hýbe (stála {fmt_sim(dur)})"
                              if self.running else "alarm zrušený – výroba zastavená")
                    self.db.commit()
                self.alarm, self._quiet_since = None, None
                return
            if self._quiet_since is None:
                self._quiet_since = now
                return
            if (now - self._quiet_since) * self.scale < self.stall_s:
                return
            reasons = Counter()
            for st in self.stations:
                if st.state == ST_OFFLINE:
                    reasons[f"stanica {st.name} bez spojenia s PLC"] += 1
            for j in open_jobs:
                if j["status"] == "error":
                    reasons[f"CHYBA: {j['note']}"] += 1
                else:
                    reasons[j["note"] or "v rade"] += 1
            items = []
            for text, n in reasons.most_common():
                hint = next((h for k, h in self.STALL_HINTS if k in text), None)
                items.append({"text": text, "count": n, "hint": hint})
            summary = "; ".join(f"{i['count']}× {i['text']}" + (f" → {i['hint']}" if i["hint"] else "")
                                for i in items)
            first = self.alarm is None
            self.alarm = {"t": self._quiet_since, "since_sim": self.sim(self._quiet_since),
                          "reasons": items, "text": f"Linka stojí – {summary}"}
            if first:
                self.jlog("ALARM", "strazca", f"LINKA STOJÍ: výroba beží, {len(open_jobs)} otvorených "
                          f"úloh, žiadna stanica nepracuje. Príčiny: {summary}")
                self.db.commit()

    def alarm_view(self):
        a = self.alarm
        if not a:
            return None
        return {"since_sim": a["since_sim"], "dur_s": (time.time() - a["t"]) * self.scale,
                "text": a["text"], "reasons": a["reasons"]}

    # --- zákazky -----------------------------------------------------------------
    def create_order(self, code: str, qty: int = 1, priority: int = 3) -> int:
        """Zákazka "qty x kód". Každý kus dostane montážnu úlohu; diely sa nepriraďujú
        hneď – chýbajúce varianty doplní _plan_parts (čistá potreba)."""
        spec = self.kat.parse_code(code)
        for part, v, name in (("part0", spec.d, "Doska D"), ("part1", spec.h, "Držiak H")):
            if not self.kat.var[part][v]["aktivny"]:
                raise ValueError(f"{name}{v} je vyradený variant – zapni ho v katalógu")
        qty, priority = int(qty), int(priority)
        if not 1 <= qty <= 50:
            raise ValueError("Počet kusov 1–50")
        if not 1 <= priority <= 5:
            raise ValueError("Priorita 1 (najvyššia) až 5")
        with self.db.lock:
            now = time.time()
            oid = self.db.x(
                "INSERT INTO orders(code, qty, status, t_created, priority) VALUES (?, ?, 'open', ?, ?)",
                (spec.code, qty, now, priority)).lastrowid
            for _ in range(qty):
                uid = self.db.x(
                    "INSERT INTO units(order_id, code, status, t_created) VALUES (?, ?, 'waiting', ?)",
                    (oid, spec.code, now)).lastrowid
                self._create_job(uid, "assembly", None, now, spec)
            self.jlog("INFO", "zakazka", f"nová zákazka Z{oid}: {qty}× {spec.code}, priorita {priority}",
                      order_id=oid)
            self._plan_parts(now)
            if self.mode == "auto" and not self.running:   # Auto: výroba sa spustí sama
                self.running = True
                self._save_control()
                self.jlog("INFO", "riadenie", "ŠTART výroby (režim Auto)")
            self.db.commit()
        log.info("Nová zákazka %s: %d x %s (priorita %s)", oid, qty, spec.code, priority)
        self.request_plan(f"nová zákazka Z{oid}")
        return oid

    def _plan_parts(self, now: float) -> None:
        """Čistá potreba dielov (volať pod db.lock).

        Pre každý variant dosky/držiaka: potreba = montáže, ktoré ešte nevybrali diel
        zo skladu; krytie = diely na sklade + rozpracované výrobné úlohy. Potreba sa
        zoradí podľa stratégie; najprv ju kryje sklad, potom rozpracované úlohy
        (re-pegging: úloha dostane zákazku, ktorej potrebu kryje), zvyšok -> nové úlohy."""
        demand = self.db.q(
            "SELECT j.unit_id, u.order_id, u.code, r.priority, COALESCE(r.seq, 9999) AS seq, "
            " (SELECT status FROM ops WHERE job_id=j.id AND idx=0) AS s0, "
            " (SELECT status FROM ops WHERE job_id=j.id AND idx=1) AS s1 "
            "FROM jobs j JOIN units u ON u.id = j.unit_id JOIN orders r ON r.id = u.order_id "
            "WHERE j.kind='assembly' AND j.status IN ('waiting','transport','running','error')")
        key = {"priority": lambda d: (d["priority"], d["order_id"], d["unit_id"]),
               "opt": lambda d: (d["seq"], d["order_id"], d["unit_id"])}.get(
                   self.strategy, lambda d: (d["order_id"], d["unit_id"]))
        demand = sorted(demand, key=key)
        created = Counter()                               # (zákazka, diel) -> počet nových úloh
        for kind, col, letter in (("part0", "s0", "D"), ("part1", "s1", "H")):
            need = defaultdict(list)                      # variant -> [order_id, ...] v poradí
            for d in demand:
                if d[col] != "done":
                    spec = self.kat.parse_code(d["code"])
                    need[spec.d if kind == "part0" else spec.h].append(d["order_id"])
            jobs = defaultdict(list)                      # variant -> rozpracované úlohy
            started = {}
            for j in self.db.q("SELECT j.id, j.variant, j.step, j.status, o.status AS s0 FROM jobs j "
                               "JOIN ops o ON o.job_id = j.id AND o.idx = 0 WHERE j.kind=? AND j.status "
                               "IN ('waiting','transport','running','error') ORDER BY j.step DESC, j.id",
                               (kind,)):
                jobs[j["variant"]].append(j["id"])
                started[j["id"]] = not (j["step"] == 0 and j["status"] == "waiting"
                                        and j["s0"] == "waiting")
            for v in set(need) | set(jobs):
                stock = self.db.one("SELECT COUNT(*) AS n FROM stock WHERE item=?",
                                    (f"{kind}:{letter}{v}",))["n"]
                rest = need.get(v, [])[stock:]            # potreba nekrytá skladom
                for jid, oid in zip(jobs.get(v, []), rest):
                    self.db.x("UPDATE jobs SET for_order=? WHERE id=?", (oid, jid))
                for oid in rest[len(jobs.get(v, [])):]:
                    self._create_job(0, kind, v, now, for_order=oid)
                    created[(oid, f"{'doska' if kind == 'part0' else 'držiak'} {letter}{v}")] += 1
                for jid in jobs.get(v, [])[len(rest):]:  # navyše (diel pribudol na sklad)
                    if not started[jid]:                  # rozbehnuté dobehnú na sklad
                        self.db.x("UPDATE jobs SET status='cancelled', for_order=NULL, t_finished=?, "
                                  "note=? WHERE id=?", (now, "zrušená – diel nie je potrebný "
                                                        "(je na sklade)", jid))
                        self._ev(jid)
        by_order = defaultdict(list)
        for (oid, what), n in sorted(created.items()):
            by_order[oid].append(f"{what} ×{n}")
        for oid, whats in by_order.items():
            self.jlog("INFO", "potreba", f"Z{oid}: chýba na sklade -> vyrobiť {', '.join(whats)}",
                      order_id=oid)

    def _create_job(self, unit_id: int, kind: str, variant, now: float, spec=None,
                    for_order: int = None) -> int:
        if kind == "part0":
            ops = [("sklad", PROG_RETRIEVE, "blank0", None),
                   ("frezovacka", self.kat.prog_mill(variant), None, 0),
                   ("kontrola", PROG_INSPECT, None, 0),
                   ("sklad", PROG_STORE, f"part0:D{variant}", None)]
        elif kind == "part1":
            ops = [("sklad", PROG_RETRIEVE, "blank1", None),
                   ("sustruh", self.kat.prog_turn(variant), None, 0),
                   ("sklad", PROG_STORE, f"part1:H{variant}", None)]
        else:
            ops = [("sklad", PROG_RETRIEVE, f"part0:D{spec.d}", None),
                   ("sklad", PROG_RETRIEVE, f"part1:H{spec.h}", None),
                   ("montaz", PROG_ASSEMBLY, None, spec.assembly_ops),
                   ("sklad", PROG_STORE, f"product:{spec.code}", None)]
        jid = self.db.x(
            "INSERT INTO jobs(unit_id, kind, variant, status, t_created, t_ready, for_order) "
            "VALUES (?, ?, ?, 'waiting', ?, ?, ?)",
            (unit_id, kind, variant, now, now, for_order)).lastrowid
        if jid > MAX_ORDER_ID:
            raise ValueError("Číslo úlohy prekročilo rozsah S7 INT (32767) – zmaž mes.sqlite")
        self.db.conn.executemany(
            "INSERT INTO ops(job_id, idx, station, program, arg, param, status) "
            "VALUES (?, ?, ?, ?, ?, ?, 'waiting')",
            [(jid, i, st, prog, arg, par) for i, (st, prog, arg, par) in enumerate(ops)])
        self._ev(jid)
        return jid

    # --- dispečing (volá StationController vo vlákne MES) -------------------------
    def next_op(self, station: str):
        """Pripravená operácia pre stanicu podľa stratégie -> (job_id, idx, program, param).
        Pri zastavenej výrobe (Stop) nevráti nič – rozbehnuté operácie dobehnú."""
        if not self.running:
            return None
        with self.db.lock:
            now = time.time()
            rows = self.db.q(
                "SELECT j.*, o.idx, o.program, o.arg, o.param AS oparam, "
                " COALESCE(u.order_id, j.for_order, 0) AS ord, COALESCE(r.priority, 3) AS prio, "
                " COALESCE(r.seq, 9999) AS seq "
                "FROM jobs j JOIN ops o ON o.job_id = j.id AND o.idx = j.step "
                "LEFT JOIN units u ON u.id = j.unit_id "
                "LEFT JOIN orders r ON r.id = COALESCE(u.order_id, j.for_order) "
                "WHERE o.station = ? AND j.status IN ('waiting', 'transport') AND j.t_ready <= ? "
                f"ORDER BY {self._rank_sql()}", (station, now))
            for job in rows:
                param = self._resolve(job)
                if param is None:
                    continue
                self.db.x("UPDATE ops SET status='running', param=?, t_start=? WHERE job_id=? AND idx=?",
                          (param, now, job["id"], job["idx"]))
                self.db.x("UPDATE jobs SET status='running', note=NULL, t_start=COALESCE(t_start, ?) "
                          "WHERE id=?", (now, job["id"]))
                if job["kind"] == "assembly" and job["idx"] == 0:
                    self.db.x("UPDATE units SET status='assembling' WHERE id=?", (job["unit_id"],))
                self._ev(job["id"])
                self.db.commit()
                return (job["id"], job["idx"], job["program"], param)
            self.db.commit()       # uložiť poznámky (prečo úloha čaká)
            return None

    def _wait(self, job, note: str) -> None:
        self.db.x("UPDATE jobs SET note=? WHERE id=?", (note, job["id"]))
        self._ev(job["id"])

    def _blocker(self, job):
        """Dôvod, prečo operácia nemôže začať, alebo None. Bez vedľajších účinkov
        (volá ho aj _refresh_waiting pre úlohy pred obsadenou stanicou)."""
        need = 2 if job["kind"] == "assembly" else 1
        if job["idx"] == 0:
            if job["kind"] == "assembly":
                spec = self.kat.parse_code(self._unit_code(job["unit_id"]))
                for item, name in ((f"part0:D{spec.d}", "doska"), (f"part1:H{spec.h}", "držiak")):
                    if not self._part_pos(job["unit_id"], item):
                        return f"čaká na diely ({name})"
                short = self._magazine_shortage(job)
                if short:
                    return short
            used = self.db.one("SELECT COALESCE(SUM(pallets), 0) AS n FROM jobs WHERE id != ?",
                               (job["id"],))["n"]
            if used + need > self.kat.pallets:
                return "čaká na paletu"
        prog, arg = job["program"], job["arg"]
        if prog == PROG_RETRIEVE:
            if arg in ("blank0", "blank1"):
                if not self._free_blank_pos(arg):
                    name = "doska" if arg == "blank0" else "držiak"
                    return f"chýba materiál (polotovar – {name})"
            elif not self._part_pos(job["unit_id"], self._item(job, arg)):
                return "diel nie je na sklade"
        elif prog == PROG_STORE:
            if not self._free_pos():
                return "sklad plný"
        elif prog == PROG_ASSEMBLY:
            return self._magazine_shortage(job)
        return None

    def _resolve(self, job):
        """Overí zdroje (_blocker), zarezervuje ich a vráti param, alebo None (úloha čaká)."""
        reason = self._blocker(job)
        if reason:
            self._wait(job, reason)
            return None
        prog, arg = job["program"], job["arg"]
        if prog == PROG_RETRIEVE:
            if arg in ("blank0", "blank1"):
                pos = self._free_blank_pos(arg)
            else:
                pos = self._part_pos(job["unit_id"], self._item(job, arg))
            self.db.x("UPDATE stock SET job_id=? WHERE pos=?", (job["id"], pos))
            if job["kind"] == "assembly" and job["idx"] == 0:
                # spolu s doskou sa zarezervuje aj držiak, aby ho nevzala iná montáž
                spec = self.kat.parse_code(self._unit_code(job["unit_id"]))
                hpos = self._part_pos(job["unit_id"], f"part1:H{spec.h}")
                self.db.x("UPDATE stock SET unit_id=? WHERE pos=?", (job["unit_id"], hpos))
            if job["idx"] == 0:
                need = 2 if job["kind"] == "assembly" else 1
                self.db.x("UPDATE jobs SET pallets=? WHERE id=?", (need, job["id"]))
            return pos
        if prog == PROG_STORE:
            pos = self._free_pos()
            self.db.x("UPDATE stock SET job_id=? WHERE pos=?", (job["id"], pos))
            return pos
        if prog == PROG_ASSEMBLY:
            for part in self._options(job["unit_id"]):
                self.db.x("UPDATE magazines SET qty=qty-1 WHERE part=?", (part,))
            return job["oparam"]
        return job["oparam"] or 0

    def _free_blank_pos(self, item: str):
        row = self.db.one("SELECT pos FROM stock WHERE item=? AND unit_id IS NULL "
                          "AND job_id IS NULL ORDER BY pos LIMIT 1", (item,))
        return row["pos"] if row else None

    def _free_pos(self):
        row = self.db.one("SELECT pos FROM stock WHERE item IS NULL AND job_id IS NULL "
                          "ORDER BY pos LIMIT 1")
        return row["pos"] if row else None

    def _part_pos(self, unit_id: int, item: str):
        """Pozícia dielu pre kus: najprv už rezervovaný pre tento kus, inak voľný."""
        row = self.db.one("SELECT pos FROM stock WHERE item=? AND job_id IS NULL "
                          "AND (unit_id=? OR unit_id IS NULL) ORDER BY unit_id IS NULL, pos LIMIT 1",
                          (item, unit_id))
        return row["pos"] if row else None

    def _item(self, job, arg: str) -> str:
        """Položka skladu pre vyskladnenie; starý formát 'unit:part0' (DB pred v1.07) prevedie."""
        if not arg.startswith("unit:"):
            return arg
        spec = self.kat.parse_code(self._unit_code(job["unit_id"]))
        return f"part0:D{spec.d}" if arg == "unit:part0" else f"part1:H{spec.h}"

    def _unit_code(self, unit_id: int) -> str:
        return self.db.one("SELECT code FROM units WHERE id=?", (unit_id,))["code"]

    def _options(self, unit_id: int) -> list:
        return self.kat.parse_code(self._unit_code(unit_id)).options

    def _magazine_shortage(self, job):
        """Text dôvodu, ak v zásobníku chýbajú diely pre tento kus, inak None."""
        opts = self._options(job["unit_id"])
        for part in sorted(set(opts)):
            need = opts.count(part)
            if self.db.one("SELECT qty FROM magazines WHERE part=?", (part,))["qty"] < need:
                return f"prázdny zásobník: {self.kat.part_names[part]} (treba {need} ks)"
        return None

    def _refresh_waiting(self) -> None:
        """Aktualizuje dôvod čakania úloh pred obsadenou stanicou (next_op ich nevidí).
        Bez blokovania -> poznámka sa zmaže = úloha je len v rade."""
        with self.db.lock:
            now = time.time()
            busy = [st.id for st in self.stations if st.state != ST_IDLE]
            if not busy:
                return
            marks = ",".join("?" * len(busy))
            rows = self.db.q(
                "SELECT j.*, o.idx, o.program, o.arg, o.param AS oparam FROM jobs j "
                "JOIN ops o ON o.job_id = j.id AND o.idx = j.step "
                f"WHERE o.station IN ({marks}) AND j.status IN ('waiting', 'transport') "
                "AND j.t_ready <= ?", (*busy, now))
            for job in rows:
                reason = self._blocker(job)
                if reason != job["note"]:
                    self.db.x("UPDATE jobs SET note=? WHERE id=?", (reason, job["id"]))
                    self._ev(job["id"])
            self.db.commit()

    def op_finished(self, job_id: int, idx: int, ok: bool, reason: str = None,
                    scrap: bool = False) -> None:
        with self.db.lock:
            now = time.time()
            job = self.db.one("SELECT * FROM jobs WHERE id=?", (job_id,))
            op = self.db.one("SELECT * FROM ops WHERE job_id=? AND idx=?", (job_id, idx))
            if job is None or op is None or op["status"] != "running":
                log.warning("op_finished pre neznámu/neaktívnu operáciu %s/%s", job_id, idx)
                self.jlog("VAROVANIE", "mes", f"koniec neznámej/neaktívnej operácie {job_id}/{idx} "
                          "– ignorované")
                return
            if ok:
                self._op_done(job, op, now)
            elif scrap and op["station"] != "sklad":
                self._op_scrapped(job, op, now)
            else:
                self._op_failed(job, op, now, reason)
            self.db.commit()

    def _op_done(self, job, op, now: float) -> None:
        self.db.x("UPDATE ops SET status='done', t_finished=? WHERE job_id=? AND idx=?",
                  (now, job["id"], op["idx"]))
        if op["program"] == PROG_RETRIEVE:
            if job["kind"] == "assembly":              # pôvod dielu kusu: sklad / výroba
                row = self.db.one("SELECT origin FROM stock WHERE pos=?", (op["param"],))
                src = "sklad" if row and row["origin"] == "init" else "výroba"
                self.db.x(f"UPDATE units SET src{op['idx']}=? WHERE id=?", (src, job["unit_id"]))
            self.db.x("UPDATE stock SET item=NULL, unit_id=NULL, job_id=NULL, origin=NULL WHERE pos=?",
                      (op["param"],))
        elif op["program"] == PROG_STORE:
            owner = job["unit_id"] if job["kind"] == "assembly" else None   # diely sú spoločné
            self.db.x("UPDATE stock SET item=?, unit_id=?, job_id=NULL, origin='vyroba' WHERE pos=?",
                      (op["arg"], owner, op["param"]))
        elif op["program"] == PROG_ASSEMBLY:
            self.db.x("UPDATE jobs SET pallets=1 WHERE id=?", (job["id"],))   # 2. paleta voľná
        nxt = self.db.one("SELECT station FROM ops WHERE job_id=? AND idx=?", (job["id"], op["idx"] + 1))
        if nxt:
            moved = nxt["station"] != op["station"]
            self.db.x("UPDATE jobs SET step=?, status=?, t_ready=? WHERE id=?",
                      (op["idx"] + 1, "transport" if moved else "waiting",
                       now + (self.transport_real if moved else 0.0), job["id"]))
            self._ev(job["id"])
            return
        self.db.x("UPDATE jobs SET status='done', pallets=0, t_finished=? WHERE id=?", (now, job["id"]))
        self._ev(job["id"])
        if job["kind"] == "assembly":
            self.db.x("UPDATE units SET status='done', t_finished=? WHERE id=?", (now, job["unit_id"]))
            oid = self.db.one("SELECT order_id FROM units WHERE id=?", (job["unit_id"],))["order_id"]
            left = self.db.one("SELECT COUNT(*) AS n FROM units WHERE order_id=? AND status!='done'",
                               (oid,))["n"]
            if left == 0:
                self.db.x("UPDATE orders SET status='done', t_finished=? WHERE id=?", (now, oid))
                log.info("Zákazka %s hotová", oid)
                t0 = self.db.one("SELECT t_created FROM orders WHERE id=?", (oid,))["t_created"]
                self.jlog("INFO", "zakazka", f"zákazka Z{oid} HOTOVÁ (priebežný čas "
                          f"{fmt_sim((now - t0) * self.scale)})", order_id=oid)

    def _op_failed(self, job, op, now: float, reason: str) -> None:
        self.db.x("UPDATE ops SET status='error', t_finished=? WHERE job_id=? AND idx=?",
                  (now, job["id"], op["idx"]))
        if op["station"] == "sklad" and op["param"]:
            self.db.x("UPDATE stock SET job_id=NULL WHERE pos=? AND job_id=?", (op["param"], job["id"]))
        if op["program"] == PROG_ASSEMBLY:
            for part in self._options(job["unit_id"]):        # diely sa nespotrebovali
                self.db.x("UPDATE magazines SET qty=qty+1 WHERE part=?", (part,))
        self.db.x("UPDATE jobs SET status='error', note=? WHERE id=?",
                  (reason or f"chyba na stanici {op['station']}", job["id"]))
        self._ev(job["id"])

    def _op_scrapped(self, job, op, now: float) -> None:
        """Nepodarok: diel (alebo výrobok) sa vyradí, paleta sa uvoľní a MES naplánuje
        náhradu. Pri montáži sa stratí doska, držiak aj diely zo zásobníkov – vyrobí
        sa nový výrobok (nové diely + nová montáž)."""
        self.db.x("UPDATE ops SET status='error', t_finished=? WHERE job_id=? AND idx=?",
                  (now, job["id"], op["idx"]))
        what = {"part0": "doska vyradená", "part1": "držiak vyradený",
                "assembly": "výrobok vyradený"}[job["kind"]]
        self.db.x("UPDATE jobs SET status='scrapped', pallets=0, t_finished=?, note=? WHERE id=?",
                  (now, f"nepodarok – {what}", job["id"]))
        self._ev(job["id"])
        uid = job["unit_id"]
        if job["kind"] == "assembly":                  # nový výrobok: nová montáž, diely z potreby
            spec = self.kat.parse_code(self._unit_code(uid))
            self.db.x("UPDATE stock SET unit_id=NULL WHERE unit_id=? AND item NOT LIKE 'product:%'",
                      (uid,))
            self._create_job(uid, "assembly", None, now, spec)
            self.db.x("UPDATE units SET status='waiting', src0=NULL, src1=NULL WHERE id=?", (uid,))
        self._plan_parts(now)                          # chýbajúci diel sa doplní cez čistú potrebu
        log.warning("Úloha %s: nepodarok (%s), potreba prepočítaná", job["id"], what)
        self.request_plan("nepodarok")

    # --- zásahy z UI ---------------------------------------------------------------
    def reset_job(self, job_id: int) -> None:
        """Chybnú úlohu vráti do výroby od chybnej operácie."""
        with self.db.lock:
            job = self.db.one("SELECT * FROM jobs WHERE id=?", (job_id,))
            if job is None or job["status"] != "error":
                raise ValueError(f"Úloha {job_id} neexistuje alebo nie je chybná")
            self.db.x("UPDATE ops SET status='waiting', param=CASE WHEN station='sklad' THEN NULL "
                      "ELSE param END, t_start=NULL, t_finished=NULL WHERE job_id=? AND idx=?",
                      (job_id, job["step"]))
            self.db.x("UPDATE jobs SET status='waiting', note=NULL, t_ready=? WHERE id=?",
                      (time.time(), job_id))
            self._ev(job_id)
            self.jlog("INFO", "obsluha", f"reset: {self.job_tag(job_id)[0]} – späť do výroby",
                      job_id=job_id)
            self.db.commit()
        log.info("Úloha %s resetovaná", job_id)

    def refill_magazine(self, part: str) -> None:
        with self.db.lock:
            if not self.db.one("SELECT 1 FROM magazines WHERE part=?", (part,)):
                raise ValueError(f"Neznámy zásobník: {part}")
            self.db.x("UPDATE magazines SET qty=capacity WHERE part=?", (part,))
            self.jlog("INFO", "obsluha", f"zásobník {self.kat.part_names[part]} doplnený")
            self.db.commit()
        log.info("Zásobník %s doplnený", part)

    # --- expedícia hotových výrobkov -------------------------------------------------
    def _ship_rows(self, order_id: int = None) -> list:
        """Výrobky na sklade, ktoré sa dajú expedovať: hotové zákazky (alebo zadané ručne)."""
        rows = self.db.q("SELECT s.pos, s.item, s.unit_id, u.order_id, r.status FROM stock s "
                         "LEFT JOIN units u ON u.id = s.unit_id LEFT JOIN orders r ON r.id = u.order_id "
                         "WHERE s.item LIKE 'product:%' AND s.job_id IS NULL ORDER BY s.pos")
        out = [x for x in rows if x["unit_id"] is None or x["status"] == "done"]
        if order_id is not None:
            out = [x for x in out if x["order_id"] == order_id]
        return out

    def _shippable(self) -> int:
        return len(self._ship_rows())

    def ship_products(self, order_id: int = None) -> int:
        """Odoberie hotové výrobky zo skladu (expedícia). order_id = None -> všetky."""
        with self.db.lock:
            if order_id is not None:
                o = self.db.one("SELECT status FROM orders WHERE id=?", (order_id,))
                if o is None:
                    raise ValueError(f"Zákazka {order_id} neexistuje")
                if o["status"] != "done":
                    raise ValueError(f"Zákazka Z{order_id} ešte nie je hotová")
            rows = self._ship_rows(order_id)
            if not rows:
                raise ValueError("Na sklade nie sú hotové výrobky na expedíciu")
            for x in rows:
                self.db.x("UPDATE stock SET item=NULL, unit_id=NULL, origin=NULL WHERE pos=?", (x["pos"],))
            groups = defaultdict(list)
            for x in rows:
                groups[(x["order_id"], x["item"][8:])].append(str(x["pos"]))
            self.jlog("INFO", "obsluha", "expedícia: " + "; ".join(
                f"{'Z' + str(o) if o else 'bez zákazky'} {len(p)}× {c} (pozície {', '.join(p)})"
                for (o, c), p in groups.items()), order_id=order_id)
            self.db.commit()
        self.request_plan("expedícia")
        return len(rows)

    # --- editor katalógu (/katalog) ---------------------------------------------------
    def katalog_view(self) -> dict:
        """Varianty a časy pre editor + kde sa variant používa (nedá sa zmazať)."""
        with self.db.lock:
            used = {"part0": Counter(), "part1": Counter()}
            for u in self.db.q("SELECT code FROM units"):
                try:
                    spec = self.kat.parse_code(u["code"])
                except ValueError:
                    continue
                used["part0"][spec.d] += 1
                used["part1"][spec.h] += 1
            for st in self.db.q("SELECT item FROM stock WHERE item LIKE 'part%' OR item LIKE 'product:%'"):
                kind, _, val = st["item"].partition(":")
                if kind == "product":
                    try:
                        spec = self.kat.parse_code(val)
                    except ValueError:
                        continue
                    used["part0"][spec.d] += 1
                    used["part1"][spec.h] += 1
                elif val[1:].isdigit():
                    used[kind][int(val[1:])] += 1
            for j in self.db.q("SELECT kind, variant FROM jobs WHERE kind IN ('part0','part1')"):
                used[j["kind"]][j["variant"]] += 1
        out = {}
        for part, (base, station, letter) in self.kat.PARTS.items():
            out[part] = [{"v": v, "code": f"{letter}{v}", "program": base + v, "nazov": x["nazov"],
                          "cas_s": x["cas_s"], "aktivny": x["aktivny"], "used": used[part][v]}
                         for v, x in sorted(self.kat.var[part].items())]
        return {"variants": out, "times": self.kat.times(),
                "default": self.kat.default_time, "names": {p: self.kat.part_names[p]
                                                           for p in self.kat.PARTS},
                "overlay": self.kat.overlay is not None,
                "file": str(Katalog.overlay_path(self.kat_path).name)}

    def _kat_save(self, var: dict, times: dict, msg: str) -> None:
        """Uloží úpravy, znovu načíta katalóg (MES, optimalizátor; simulátor podľa súboru)."""
        with self.db.lock:
            self.kat.save_overlay(var, times)
            self.kat = Katalog.load(self.kat_path)
            self.transport_real = self.kat.transport_s / self.scale
            self.jlog("INFO", "katalog", msg)
            self.db.commit()
        self.request_plan("zmena katalógu")

    def kat_set_variant(self, part: str, v, nazov: str, cas, aktivny: bool = True) -> int:
        """Nový variant (v = None) alebo úprava existujúceho. Vráti číslo variantu."""
        if part not in self.kat.PARTS:
            raise ValueError("Diel: part0 (doska) alebo part1 (držiak)")
        cas_s = parse_time(cas)
        if not 1 <= cas_s <= 4 * 3600:
            raise ValueError("Čas operácie 0:01 až 4:00:00")
        var = {p: {k: dict(x) for k, x in vs.items()} for p, vs in self.kat.var.items()}
        base, _, letter = self.kat.PARTS[part]
        new = v is None
        if new:
            v = max(var[part], default=0) + 1
            if v > self.kat.MAX_VARIANT:
                raise ValueError(f"Najviac {self.kat.MAX_VARIANT} variantov (NC programy {base + 1}–{base + 99})")
        v = int(v)
        if v not in var[part] and not new:
            raise ValueError(f"Variant {letter}{v} neexistuje")
        nazov = (nazov or "").strip() or f"{self.kat.part_names[part].lower()} variant {v}"
        old = var[part].get(v)
        var[part][v] = {"nazov": nazov[:60], "cas_s": cas_s, "aktivny": bool(aktivny)}
        if not any(x["aktivny"] for x in var[part].values()):
            raise ValueError("Aspoň jeden variant musí ostať aktívny")
        if new:
            msg = (f"nový variant {letter}{v} ({nazov}, NC program {base + v}, čas {fmt_time(cas_s)})"
                   " – na reálnej linke treba NC program na stroji")
        else:
            ch = []
            if old["nazov"] != nazov:
                ch.append(f"názov '{old['nazov']}' -> '{nazov}'")
            if abs(old["cas_s"] - cas_s) > 0.5:
                ch.append(f"čas {fmt_time(old['cas_s'])} -> {fmt_time(cas_s)}")
            if old["aktivny"] != bool(aktivny):
                ch.append("znovu aktívny" if aktivny else "vyradený z ponuky")
            if not ch:
                return v
            msg = f"variant {letter}{v}: " + ", ".join(ch)
        self._kat_save(var, self.kat.times(), msg)
        return v

    def kat_delete_variant(self, part: str, v: int) -> None:
        if part not in self.kat.PARTS:
            raise ValueError("Diel: part0 (doska) alebo part1 (držiak)")
        v = int(v)
        letter = self.kat.PARTS[part][2]
        info = next((x for x in self.katalog_view()["variants"][part] if x["v"] == v), None)
        if info is None:
            raise ValueError(f"Variant {letter}{v} neexistuje")
        if info["used"]:
            raise ValueError(f"Variant {letter}{v} sa v tejto simulácii používa (zákazky, sklad, "
                             "úlohy) – dá sa len vyradiť z ponuky")
        var = {p: {k: dict(x) for k, x in vs.items()} for p, vs in self.kat.var.items()}
        del var[part][v]
        if not any(x["aktivny"] for x in var[part].values()):
            raise ValueError("Aspoň jeden variant musí ostať aktívny")
        self._kat_save(var, self.kat.times(), f"variant {letter}{v} zmazaný")

    def kat_set_times(self, times: dict) -> None:
        cur = self.kat.times()
        new = dict(cur)
        for k, val in times.items():
            if k not in cur:
                raise ValueError(f"Neznámy čas: {k}")
            t = parse_time(val)
            if not (0 <= t <= 4 * 3600 if k == "doprava" else 1 <= t <= 4 * 3600):
                raise ValueError(f"{k}: čas mimo rozsahu")
            new[k] = t
        ch = [f"{k} {fmt_time(cur[k])} -> {fmt_time(new[k])}" for k in cur if abs(cur[k] - new[k]) > 0.5]
        if ch:
            self._kat_save(self.kat.var, new, "časy: " + ", ".join(ch))

    def kat_reset(self) -> None:
        """Zmaže úpravy (katalog_upravy.yaml) – ak pôvodný katalóg pokryje použité varianty."""
        ov = Katalog.overlay_path(self.kat_path)
        if not ov.exists():
            raise ValueError("Katalóg nemá žiadne úpravy")
        with open(self.kat_path, encoding="utf-8") as fh:
            base = Katalog(yaml.safe_load(fh), None, self.kat_path)
        view = self.katalog_view()["variants"]
        missing = [f"{self.kat.PARTS[p][2]}{x['v']}" for p in view for x in view[p]
                   if x["used"] and x["v"] not in base.var[p]]
        if missing:
            raise ValueError(f"Pôvodný katalóg nemá používané varianty {', '.join(missing)} – "
                             "najprv nová simulácia")
        with self.db.lock:
            ov.replace(ov.with_name(ov.stem + time.strftime("_%Y%m%d_%H%M%S") + ".bak"))
            self.kat = Katalog.load(self.kat_path)
            self.transport_real = self.kat.transport_s / self.scale
            self.jlog("INFO", "katalog", "úpravy katalógu zrušené – platí pôvodný katalog.yaml "
                      "(záloha .bak)")
            self.db.commit()
        self.request_plan("zmena katalógu")

    def add_blanks(self, part: str, count: int) -> int:
        """Naskladní polotovary (ručne, bez simulácie skladu). Vráti počet pridaných."""
        if part not in ("part0", "part1"):
            raise ValueError("Polotovar len pre part0 (doska) alebo part1 (držiak)")
        item = "blank0" if part == "part0" else "blank1"
        with self.db.lock:
            free = self.db.q("SELECT pos FROM stock WHERE item IS NULL AND job_id IS NULL "
                             "ORDER BY pos LIMIT ?", (int(count),))
            for r in free:
                self.db.x("UPDATE stock SET item=? WHERE pos=?", (item, r["pos"]))
            self.jlog("INFO" if len(free) == int(count) else "VAROVANIE", "obsluha",
                      f"naskladnené: {self.item_text(item)} {len(free)} ks"
                      + ("" if len(free) == int(count) else f" (požadované {count}, sklad plný)"))
            self.db.commit()
        log.info("Pridané polotovary %s: %d ks", item, len(free))
        self.request_plan("naskladnené polotovary")
        return len(free)

    # --- velín linky (/linka) ---------------------------------------------------------
    def _planned(self, op) -> float:
        """Plánovaný sim. čas operácie z katalógu (montáž x param)."""
        t = self.kat.program_time(op["program"], op["param"] or 0)
        return t or 0.0

    def line_view(self) -> dict:
        """Stav pre velín: semafory, aktivita a časovače staníc, priebeh kusov/zákaziek
        (vážený plánovaným časom operácií), odhad konca podľa najviac zaťaženej stanice."""
        with self.db.lock:
            now = time.time()
            sc = self.scale
            first = self.db.one("SELECT MIN(t_created) AS t FROM orders")["t"]
            run_s = (now - first) * sc if first else 0.0
            jobs = {j["id"]: j for j in self.db.q("SELECT * FROM jobs")}
            units = {u["id"]: u for u in self.db.q("SELECT * FROM units")}
            ops = self.db.q("SELECT * FROM ops ORDER BY job_id, idx")
            order_of = lambda j: (units[j["unit_id"]]["order_id"] if j["unit_id"] in units
                                  else j["for_order"])

            # priebeh: plán vs. odvedená práca, bez vyradených (nepodarok) úloh.
            # Zákazka: jej montáže + diely vyrábané pre jej potrebu; kus: jeho montáž.
            plan_u, done_u = defaultdict(float), defaultdict(float)
            plan_o, done_o = defaultdict(float), defaultdict(float)
            plan_all = done_all = 0.0
            remaining_st = defaultdict(float)
            busy_st = defaultdict(float)
            running = {}
            for op in ops:
                job = jobs[op["job_id"]]
                p = self._planned(op)
                el = 0.0
                if op["t_start"] is not None:
                    end = op["t_finished"] or now
                    el = (end - op["t_start"]) * sc
                    if first and op["status"] in ("done", "running"):
                        busy_st[op["station"]] += el
                if op["status"] == "running":
                    running[op["station"]] = (op, el, p)
                if job["status"] in ("scrapped", "cancelled"):
                    continue
                d = p if op["status"] == "done" else (min(el, p) if op["status"] == "running" else 0.0)
                if op["status"] == "running":
                    remaining_st[op["station"]] += max(p - el, 0.0)
                elif op["status"] != "done":
                    remaining_st[op["station"]] += p
                plan_all += p
                done_all += d
                oid = order_of(job)
                plan_o[oid] += p
                done_o[oid] += d
                if job["kind"] == "assembly":
                    plan_u[job["unit_id"]] += p
                    done_u[job["unit_id"]] += d

            queue = Counter()
            err_st = defaultdict(list)       # stanica -> úlohy s chybou (čakajú na reset)
            for j in self.db.q("SELECT j.id, j.status, j.t_ready, j.unit_id, j.for_order, j.note, "
                               "o.station FROM jobs j JOIN ops o ON o.job_id = j.id AND o.idx = j.step "
                               "WHERE j.status IN ('waiting', 'transport', 'error')"):
                if j["status"] == "error":
                    err_st[j["station"]].append({"job": j["id"], "order": order_of(j),
                                                 "unit": j["unit_id"] or None})
                elif j["t_ready"] <= now and not j["note"]:   # v rade = paleta pred stanicou,
                    queue[j["station"]] += 1                  # bez dôvodu blokovania

            stations = []
            for st in self.stations:
                # semafor ukazuje stav stroja: porucha / nereaguje bliká
                if st.state == ST_OFFLINE:
                    light = "offline"
                elif st.fault or st.no_response:
                    light = "error"
                elif st.id in running:
                    light = "busy"
                elif st.id in err_st or st.plc_status == "error":
                    light = "error"
                else:
                    light = "free"
                cur = None
                if st.id in running:
                    op, el, p = running[st.id]
                    job = jobs[op["job_id"]]
                    unit = units.get(job["unit_id"])
                    cur = {"order": order_of(job), "unit": unit["id"] if unit else None,
                           "job": job["id"], "kind": job["kind"], "variant": job["variant"],
                           "code": unit["code"] if unit else None,
                           "program": op["program"], "param": op["param"],
                           "name": self.kat.programs.get(op["program"], {}).get("nazov", ""),
                           "elapsed_s": el, "planned_s": p}
                stations.append({"id": st.id, "name": st.name, "light": light, "current": cur,
                                 "busy_s": busy_st[st.id],
                                 "util": busy_st[st.id] / run_s if run_s > 0 else 0.0,
                                 "queue": queue[st.id], "errors": err_st.get(st.id, []),
                                 "fault": st.fault, "no_response": st.no_response})

            orders = []
            for o in self.db.q("SELECT * FROM orders ORDER BY id"):
                us = [u for u in units.values() if u["order_id"] == o["id"]]
                us.sort(key=lambda u: u["id"])
                pl, dn = plan_o[o["id"]], done_o[o["id"]]
                orders.append({
                    "id": o["id"], "code": o["code"], "qty": o["qty"], "status": o["status"],
                    "priority": o["priority"],
                    "progress": 1.0 if o["status"] == "done" else (dn / pl if pl else 0.0),
                    "done_units": sum(1 for u in us if u["status"] == "done"),
                    "units": [{"id": u["id"], "status": u["status"],
                               "progress": done_u[u["id"]] / plan_u[u["id"]] if plan_u[u["id"]] else 0.0}
                              for u in us]})
            pl_all, dn_all = plan_all, done_all
            bottle = max(remaining_st.items(), key=lambda kv: kv[1], default=(None, 0.0))
            names = {st.id: st.name for st in self.stations}
            mags = [{"name": self.kat.part_names[m["part"]], "qty": m["qty"], "capacity": m["capacity"]}
                    for m in self.db.q("SELECT * FROM magazines")]
            stock = []
            for r in self.db.q("SELECT * FROM stock ORDER BY pos"):
                item = r["item"]
                kind, _, val = (item or "").partition(":")
                short = {"blank0": "P-D", "blank1": "P-H"}.get(item) or (val if kind != "product"
                                                                       else val.replace("-", " "))
                unit = units.get(r["unit_id"])
                who = None
                if unit:
                    who = f"Z{unit['order_id']} kus {unit['id']}"
                lockjob = jobs.get(r["job_id"])
                op = None
                if lockjob:
                    op = ("vyskladňuje" if item else "naskladňuje") + f" úloha {lockjob['id']}"
                    oj = order_of(lockjob)
                    if oj:
                        op += f" (Z{oj})"
                stock.append({"pos": r["pos"], "item": item, "res": bool(r["unit_id"]),
                              "lock": bool(r["job_id"]), "short": short if item else "",
                              "name": self.item_text(item), "who": who, "op": op,
                              "origin": {"init": "počiatočný stav", "vyroba": "vyrobené"}.get(r["origin"])})
            pallets = self.db.one("SELECT COALESCE(SUM(pallets), 0) AS n FROM jobs")["n"]
            open_orders = any(o["status"] != "done" for o in orders)
            return {
                "run_s": run_s, "time_scale": sc, "seed": self.db.meta_get("seed"),
                "progress": dn_all / pl_all if pl_all else 0.0,
                "eta_s": run_s + bottle[1] if open_orders and pl_all else None,
                "eta_station": names.get(bottle[0]) if open_orders else None,
                "done_units": sum(1 for u in units.values() if u["status"] == "done"),
                "units_total": len(units),
                "stations": stations, "orders": orders, "magazines": mags, "stock": stock,
                "pallets": {"used": pallets, "total": self.kat.pallets},
                "control": self.control(),
                "alarm": self.alarm_view(),
            }

    def net_view(self) -> list:
        """Čistá potreba podľa variantov (pre UI): potrebné / na sklade / vo výrobe / chýba."""
        out = []
        rows = self.db.q(
            "SELECT u.code, (SELECT status FROM ops WHERE job_id=j.id AND idx=0) AS s0, "
            " (SELECT status FROM ops WHERE job_id=j.id AND idx=1) AS s1 "
            "FROM jobs j JOIN units u ON u.id = j.unit_id WHERE j.kind='assembly' "
            "AND j.status IN ('waiting','transport','running','error')")
        need = Counter()
        for r in rows:
            spec = self.kat.parse_code(r["code"])
            if r["s0"] != "done":
                need[f"part0:D{spec.d}"] += 1
            if r["s1"] != "done":
                need[f"part1:H{spec.h}"] += 1
        stock = Counter(r["item"] for r in self.db.q(
            "SELECT item FROM stock WHERE item LIKE 'part%'"))
        prod = Counter()
        for j in self.db.q("SELECT kind, variant FROM jobs WHERE kind IN ('part0','part1') "
                           "AND status IN ('waiting','transport','running','error')"):
            prod[f"{j['kind']}:{'D' if j['kind'] == 'part0' else 'H'}{j['variant']}"] += 1
        for item in sorted(set(need) | set(stock) | set(prod)):
            out.append({"item": item, "name": self.item_text(item), "need": need[item],
                        "stock": stock[item], "production": prod[item],
                        "short": max(need[item] - stock[item] - prod[item], 0)})
        # polotovary: každá výrobná úloha, ktorá ešte nevybrala polotovar zo skladu
        bneed = Counter()
        for j in self.db.q("SELECT j.kind FROM jobs j JOIN ops o ON o.job_id = j.id AND o.idx = 0 "
                           "WHERE j.kind IN ('part0','part1') AND o.status != 'done' "
                           "AND j.status IN ('waiting','transport','running','error')"):
            bneed["blank0" if j["kind"] == "part0" else "blank1"] += 1
        bstock = Counter(r["item"] for r in self.db.q(
            "SELECT item FROM stock WHERE item IN ('blank0','blank1')"))
        for item in ("blank0", "blank1"):
            out.append({"item": item, "name": self.item_text(item), "blank": True,
                        "need": bneed[item], "stock": bstock[item], "production": None,
                        "short": max(bneed[item] - bstock[item], 0)})
        return out

    # --- stav pre web ----------------------------------------------------------------
    def snapshot(self) -> dict:
        with self.db.lock:
            now = time.time()
            orders = [dict(r) for r in self.db.q("SELECT * FROM orders ORDER BY id DESC LIMIT 20")]
            for o in orders:
                units = self.db.q("SELECT * FROM units WHERE order_id=? ORDER BY id", (o["id"],))
                o["units"] = [{"id": u["id"], "status": u["status"], "src0": u["src0"],
                               "src1": u["src1"],
                               "lead_s": (u["t_finished"] - u["t_created"]) * self.scale
                               if u["t_finished"] else None} for u in units]
                o["t_created_sim"] = self.sim(o["t_created"])
                o["in_stock"] = self.db.one(
                    "SELECT COUNT(*) AS n FROM stock s JOIN units u ON u.id = s.unit_id "
                    "WHERE u.order_id=? AND s.item LIKE 'product:%' AND s.job_id IS NULL",
                    (o["id"],))["n"]
                o["lead_s"] = ((o["t_finished"] - o["t_created"]) * self.scale
                               if o["t_finished"] else None)
            jobs = []
            st_names = {st.id: st.name for st in self.stations}
            for j in self.db.q(
                    "SELECT * FROM jobs WHERE status IN ('waiting','transport','running','error') "
                    "UNION ALL SELECT * FROM (SELECT * FROM jobs WHERE status IN ('done','scrapped','cancelled') "
                    "ORDER BY t_finished DESC LIMIT 15) ORDER BY id"):
                ops = self.db.q("SELECT station, program, status FROM ops WHERE job_id=? ORDER BY idx",
                                (j["id"],))
                status, note = j["status"], j["note"]
                if status in ("waiting", "transport") and j["t_ready"] <= now:
                    # paleta už dorazila – stojí v rade pred stanicou
                    status = "waiting"
                    if not note:
                        note = f"v rade: {st_names.get(ops[j['step']]['station'], '?')}"
                ordr = j["for_order"]
                if j["unit_id"]:
                    u = self.db.one("SELECT order_id FROM units WHERE id=?", (j["unit_id"],))
                    ordr = u["order_id"] if u else ordr
                jobs.append({"id": j["id"], "unit_id": j["unit_id"], "order_id": ordr,
                             "kind": j["kind"],
                             "variant": j["variant"], "status": status, "step": j["step"],
                             "note": note,
                             "ops": [{"station": o["station"], "program": o["program"],
                                      "status": o["status"]} for o in ops]})
            stock = [dict(r) for r in self.db.q("SELECT * FROM stock ORDER BY pos")]
            counts = {}
            for s in stock:
                if s["item"]:
                    key = s["item"] + (" (rez.)" if s["unit_id"] else "")
                    counts[key] = counts.get(key, 0) + 1
            mags = [{"part": m["part"], "name": self.kat.part_names[m["part"]], "qty": m["qty"],
                     "capacity": m["capacity"]} for m in self.db.q("SELECT * FROM magazines")]
            pallets = self.db.one("SELECT COALESCE(SUM(pallets), 0) AS n FROM jobs")["n"]
            return {
                "sim_time_s": self.sim(now),
                "time_scale": self.scale,
                "seed": self.db.meta_get("seed"),
                "stations": [st.info() for st in self.stations],
                "orders": orders,
                "jobs": jobs,
                "stock": {"positions": stock, "counts": dict(sorted(counts.items())),
                          "free": sum(1 for s in stock if not s["item"]),
                          "total": len(stock)},
                "magazines": mags,
                "pallets": {"used": pallets, "total": self.kat.pallets},
                "katalog": {"variants0": self.kat.variants("part0", True),
                            "variants1": self.kat.variants("part1", True),
                            "all0": self.kat.variants("part0"), "all1": self.kat.variants("part1"),
                            "letters": {k: self.kat.part_names[v]
                                        for k, v in self.kat.letters.items()}},
                "shippable": self._shippable(),
                "control": self.control(),
                "stock_mode": self.db.meta_get("stock_mode", "auto"),
                "net": self.net_view(),
                "alarm": self.alarm_view(),
            }

# ==============================================================================
# END SECTION: 4
# ==============================================================================

# ==============================================================================
# ========================= END OF FILE ========================================
# ==============================================================================
