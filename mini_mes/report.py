#!/usr/bin/env python3
# ==============================================================================
# FILENAME: report.py
# VERSION: 1.02.01
# AUTHOR: Claude (pre Petra)
# DATE: 2026-11-14
# LAST_MODIFIED: 2026-11-14
# CHANGES: v1.02.01 - FIX: [S5] pôvod dielov kusu bez dielov: "–" namiesto "None"
# CHANGES: v1.02.00 - FEATURE: [S2][S5] log výroby v reporte: varovania a alarmy + celý log (rozbaľovací)
# CHANGES: v1.01.00 - FEATURE: [S3][S4][S5] diely vyrábané na sklad (bez kusu, farba podľa zákazky,
# CHANGES:           pre ktorú potrebu vznikli), priorita v protokole
# CHANGES: v1.00.02 - FIX: [S2] cesta k DB cez Path.as_uri() (Windows cesty C:\...)
# CHANGES: v1.00.01 - FIX: [S3] po doprave sa použije dôvod čakania (nie vždy "v rade")
# CHANGES: v1.00.00 - FEATURE: prvá verzia reportu behu (súhrn, Gantt, vyťaženie, protokol,
# CHANGES:           čakanie, materiál) ako samostatná HTML stránka
# DESCRIPTION:
#   Z databázy mini-MES (mes.sqlite) vytvorí jednu HTML stránku bez externých
#   knižníc (funguje offline):
#     - súhrn: celkový čas, hotové kusy, výkon ks/h, úzke hrdlo
#     - Ganttov diagram: riadky = stanice, pruhy = operácie, farba = zákazka
#     - vyťaženie staníc, protokol zákaziek, dôvody čakania, spotreba materiálu
#   Časy sú simulované (reálny čas x time_scale), počítané od prvej zákazky.
#   Databázu len číta, MES môže počas generovania bežať.
#   NEROBÍ: export do PDF/XLSX, porovnanie viacerých behov.
# USAGE:
#   python report.py [--config config.yaml] [-o report.html]
#   alebo živý na http://127.0.0.1:8000/report (web.py)
#   from report import build_report; html = build_report("mes.sqlite", "katalog.yaml")
# EXIT CODES:
#   0 = report zapísaný, 1 = chyba (DB/konfigurácia)
# ==============================================================================

import argparse
import html
import sqlite3
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import yaml

from katalog import PROG_ASSEMBLY, PROG_RETRIEVE, Katalog, fmt_time

# ==============================================================================
# SECTION: 1 KONŠTANTY A FARBY
# ==============================================================================

# Poradie riadkov v Gantte = poradie technológie
STATIONS = [("sklad", "Sklad"), ("frezovacka", "Frézovačka"), ("sustruh", "Sústruh"),
            ("kontrola", "Kontrola"), ("montaz", "Montáž")]
KIND_NAMES = {"part0": "Doska", "part1": "Držiak", "assembly": "Montáž"}
MAX_SLOTS = 8          # kategorické farby; 9. a ďalšia zákazka = "ďalšie" (sivá), nikdy cyklus

