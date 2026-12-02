# ==============================================================================
# FILENAME: katalog.py
# VERSION: 1.02.00
# AUTHOR: Claude (pre Petra)
# DATE: 2026-11-14
# LAST_MODIFIED: 2026-11-14
# CHANGES: v1.02.00 - FEATURE: [S1] parse_time h:mm:ss + kontrola; [S2] varianty dosky/držiaka ako
# CHANGES:           zoznam (názov, čas, aktívny), úpravy z editora v katalog_upravy.yaml (prekryjú
# CHANGES:           varianty a časy), save_overlay(); variants0/variants1 nahradené variants()
# CHANGES: v1.01.00 - FEATURE: [S2] voliteľné diely sa môžu opakovať (D3-H2-T-T = 2x Thermo),
# CHANGES:           limit = kapacita zásobníka
# CHANGES: v1.00.00 - FEATURE: načítanie katalógu, časy programov, kód výrobku
# DESCRIPTION:
#   Spoločný prístup ku katalog.yaml pre MES aj simulátor:
#     - prevod časov "m:ss" na sekundy
#     - čas operácie podľa čísla NC programu (a param pri montáži)
#     - rozbor kódu výrobku "D2-H4-T-P" na varianty a voliteľné diely
#   Úpravy z editora (/katalog) sú v <katalog>_upravy.yaml vedľa katalog.yaml: ak existuje,
#   jeho varianty a časy nahradia tie z katalog.yaml (pôvodný súbor s komentármi ostane).
#   NEROBÍ: žiadnu logiku výroby.
# USAGE:
#   from katalog import Katalog
#   kat = Katalog.load("katalog.yaml"); kat.parse_code("D2-H4-T-P")
# ==============================================================================

import re
import time
from dataclasses import dataclass
from pathlib import Path

import yaml

# ==============================================================================
# SECTION: 1 POMOCNÉ FUNKCIE
# ==============================================================================

PROG_RETRIEVE = 1      # sklad: vyskladni z pozície param
PROG_STORE = 2         # sklad: naskladni na pozíciu param
PROG_INSPECT = 301     # kontrola rozmeru dosky
PROG_ASSEMBLY = 401    # montáž, param = počet operácií

CODE_RE = re.compile(r"^D(\d+)-H(\d+)((?:-[A-Z])*)$")


def parse_time(value) -> float:
    """'5:38' -> 338.0, '1:02:03' -> 3723.0; číslo sa berie ako sekundy."""
    if isinstance(value, (int, float)):
        return float(value)
    try:
        parts = [float(x) for x in str(value).strip().split(":")]
    except ValueError:
        raise ValueError(f"Zlý čas '{value}', čakám m:ss (napr. 5:38)")
    if not 1 <= len(parts) <= 3 or any(p < 0 for p in parts) or any(p >= 60 for p in parts[1:]):
        raise ValueError(f"Zlý čas '{value}', čakám m:ss (napr. 5:38)")
    sec = 0.0
    for p in parts:
        sec = sec * 60 + p
    return sec


