# ==============================================================================
# FILENAME: plan.py
# VERSION: 1.00.00
# AUTHOR: Claude (pre Petra)
# DATE: 2026-11-14
# LAST_MODIFIED: 2026-11-14
# CHANGES: v1.00.00 - FEATURE: stránka /plan – predikované Ganttove diagramy (optimalizované, FIFO,
# CHANGES:           priorita) z výsledku optimalizátora a tabuľka porovnania
# DESCRIPTION:
#   HTML stránka predikcie plánu. Používa Gantt, farby a tooltip z report.py, aby
#   predikcia a skutočný priebeh vyzerali rovnako. Časy sú od okamihu výpočtu plánu.
#   NEROBÍ: výpočet (ten je v optimizer.py), automatické obnovovanie stránky.
# USAGE:
#   from plan import build_plan_page
#   html = build_plan_page(engine.plan_view(bars=True))
# ==============================================================================

import time

from katalog import fmt_time
from report import CSS, MAX_SLOTS, TIP_JS, esc, gantt_svg

# ==============================================================================
# SECTION: 1 STRÁNKA PREDIKCIE
# ==============================================================================

PLAN_NAMES = (("opt", "Optimalizované poradie"), ("fifo", "Poradie zadania (FIFO)"),
              ("priority", "Podľa priority"))


def _t(v) -> str:
    return "nedokončí" if v is None else "+" + fmt_time(v)


def build_plan_page(view: dict) -> str:
    res = view.get("result")
    head = ('<!DOCTYPE html><html lang="sk"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>mini-MES – predikcia plánu</title><style>{CSS}</style></head>'
            '<body><div class="viz-root"><h1>Predikcia plánu</h1>')
    if not res:
        return head + ('<p class="sub">Zatiaľ nie je čo plánovať – zadaj zákazky a na stránke MES '
                       'klikni <b>Prepočítať plán</b>.</p></div></body></html>')
    orders = res["orders"]
    ids = sorted(orders, key=int)
    slot = {int(o): (f"var(--s{i + 1})" if i < MAX_SLOTS else "var(--other)") for i, o in enumerate(ids)}
    ink = {int(o): ("#0b0b0b" if i == 3 or i >= MAX_SLOTS else "#ffffff") for i, o in enumerate(ids)}
    slot[0], ink[0] = "var(--other)", "#0b0b0b"
    olist = [{"id": int(o), "code": orders[o]["code"]} for o in ids]
    plans = res["plans"]

    rows = []
    for o in ids:
        cells = "".join(f'<td class="num">{_t(plans[k]["finish"].get(o))}</td>' for k, _ in PLAN_NAMES)
        pos = res["seq"].index(int(o)) + 1 if int(o) in res["seq"] else "–"
        rows.append(f'<tr><td><span class="chip" style="background:{slot[int(o)]}"></span>Z{o}</td>'
                    f'<td>{orders[o]["qty"]}× {esc(orders[o]["code"])}</td>'
                    f'<td class="num">{orders[o]["prio"]}</td><td class="num">{pos}</td>{cells}</tr>')
    mk = "".join(f'<td class="num"><b>{_t(plans[k]["makespan"])}</b></td>' for k, _ in PLAN_NAMES)
    wt = "".join(f'<td class="num">{fmt_time(plans[k]["weighted"] / 16)}</td>' for k, _ in PLAN_NAMES)
    table = (f'<table><thead><tr><th>Zákazka</th><th>Výrobok</th><th class="num">Priorita</th>'
             f'<th class="num">Poradie</th>' +
             "".join(f'<th class="num">{n}{" (aktívna)" if k == res["strategy"] else ""}</th>'
                     for k, n in PLAN_NAMES) +
             f'</tr></thead><tbody>{"".join(rows)}'
             f'<tr><td colspan="4"><b>Koniec všetkého</b></td>{mk}</tr>'
             f'<tr><td colspan="4">Vážený čas (priorita 1 = 16×) / 16</td>{wt}</tr></tbody></table>')

    charts = []
    span = max((b["end"] for p in plans.values() for b in p["bars"]), default=1.0)  # spoločná os
    for k, name in PLAN_NAMES:
        p = plans[k]
        a = {"makespan": max(span, 1.0), "bars": p["bars"], "slot": slot, "ink": ink}
        order_txt = " → ".join(f"Z{o}" for o in p["seq"])
        charts.append(f'<h2>{name}{" – aktívna stratégia" if k == res["strategy"] else ""}</h2>'
                      f'<div class="card"><p class="note">Poradie zákaziek: {order_txt} · koniec '
                      f'{_t(p["makespan"])}</p>{gantt_svg(a, olist)}</div>')
    sub = (f'Cieľ: {esc(res["objective_name"])} · prepočítané {time.strftime("%H:%M:%S", time.localtime(res["t"]))} '
           f'({esc(res["reason"])}) · vyskúšaných poradí {res["evals"]} za {res["calc_s"]:.2f} s · '
           'časy od okamihu výpočtu, ideálny priebeh bez porúch')
    return (head + f'<p class="sub">{sub}</p><div class="card">{table}</div>' + "".join(charts) +
            f'</div><div id="tip"></div><script>{TIP_JS}</script></body></html>')

# ==============================================================================
# END SECTION: 1
# ==============================================================================

# ==============================================================================
# ========================= END OF FILE ========================================
# ==============================================================================