# Validovaná referenčná paleta (dataviz skill, palette.md), svetlý / tmavý režim
CSS = """
.viz-root{color-scheme:light;
 --surface-1:#fcfcfb;--plane:#f9f9f7;--text-primary:#0b0b0b;--text-secondary:#52514e;
 --muted:#898781;--grid:#e1e0d9;--axis:#c3c2b7;--ring:rgba(11,11,11,.10);
 --s1:#2a78d6;--s2:#eb6834;--s3:#1baf7a;--s4:#eda100;--s5:#e87ba4;--s6:#008300;--s7:#6250d6;--s8:#e34948;
 --other:#b5b4ad;--crit:#d03b3b}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])) .viz-root{color-scheme:dark;
 --surface-1:#1a1a19;--plane:#0d0d0d;--text-primary:#f0efec;--text-secondary:#c3c2b7;
 --muted:#898781;--grid:#2c2c2a;--axis:#383835;--ring:rgba(255,255,255,.10);
 --s1:#3987e5;--s2:#d95926;--s3:#199e70;--s4:#c98500;--s5:#d55181;--s6:#0ca30c;--s7:#9085e9;--s8:#e66767;
 --other:#5f5e59;--crit:#e66767}}
body{margin:0;background:var(--plane)}
.viz-root{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--text-primary);
 background:var(--plane);padding:1.2rem;max-width:1200px;margin:0 auto}
h1{margin:0 0 .2rem;font-size:1.5rem} h2{font-size:1.1rem;margin:1.6rem 0 .5rem}
.sub{color:var(--text-secondary);margin:0 0 1rem}
.card{background:var(--surface-1);border:1px solid var(--ring);border-radius:10px;padding:1rem}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:.7rem}
.tile .lbl{color:var(--text-secondary);font-size:.85rem}
.tile .val{font-size:1.6rem;font-weight:600;margin-top:.2rem;font-variant-numeric:tabular-nums}
.tile .det{color:var(--muted);font-size:.8rem;margin-top:.1rem}
.legend{display:flex;flex-wrap:wrap;gap:.4rem 1rem;margin:.2rem 0 .6rem;font-size:.85rem;
 color:var(--text-secondary)}
.chip{display:inline-block;width:12px;height:12px;border-radius:3px;vertical-align:-1px;margin-right:.35rem}
svg text{font-family:inherit}
table{border-collapse:collapse;width:100%;font-size:.9rem;font-variant-numeric:tabular-nums}
th{color:var(--text-secondary);font-weight:500;text-align:left}
td,th{padding:.35rem .5rem;border-bottom:1px solid var(--grid);vertical-align:top}
td.num,th.num{text-align:right}
.note{color:var(--muted);font-size:.8rem;margin-top:.5rem}
#tip{position:fixed;pointer-events:none;background:var(--surface-1);color:var(--text-primary);
 border:1px solid var(--ring);border-radius:8px;padding:.45rem .6rem;font-size:.82rem;
 box-shadow:0 4px 14px rgba(0,0,0,.15);display:none;max-width:320px;line-height:1.35;z-index:10}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:1rem}
@media(max-width:850px){.cols{grid-template-columns:1fr}}
table.log td{font-size:.82rem}
tr.lv-VAROVANIE td{background:rgba(237,161,0,.12)}tr.lv-ALARM td{background:rgba(208,59,59,.14);font-weight:600}
details{margin-top:.8rem}summary{cursor:pointer;color:var(--text-secondary)}
"""

TIP_JS = """
const tip=document.getElementById('tip');
document.querySelectorAll('[data-tip]').forEach(el=>{
 el.addEventListener('mousemove',e=>{tip.innerHTML=el.dataset.tip;tip.style.display='block';
  const x=Math.min(e.clientX+14,innerWidth-tip.offsetWidth-8);
  const y=Math.min(e.clientY+14,innerHeight-tip.offsetHeight-8);
  tip.style.left=x+'px';tip.style.top=y+'px';});
 el.addEventListener('mouseleave',()=>tip.style.display='none');});
"""

# ==============================================================================
# END SECTION: 1
# ==============================================================================

# ==============================================================================
# SECTION: 2 NAČÍTANIE DÁT
# ==============================================================================


def load(db_path: str) -> dict:
    """Načíta všetky tabuľky (len na čítanie)."""
    uri = Path(db_path).resolve().as_uri() + "?mode=ro"     # funguje aj s Windows cestou
    conn = sqlite3.connect(uri, uri=True, timeout=5)
    conn.row_factory = sqlite3.Row
    q = lambda sql: [dict(r) for r in conn.execute(sql)]
    data = {
        "meta": {r["key"]: r["value"] for r in q("SELECT * FROM meta")},
        "orders": q("SELECT * FROM orders ORDER BY id"),
        "units": q("SELECT * FROM units ORDER BY id"),
        "jobs": q("SELECT * FROM jobs ORDER BY id"),
        "ops": q("SELECT * FROM ops ORDER BY job_id, idx"),
        "events": q("SELECT * FROM events ORDER BY job_id, t"),
        "stock": q("SELECT * FROM stock ORDER BY pos"),
        "magazines": q("SELECT * FROM magazines"),
    }
    try:                                   # DB pred v1.08 nemá tabuľku prodlog
        data["log"] = q("SELECT * FROM prodlog ORDER BY id")
    except sqlite3.OperationalError:
        data["log"] = []
    conn.close()
    return data