def fmt_time(seconds: float) -> str:
    """338 -> '5:38'; nad hodinu 'h:mm:ss'."""
    seconds = int(round(seconds))
    h, rest = divmod(seconds, 3600)
    m, s = divmod(rest, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


# ==============================================================================
# END SECTION: 1
# ==============================================================================

# ==============================================================================
# SECTION: 2 KATALÓG
# ==============================================================================


@dataclass
class ProductSpec:
    code: str
    d: int                 # variant dosky
    h: int                 # variant držiaka
    options: list          # voliteľné diely, napr. ["part2", "part4"]

    @property
    def assembly_ops(self) -> int:
        """Počet montážnych operácií = počet dielov - 1."""
        return 2 + len(self.options) - 1


class Katalog:
    PARTS = {"part0": (100, "frezovacka", "D"), "part1": (200, "sustruh", "H")}
    TIME_KEYS = {"vyskladnenie": PROG_RETRIEVE, "naskladnenie": PROG_STORE,
                 "kontrola": PROG_INSPECT, "montaz": PROG_ASSEMBLY}
    MAX_VARIANT = 99

    def __init__(self, data: dict, overlay: dict = None, path: str = None):
        self.data = data
        self.path = path
        d = data["dielce"]
        self.letters = dict(data["vyrobok"]["pismena"])          # T -> part2 ...
        self.part_names = {k: v["nazov"] for k, v in d.items()}
        self.magazine_capacity = {
            p: int(d[p].get("kapacita_zasobnika", 20)) for p in self.letters.values()
        }
        linka = data["linka"]
        self.stock_positions = int(linka["sklad"]["pozicie"])
        self.transport_s = parse_time(linka["doprava"]["presun_medzi_stanicami"])
        self.pallets = int(linka["doprava"]["palety"])
        self.programs = {}
        for num, p in data["nc_programy"].items():
            self.programs[int(num)] = {
                "stanica": p["stanica"],
                "nazov": p["nazov"],
                "cas_s": parse_time(p["cas"]),
                "krat_param": bool(p.get("krat_param", False)),
            }
        # varianty vyrábaných dielov: číslo -> {nazov, cas_s, aktivny}
        self.default_time = {p: parse_time(d[p]["cas"]) for p in self.PARTS}
        self.var = {}
        for part, (base, _, _) in self.PARTS.items():
            self.var[part] = {}
            for v in range(1, int(d[part]["varianty"]) + 1):
                prog = self.programs.get(base + v, {})
                self.var[part][v] = {"nazov": prog.get("nazov", f"{self.part_names[part].lower()} "
                                                                 f"variant {v}"),
                                     "cas_s": prog.get("cas_s", self.default_time[part]),
                                     "aktivny": True}
        self.overlay = overlay
        if overlay:
            for part, vs in (overlay.get("varianty") or {}).items():
                self.var[part] = {int(v): {"nazov": str(x["nazov"]), "cas_s": parse_time(x["cas"]),
                                           "aktivny": bool(x.get("aktivny", True))}
                                  for v, x in vs.items()}
            casy = overlay.get("casy") or {}
            for key, prog in self.TIME_KEYS.items():
                if key in casy:
                    self.programs[prog]["cas_s"] = parse_time(casy[key])
            if "doprava" in casy:
                self.transport_s = parse_time(casy["doprava"])
        for part, (base, station, _) in self.PARTS.items():   # NC programy podľa variantov
            for num in [n for n in self.programs if base < n < base + 100]:
                del self.programs[num]
            for v, x in self.var[part].items():
                self.programs[base + v] = {"stanica": station, "nazov": x["nazov"],
                                           "cas_s": x["cas_s"], "krat_param": False}

    # --- varianty --------------------------------------------------------------
    def variants(self, part: str, active_only: bool = False) -> list:
        return sorted(v for v, x in self.var[part].items() if x["aktivny"] or not active_only)

    def times(self) -> dict:
        """Spoločné časy (sim. s) pre editor."""
        t = {k: self.programs[p]["cas_s"] for k, p in self.TIME_KEYS.items()}
        t["doprava"] = self.transport_s
        return t

    @staticmethod
    def overlay_path(path: str) -> Path:
        p = Path(path)
        return p.with_name(p.stem + "_upravy.yaml")

    @classmethod
    def load(cls, path: str) -> "Katalog":
        with open(path, encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
        ov = cls.overlay_path(path)
        overlay = None
        if ov.exists():
            with open(ov, encoding="utf-8") as fh:
                overlay = yaml.safe_load(fh)
        return cls(data, overlay, path)

    def save_overlay(self, var: dict, times: dict) -> Path:
        """Zapíše úpravy (varianty + časy) do <katalog>_upravy.yaml. Vráti cestu."""
        ov = self.overlay_path(self.path)
        body = {"varianty": {part: {int(v): {"nazov": x["nazov"], "cas": fmt_time(x["cas_s"]),
                                             "aktivny": bool(x["aktivny"])}
                                    for v, x in sorted(vs.items())} for part, vs in var.items()},
                "casy": {k: fmt_time(v) for k, v in times.items()}}
        stamp = time.strftime("%Y-%m-%d %H:%M:%S")
        head = ("# " + "=" * 78 + f"\n# FILENAME: {ov.name}\n# VERSION: 1.00.00\n"
                "# AUTHOR: editor katalógu mini-MES (/katalog)\n"
                f"# DATE: {stamp[:10]}\n# LAST_MODIFIED: {stamp[:10]}\n"
                f"# CHANGES: v1.00.00 - FEATURE: úpravy variantov a časov ({stamp})\n"
                "# DESCRIPTION:\n#   Generované editorom katalógu. Varianty a časy tu nahrádzajú tie\n"
                f"#   z {Path(self.path).name}. Zmazanie súboru = pôvodný katalóg.\n"
                "# " + "=" * 78 + "\n\n")
        foot = ("\n# " + "=" * 78 + "\n# " + "=" * 25 + " END OF FILE " + "=" * 40 + "\n# " + "=" * 78 + "\n")
        tmp = ov.with_suffix(".tmp")
        tmp.write_text(head + yaml.safe_dump(body, allow_unicode=True, sort_keys=False) + foot,
                       encoding="utf-8")
        tmp.replace(ov)                                  # atomicky (nikdy polovičný súbor)
        return ov

    # --- programy --------------------------------------------------------------
    @staticmethod
    def prog_mill(variant: int) -> int:
        return 100 + variant

    @staticmethod
    def prog_turn(variant: int) -> int:
        return 200 + variant

    def program_time(self, program: int, param: int = 0):
        """Simulovaný čas operácie v s, alebo None pre neznámy program."""
        p = self.programs.get(program)
        if p is None:
            return None
        return p["cas_s"] * (max(param, 1) if p["krat_param"] else 1)

    # --- kód výrobku -----------------------------------------------------------
    def parse_code(self, code: str) -> ProductSpec:
        code = code.strip().upper()
        m = CODE_RE.match(code)
        if not m:
            raise ValueError(f"Zlý kód výrobku '{code}', čakám napr. D2-H4-T-P")
        d, h = int(m.group(1)), int(m.group(2))
        if d not in self.var["part0"]:
            raise ValueError(f"Doska variant {d} neexistuje (sú: "
                             f"{', '.join(map(str, self.variants('part0')))})")
        if h not in self.var["part1"]:
            raise ValueError(f"Držiak variant {h} neexistuje (sú: "
                             f"{', '.join(map(str, self.variants('part1')))})")
        letters = [x for x in m.group(3).split("-") if x]
        unknown = [x for x in letters if x not in self.letters]
        if unknown:
            raise ValueError(f"Voliteľné diely: {'/'.join(self.letters)}, nie {'/'.join(unknown)}")
        for x in set(letters):                           # opakovanie povolené do kapacity zásobníka
            part = self.letters[x]
            if letters.count(x) > self.magazine_capacity[part]:
                raise ValueError(f"{self.part_names[part]}: najviac "
                                 f"{self.magazine_capacity[part]} ks (kapacita zásobníka)")
        order = list(self.letters)                       # kanonické poradie T, Y, P
        letters.sort(key=order.index)
        canon = f"D{d}-H{h}" + "".join(f"-{x}" for x in letters)
        return ProductSpec(canon, d, h, [self.letters[x] for x in letters])


# ==============================================================================
# END SECTION: 2
# ==============================================================================

# ==============================================================================
# ========================= END OF FILE ========================================
# ==============================================================================