def esc(s) -> str:
    return html.escape(str(s), quote=True)


# ==============================================================================
# END SECTION: 2
# ==============================================================================

# ==============================================================================
# SECTION: 3 VÝPOČTY
# ==============================================================================


def analyze(d: dict, kat: Katalog) -> dict:
    now = time.time()
    scale = float(d["meta"].get("time_scale", 1))
    orders, units, jobs = d["orders"], d["units"], d["jobs"]
    t0 = min((o["t_created"] for o in orders), default=float(d["meta"].get("t0", now)))
    S = lambda t: (t - t0) * scale                       # reálny -> sim. sekundy od 1. zákazky
    finished = [u["t_finished"] for u in units if u["t_finished"]]
    running = any(u["status"] != "done" for u in units)
    t_end = now if running else max(finished, default=t0)
    makespan = max(S(t_end), 1e-9)

    # farba podľa zákazky (pevné poradie slotov, 9.+ = ďalšie)
    slot = {o["id"]: (f"var(--s{i + 1})" if i < MAX_SLOTS else "var(--other)")
            for i, o in enumerate(orders)}
    ink = {o["id"]: ("#0b0b0b" if i == 3 or i >= MAX_SLOTS else "#ffffff")   # žltá/sivá -> tmavý text
           for i, o in enumerate(orders)}
    slot[0], ink[0] = "var(--other)", "#0b0b0b"           # diel bez zákazky (stará DB)

    job_by_id = {j["id"]: j for j in jobs}
    unit_by_id = {u["id"]: u for u in units}

    # operácie pre Gantt
    bars = []
    for op in d["ops"]:
        if op["t_start"] is None:
            continue
        job = job_by_id[op["job_id"]]
        unit = unit_by_id.get(job["unit_id"])          # diel vyrábaný na sklad nemá kus
        end = op["t_finished"] or now
        bars.append({"station": op["station"], "start": S(op["t_start"]), "end": S(end),
                     "order": unit["order_id"] if unit else (job.get("for_order") or 0),
                     "unit": unit["id"] if unit else None, "job": job["id"],
                     "kind": job["kind"], "variant": job["variant"], "program": op["program"],
                     "param": op["param"], "status": op["status"], "arg": op["arg"]})

    # vyťaženie
    util = []
    for sid, name in STATIONS:
        mine = [b for b in bars if b["station"] == sid]
        busy = sum(b["end"] - b["start"] for b in mine)
        avg = busy / len(mine) if mine else 0
        util.append({"id": sid, "name": name, "busy": busy, "n": len(mine),
                     "pct": busy / makespan * 100, "avg": avg})
    bottleneck = max(util, key=lambda u: u["pct"]) if bars else None

    # čakanie z histórie udalostí
    waits = defaultdict(lambda: [0.0, set()])
    ev_by_job = defaultdict(list)
    for e in d["events"]:
        ev_by_job[e["job_id"]].append(e)
    for jid, evs in ev_by_job.items():
        job = job_by_id.get(jid)
        if job is None:
            continue
        stop = job["t_finished"] or now
        for i, e in enumerate(evs):
            t_next = evs[i + 1]["t"] if i + 1 < len(evs) else stop
            if t_next <= e["t"]:
                continue
            parts = []
            if e["status"] == "transport":
                tr_end = min(max(e["t_ready"] or e["t"], e["t"]), t_next)
                parts.append(("doprava medzi stanicami", e["t"], tr_end))
                reason = (e["note"] or "v rade pred stanicou").split(" (treba")[0]
                parts.append((reason, tr_end, t_next))
            elif e["status"] == "waiting":
                reason = (e["note"] or "v rade pred stanicou").split(" (treba")[0]
                parts.append((reason, e["t"], t_next))
            elif e["status"] == "error":
                parts.append(("porucha – čaká na reset", e["t"], t_next))
            for reason, a, b in parts:
                if b > a:
                    waits[reason][0] += (b - a) * scale
                    waits[reason][1].add(jid)
    waits = sorted(((r, v[0], len(v[1])) for r, v in waits.items() if v[0] >= 1),
                   key=lambda x: -x[1])

    # spotreba materiálu
    used = Counter()
    for op in d["ops"]:
        if op["status"] != "done":
            continue
        if op["program"] == PROG_RETRIEVE and op["arg"] in ("blank0", "blank1"):
            used[op["arg"]] += 1
        if op["program"] == PROG_ASSEMBLY:
            code = unit_by_id[job_by_id[op["job_id"]]["unit_id"]]["code"]
            for part in kat.parse_code(code).options:
                used[part] += 1
    stock = Counter()
    for s in d["stock"]:
        if s["item"]:
            stock[s["item"]] += 1

    done_units = sum(1 for u in units if u["status"] == "done")
    return {"S": S, "scale": scale, "makespan": makespan, "running": running, "bars": bars,
            "util": util, "bottleneck": bottleneck, "waits": waits, "used": used, "stock": stock,
            "slot": slot, "ink": ink, "done_units": done_units, "units_total": len(units),
            "rate": done_units / (makespan / 3600) if done_units else 0.0}


# ==============================================================================
# END SECTION: 3
# ==============================================================================

# ==============================================================================
# SECTION: 4 GRAFY (SVG)
# ==============================================================================


def nice_step(total_s: float) -> int:
    for step in (30, 60, 120, 300, 600, 900, 1800, 3600, 7200):
        if total_s / step <= 12:
            return step
    return 14400


def gantt_svg(a: dict, orders: list) -> str:
    W, left, right, top, row_h, bar_h = 1100, 96, 16, 10, 34, 20
    pw = W - left - right
    span = a["makespan"]
    x = lambda s: left + s / span * pw
    H = top + row_h * len(STATIONS) + 28
    order_code = {o["id"]: o["code"] for o in orders}
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Ganttov diagram staníc">',
           '<defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" '
           'patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="6" '
           'stroke="var(--text-primary)" stroke-width="2"/></pattern></defs>']
    step = nice_step(span)
    t = 0
    while t <= span + 1e-6:                               # mriežka a os času
        xx = x(t)
        out.append(f'<line x1="{xx:.1f}" y1="{top}" x2="{xx:.1f}" y2="{H - 24}" '
                   f'stroke="var(--grid)" stroke-width="1"/>')
        out.append(f'<text x="{xx:.1f}" y="{H - 8}" font-size="11" fill="var(--muted)" '
                   f'text-anchor="middle">{fmt_time(t)}</text>')
        t += step
    for r, (sid, name) in enumerate(STATIONS):
        y = top + r * row_h
        out.append(f'<text x="{left - 10}" y="{y + row_h / 2 + 4:.1f}" font-size="12.5" '
                   f'fill="var(--text-secondary)" text-anchor="end">{name}</text>')
        out.append(f'<line x1="{left}" y1="{y + row_h:.1f}" x2="{W - right}" y2="{y + row_h:.1f}" '
                   f'stroke="var(--grid)" stroke-width="1"/>')
        for b in (b for b in a["bars"] if b["station"] == sid):
            bx, bw = x(b["start"]), max(x(b["end"]) - x(b["start"]) - 1, 1.5)   # 1 px medzera
            by = y + (row_h - bar_h) / 2
            what = KIND_NAMES[b["kind"]] + ("" if b["kind"] == "assembly" else
                                            (" D" if b["kind"] == "part0" else " H") + str(b["variant"]))
            err = b["status"] == "error"
            if err:
                bw = max(bw, 8)                    # aj okamžitá chyba musí byť viditeľná
            tipt = (f"<b>Zákazka {b['order']}</b> · {esc(order_code.get(b['order'], ''))}<br>" +
                    (f"kus {b['unit']}" if b["unit"] else "diel na sklad") +
                    f" · úloha {b['job']} ({esc(what)})<br>"
                    f"program {b['program']}" + (f", param {b['param']}" if b["param"] else "") +
                    f"<br>{fmt_time(b['start'])} – {fmt_time(b['end'])} "
                    f"({fmt_time(b['end'] - b['start'])})" +
                    ("<br><b>CHYBA / nepodarok</b>" if err else "") +
                    ("<br>prebieha" if b["status"] == "running" else ""))
            out.append(f'<g data-tip="{esc(tipt)}"><rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" '
                       f'height="{bar_h}" rx="3" fill="{a["slot"][b["order"]]}"/>')
            if err:
                out.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bar_h}" '
                           f'rx="3" fill="url(#hatch)" opacity=".55" stroke="var(--crit)" '
                           f'stroke-width="1.5"/>')
            if bw >= 26:
                out.append(f'<text x="{bx + bw / 2:.1f}" y="{by + bar_h / 2 + 4:.1f}" font-size="11" '
                           f'text-anchor="middle" fill="{a["ink"][b["order"]]}" '
                           f'pointer-events="none">Z{b["order"]}</text>')
            out.append("</g>")
    out.append(f'<line x1="{left}" y1="{top}" x2="{left}" y2="{H - 24}" stroke="var(--axis)"/>')
    out.append("</svg>")
    return "".join(out)


def hbar_svg(rows: list, value_key: str, label_fn, tip_fn, max_value: float = None) -> str:
    """Vodorovné pruhy jednej série (jedna farba), popis hodnoty na konci pruhu."""
    W, left, right, row_h, bar_h = 560, 190, 120, 30, 16
    vmax = max_value or max((r[value_key] for r in rows), default=1) or 1
    pw = W - left - right
    H = row_h * len(rows) + 6
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img">']
    for i, r in enumerate(rows):
        y = i * row_h + 3
        w = max(r[value_key] / vmax * pw, 2)
        out.append(f'<g data-tip="{esc(tip_fn(r))}">'
                   f'<text x="{left - 8}" y="{y + bar_h / 2 + 4:.1f}" font-size="12" '
                   f'fill="var(--text-secondary)" text-anchor="end">{esc(r["label"])}</text>'
                   f'<rect x="{left}" y="{y}" width="{w:.1f}" height="{bar_h}" rx="3" fill="var(--s1)"/>'
                   f'<text x="{left + w + 6:.1f}" y="{y + bar_h / 2 + 4:.1f}" font-size="12" '
                   f'fill="var(--text-primary)">{esc(label_fn(r))}</text></g>')
    out.append(f'<line x1="{left}" y1="0" x2="{left}" y2="{H}" stroke="var(--axis)"/></svg>')
    return "".join(out)


# ==============================================================================
# END SECTION: 4
# ==============================================================================

# ==============================================================================
# SECTION: 5 HTML REPORT
# ==============================================================================


def pct(v: float) -> str:
    return f"{v:.1f}".replace(".", ",") + " %"


def build_report(db_path: str, katalog_path: str = "katalog.yaml") -> str:
    d = load(db_path)
    kat = Katalog.load(katalog_path)
    a = analyze(d, kat)
    S = a["S"]
    orders, units = d["orders"], d["units"]
    seed = d["meta"].get("seed", "?")
    status_txt = "prebieha" if a["running"] else "dokončené"
    bn = a["bottleneck"]

    tiles = [
        ("Celkový čas", fmt_time(a["makespan"]), f"{status_txt} · od prvej zákazky"),
        ("Hotové kusy", f"{a['done_units']} / {a['units_total']}", f"{len(orders)} zákaziek"),
        ("Výkon", f"{a['rate']:.1f}".replace(".", ",") + " ks/h", "hotové kusy / celkový čas"),
        ("Úzke hrdlo", bn["name"] if bn else "-",
         f"{pct(bn['pct'])} · priem. operácia {fmt_time(bn['avg'])}" if bn else ""),
    ]
    tiles_html = "".join(f'<div class="card tile"><div class="lbl">{esc(l)}</div>'
                         f'<div class="val">{esc(v)}</div><div class="det">{esc(t)}</div></div>'
                         for l, v, t in tiles)

    legend = "".join(
        f'<span><span class="chip" style="background:{a["slot"][o["id"]]}"></span>'
        f'Z{o["id"]} · {o["qty"]}× {esc(o["code"])}</span>' for o in orders[:MAX_SLOTS])
    if len(orders) > MAX_SLOTS:
        legend += ('<span><span class="chip" style="background:var(--other)"></span>'
                   f'ďalšie zákazky ({len(orders) - MAX_SLOTS})</span>')

    util_rows = [dict(u, label=u["name"]) for u in a["util"]]
    util_svg = hbar_svg(
        util_rows, "pct",
        lambda r: pct(r["pct"]) + (" · úzke hrdlo" if bn and r["id"] == bn["id"] else ""),
        lambda r: f"<b>{r['name']}</b><br>{r['n']} operácií, spolu {fmt_time(r['busy'])}"
                  f"<br>priemer {fmt_time(r['avg'])}", max_value=100)

    # protokol zákaziek
    prot = []
    for o in orders:
        us = [u for u in units if u["order_id"] == o["id"]]
        fin = [fmt_time(S(u["t_finished"])) for u in sorted(us, key=lambda u: u["t_finished"] or 9e18)
               if u["t_finished"]]
        lead = fmt_time((o["t_finished"] - o["t_created"]) * a["scale"]) if o["t_finished"] else "–"
        src = "<br>".join(f"kus {u['id']}: doska {esc(u['src0'] or '–')}, držiak {esc(u['src1'] or '–')}"
                          for u in us)
        prot.append(f'<tr><td>Z{o["id"]}</td><td>{esc(o["code"])}</td><td class="num">{o["qty"]}</td>'
                    f'<td class="num">{o.get("priority", 3)}</td>'
                    f'<td class="num">{fmt_time(S(o["t_created"]))}</td>'
                    f'<td>{", ".join(fin) or "–"}</td><td class="num">{lead}</td>'
                    f'<td><small>{src}</small></td></tr>')

    # čakanie
    if a["waits"]:
        wrows = [{"label": r, "sec": s, "jobs": n} for r, s, n in a["waits"]]
        wait_html = hbar_svg(wrows, "sec", lambda r: f"{fmt_time(r['sec'])} · {r['jobs']} úl.",
                             lambda r: f"<b>{esc(r['label'])}</b><br>spolu {fmt_time(r['sec'])} "
                                       f"cez {r['jobs']} úloh")
    else:
        wait_html = '<p class="note">Bez záznamov o čakaní.</p>'

    # materiál
    names = kat.part_names
    mat = [("Polotovar dosky", a["used"]["blank0"], a["stock"]["blank0"], ""),
           ("Polotovar držiaka", a["used"]["blank1"], a["stock"]["blank1"], "")]
    for m in d["magazines"]:
        mat.append((names[m["part"]] + " (zásobník)", a["used"][m["part"]], m["qty"], f" / {m['capacity']}"))
    mat_rows = "".join(f'<tr><td>{esc(n)}</td><td class="num">{u}</td><td class="num">{s}{c}</td></tr>'
                       for n, u, s, c in mat)
    rest = sorted((k, v) for k, v in a["stock"].items() if not k.startswith("blank"))
    stock_rows = "".join(f'<tr><td>{esc(k)}</td><td class="num">{v}</td></tr>' for k, v in rest)
    free = sum(1 for s in d["stock"] if not s["item"])

    # log výroby
    def log_rows(rows):
        return "".join(f'<tr class="lv-{esc(x["level"])}"><td class="num">{fmt_time(S(x["t"]))}</td>'
                       f'<td class="num">{time.strftime("%H:%M:%S", time.localtime(x["t"]))}</td>'
                       f'<td>{esc(x["level"])}</td><td>{esc(x["src"] or "")}</td><td>{esc(x["msg"])}</td></tr>'
                       for x in rows)
    warn = [x for x in d["log"] if x["level"] != "INFO"]
    log_head = ('<thead><tr><th class="num">Sim. čas</th><th class="num">Čas</th><th>Úroveň</th>'
                '<th>Zdroj</th><th>Správa</th></tr></thead>')
    log_html = (f'<table class="log">{log_head}<tbody>{log_rows(warn)}</tbody></table>' if warn
                else '<p class="note">Bez varovaní a alarmov.</p>')
    log_html += (f'<details><summary>Celý log ({len(d["log"])} záznamov)</summary>'
                 f'<table class="log">{log_head}<tbody>{log_rows(d["log"])}</tbody></table></details>'
                 if d["log"] else '<p class="note">Log je prázdny (databáza pred verziou 1.08).</p>')

    return f"""<!DOCTYPE html>
<html lang="sk"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>mini-MES – report behu (seed {esc(seed)})</title><style>{CSS}</style></head>
<body><div class="viz-root">
<h1>Report behu mini-MES</h1>
<p class="sub">Seed {esc(seed)} · zrýchlenie {a['scale']:g}× · simulovaný čas od prvej zákazky ·
vytvorené {time.strftime('%d.%m.%Y %H:%M')}</p>
<div class="tiles">{tiles_html}</div>

<h2>Ganttov diagram staníc</h2>
<div class="card"><div class="legend">{legend}
<span><span class="chip" style="background:repeating-linear-gradient(45deg,var(--text-secondary) 0 2px,transparent 2px 5px);border:1px solid var(--muted)"></span>šrafované = chyba / nepodarok</span></div>
{gantt_svg(a, orders)}
<p class="note">Pruh = operácia na stanici, farba = zákazka (Z#). Podrž myš nad pruhom pre detail.</p></div>

<div class="cols">
<div><h2>Vyťaženie staníc</h2><div class="card">{util_svg}
<p class="note">Čistý čas operácií / celkový čas behu.</p></div></div>
<div><h2>Čakanie úloh</h2><div class="card">{wait_html}
<p class="note">Súčet cez všetky úlohy (bežia súbežne, preto môže presiahnuť celkový čas).</p></div></div>
</div>

<h2>Protokol zákaziek</h2>
<div class="card"><table><thead><tr><th>#</th><th>Výrobok</th><th class="num">Ks</th><th class="num">Priorita</th>
<th class="num">Zadaná</th><th>Kusy hotové</th><th class="num">Priebežný čas</th><th>Pôvod dielov</th></tr></thead>
<tbody>{''.join(prot)}</tbody></table></div>

<div class="cols">
<div><h2>Materiál</h2><div class="card"><table><thead><tr><th>Položka</th>
<th class="num">Spotreba</th><th class="num">Zostatok</th></tr></thead><tbody>{mat_rows}</tbody></table></div></div>
<div><h2>Sklad na konci <small>(voľné {free} / {len(d['stock'])})</small></h2><div class="card">
<table><tbody>{stock_rows or '<tr><td>bez dielov a výrobkov</td></tr>'}</tbody></table></div></div>
</div>

<h2>Log výroby – varovania a alarmy</h2>
<div class="card">{log_html}
<p class="note">Celý priebeh je aj v súbore logs/vyroba_RRRRMMDD.log.</p></div>
</div><div id="tip"></div><script>{TIP_JS}</script></body></html>"""


# ==============================================================================
# END SECTION: 5
# ==============================================================================

# ==============================================================================
# SECTION: 6 CLI
# ==============================================================================


def main() -> int:
    ap = argparse.ArgumentParser(description="Report behu mini-MES (HTML)")
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("-o", "--out", default="report.html")
    args = ap.parse_args()
    try:
        with open(args.config, encoding="utf-8") as fh:
            cfg = yaml.safe_load(fh)
        page = build_report(cfg["mes"]["db_path"], cfg["mes"].get("katalog", "katalog.yaml"))
    except (OSError, KeyError, sqlite3.Error, ValueError) as exc:
        print(f"Chyba: {exc}", file=sys.stderr)
        return 1
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write(page)
    print(f"Report zapísaný: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# ==============================================================================
# END SECTION: 6
# ==============================================================================

# ==============================================================================
# ========================= END OF FILE ========================================
# ==============================================================================
