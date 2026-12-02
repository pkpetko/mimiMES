#!/usr/bin/env python3
# ==============================================================================
# FILENAME: optimizer.py
# VERSION: 1.00.00
# AUTHOR: Claude (pre Petra)
# DATE: 2026-11-14
# LAST_MODIFIED: 2026-11-14
# CHANGES: v1.00.00 - FEATURE: rýchly model linky (diskrétna simulácia dispečingu MES) a hľadanie
# CHANGES:           poradia zákaziek (cieľ: najkratší celkový čas / vážený čas podľa priority),
# CHANGES:           predikcia koncov zákaziek a porovnanie s FIFO a Prioritou
# DESCRIPTION:
#   Optimalizátor poradia zákaziek pre mini-MES.
#   capture(engine)   - snímka stavu výroby z DB (+ réžia handshake na operáciu) (úlohy, zvyšné operácie, sklad, zásobníky,
#                       palety, bežiace operácie) v simulovaných sekundách
#   simulate(state, rank) - rýchly model linky: rovnaké pravidlá ako dispečing MES
#                       (stanica berie prvú pripravenú operáciu podľa poradia zákaziek,
#                       blokovanie: diely, polotovary, zásobníky, palety, voľná pozícia skladu,
#                       doprava medzi stanicami, neskoré priradenie dielov k zákazkám)
#   optimize(state, objective) - začne z FIFO a Priority, potom lokálne hľadanie
#                       (výmeny a presuny zákaziek v poradí) v časovom limite
#   Cieľ "makespan" = najkratší celkový čas; "priority" = vážený súčet časov dokončenia
#   (váha priorita 1 = 16, 2 = 8, 3 = 4, 4 = 2, 5 = 1).
#   NEROBÍ: poruchy, nepodarky a náhodu (predikcia je ideálny priebeh), poradie
#   jednotlivých operácií mimo poradia zákaziek.
# USAGE:
#   from optimizer import capture, optimize
#   state = capture(engine); res = optimize(state, "makespan", budget_s=1.5)
#   res["seq"] -> [id zákaziek v poradí], res["plans"]["opt"|"fifo"|"priority"]
# ==============================================================================

import heapq
import itertools
import math
import time
from collections import Counter, defaultdict

from katalog import PROG_ASSEMBLY, PROG_RETRIEVE, PROG_STORE

# ==============================================================================
# SECTION: 1 KONŠTANTY
# ==============================================================================

PRIO_WEIGHT = {1: 16, 2: 8, 3: 4, 4: 2, 5: 1}
OBJECTIVES = {"makespan": "najkratší celkový čas", "priority": "priorita (vážený čas)"}
ACTIVE = ("waiting", "transport", "running", "error")
INF = math.inf

# ==============================================================================
# END SECTION: 1
# ==============================================================================

# ==============================================================================
# SECTION: 2 SNÍMKA STAVU
# ==============================================================================


def capture(engine) -> dict:
    """Snímka stavu výroby (volať mimo db.lock – zámok si vezme sama). Časy v sim. s."""
    kat = engine.kat
    with engine.db.lock:
        now_real = time.time()
        now = engine.sim(now_real)
        q = engine.db.q
        orders = {o["id"]: {"id": o["id"], "code": o["code"], "qty": o["qty"],
                            "prio": o["priority"], "created": engine.sim(o["t_created"])}
                  for o in q("SELECT * FROM orders WHERE status != 'done'")}
        units = {u["id"]: u["order_id"] for u in q("SELECT id, order_id FROM units")}
        codes = {u["id"]: u["code"] for u in q("SELECT id, code FROM units")}
        jobs = []
        for j in q("SELECT * FROM jobs WHERE status IN ('waiting','transport','running','error') "
                   "ORDER BY id"):
            ops = q("SELECT * FROM ops WHERE job_id=? AND idx>=? ORDER BY idx", (j["id"], j["step"]))
            job = {"id": j["id"], "kind": j["kind"], "variant": j["variant"],
                   "unit": j["unit_id"], "order": units.get(j["unit_id"]) or j["for_order"] or 0,
                   "pallets": j["pallets"], "step": j["step"],
                   "ready": max(engine.sim(j["t_ready"]) or now, now),
                   "ops": [{"idx": o["idx"], "station": o["station"], "program": o["program"],
                            "arg": o["arg"], "param": o["param"], "status": o["status"],
                            "elapsed": ((now_real - o["t_start"]) * engine.scale
                                        if o["status"] == "running" and o["t_start"] else 0.0)}
                           for o in ops]}
            if j["kind"] == "assembly":
                spec = kat.parse_code(codes[j["unit_id"]])
                job.update(d=f"part0:D{spec.d}", h=f"part1:H{spec.h}",
                           options=list(spec.options), asm=spec.assembly_ops)
            jobs.append(job)
        avail, reserved = Counter(), Counter()
        free = 0
        for s in q("SELECT * FROM stock"):
            if s["job_id"]:
                continue                                  # zamknutá pozícia (prebieha operácia)
            if s["item"] is None:
                free += 1
            elif s["unit_id"] and s["item"].startswith("part"):
                reserved[(s["unit_id"], s["item"])] += 1  # držiak rezervovaný pre kus
            elif not s["unit_id"]:
                avail[s["item"]] += 1
        mags = {m["part"]: m["qty"] for m in q("SELECT * FROM magazines")}
        pallets = q("SELECT COALESCE(SUM(pallets), 0) AS n FROM jobs")[0]["n"]
    return {"now": now, "orders": orders, "jobs": jobs, "avail": avail, "reserved": reserved,
            "free": free, "mags": mags, "pallets": pallets, "pallets_total": kat.pallets,
            "transport": kat.transport_s, "stations": [st.id for st in engine.stations],
            "names": {st.id: st.name for st in engine.stations},
            "times": {p: kat.program_time(p, 1) for p in kat.programs},
            "times_x": {p: v["krat_param"] for p, v in kat.programs.items()},
            # réžia handshake na operáciu (štart -> busy, done -> ack -> idle) v sim. s
            "overhead": 3 * engine.poll_s * engine.scale}

# ==============================================================================
# END SECTION: 2
# ==============================================================================

# ==============================================================================
# SECTION: 3 MODEL LINKY
# ==============================================================================


def _dur(state, op) -> float:
    base = state["times"].get(op["program"]) or 0.0
    return (base * (max(op["param"] or 0, 1) if state["times_x"].get(op["program"]) else 1)
            + state.get("overhead", 0.0))


def simulate(state: dict, rank: dict, keep_bars: bool = False) -> dict:
    """Diskrétna simulácia zvyšku výroby pri poradí zákaziek rank {order_id: poradie}.
    Vráti koniec každej zákazky (sim. s, INF = nedokončí), celkový čas a príp. pruhy."""
    now = state["now"]
    big = len(rank) + 1
    rk = lambda o: (rank.get(o, big), o)
    avail = Counter(state["avail"])
    reserved = Counter(state["reserved"])
    free, mags = state["free"], dict(state["mags"])
    pallets, ptotal, tr = state["pallets"], state["pallets_total"], state["transport"]
    jobs = [dict(j, ops=[dict(o) for o in j["ops"]], pos=0) for j in state["jobs"]]

    # neskoré priradenie dielov: výrobné úlohy kryjú potrebu zákaziek v poradí rank
    demand = defaultdict(list)
    for j in jobs:
        if j["kind"] == "assembly":
            idxs = {o["idx"] for o in j["ops"] if o["status"] != "done"}
            for need_idx, item in ((0, j["d"]), (1, j["h"])):
                if need_idx in idxs and not (need_idx == 1 and 0 not in idxs):
                    demand[item].append(j["order"])
    for item in demand:
        demand[item].sort(key=rk)
    pj = defaultdict(list)
    for j in jobs:
        if j["kind"] != "assembly":
            item = f"part0:D{j['variant']}" if j["kind"] == "part0" else f"part1:H{j['variant']}"
            pj[item].append(j)
    for item, lst in pj.items():
        lst.sort(key=lambda j: (-j["step"], j["id"]))
        rest = demand.get(item, [])[avail[item]:]
        for j, o in itertools.zip_longest(lst, rest):
            if j is None:
                break
            j["order"] = o if o is not None else -1      # -1 = navyše (na koniec)

    left = Counter(j["order"] for j in jobs if j["kind"] == "assembly")
    done_at = {o: now for o in state["orders"] if left[o] == 0}
    busy = {}                                   # stanica -> (koniec, job, op)
    events = []                                 # (čas, poradie, typ, stanica)
    seq = itertools.count()
    bars = []
    for j in jobs:                              # bežiace operácie zo snímky
        op = j["ops"][0]
        if op["status"] == "running":
            end = now + max(_dur(state, op) - op["elapsed"], 1.0)
            busy[op["station"]] = (end, j, op)
            heapq.heappush(events, (end, next(seq), "end", op["station"]))
            if keep_bars:
                bars.append(_bar(j, op, now, end))
    for j in jobs:
        if j["ready"] > now:
            heapq.heappush(events, (j["ready"], next(seq), "ready", None))

    def blocker(j, op):
        nonlocal pallets
        if op["idx"] == 0 and j["pos"] == 0:
            need = 2 if j["kind"] == "assembly" else 1
            if j["kind"] == "assembly":
                if avail[j["d"]] < 1:
                    return True
                if reserved[(j["unit"], j["h"])] < 1 and avail[j["h"]] < 1:
                    return True
                if any(mags.get(p, 0) < c for p, c in Counter(j["options"]).items()):
                    return True
            if pallets - j["pallets"] + need > ptotal:
                return True
        prog = op["program"]
        if prog == PROG_RETRIEVE:
            arg = op["arg"] or ""
            if arg in ("blank0", "blank1"):
                return avail[arg] < 1
            if j["kind"] == "assembly" and op["idx"] == 1:
                return reserved[(j["unit"], j["h"])] < 1 and avail[j["h"]] < 1
        elif prog == PROG_STORE:
            return free < 1
        elif prog == PROG_ASSEMBLY:
            return any(mags.get(p, 0) < c for p, c in Counter(j["options"]).items())
        return False

    def start(j, op, t):
        nonlocal free, pallets
        prog = op["program"]
        if op["idx"] == 0 and j["pos"] == 0:
            need = 2 if j["kind"] == "assembly" else 1
            pallets += need - j["pallets"]
            j["pallets"] = need
        if prog == PROG_RETRIEVE:
            arg = op["arg"] or ""
            if arg in ("blank0", "blank1"):
                avail[arg] -= 1
            elif j["kind"] == "assembly" and op["idx"] == 0:
                avail[j["d"]] -= 1
                if reserved[(j["unit"], j["h"])] < 1:
                    avail[j["h"]] -= 1
                    reserved[(j["unit"], j["h"])] += 1
            elif j["kind"] == "assembly":
                reserved[(j["unit"], j["h"])] -= 1
        elif prog == PROG_STORE:
            free -= 1
        elif prog == PROG_ASSEMBLY:
            for p in j["options"]:
                mags[p] -= 1
        end = t + _dur(state, op)
        busy[op["station"]] = (end, j, op)
        heapq.heappush(events, (end, next(seq), "end", op["station"]))
        if keep_bars:
            bars.append(_bar(j, op, t, end))

    def finish(station, t):
        nonlocal free, pallets
        _, j, op = busy.pop(station)
        prog = op["program"]
        if prog == PROG_RETRIEVE:
            free += 1
        elif prog == PROG_STORE:
            if op["arg"] and op["arg"].startswith("part"):
                avail[op["arg"]] += 1
        elif prog == PROG_ASSEMBLY:
            pallets -= 1
            j["pallets"] = 1
        j["pos"] += 1
        if j["pos"] < len(j["ops"]):
            nxt = j["ops"][j["pos"]]
            j["ready"] = t + (tr if nxt["station"] != op["station"] else 0.0)
            if j["ready"] > t:
                heapq.heappush(events, (j["ready"], next(seq), "ready", None))
        else:
            pallets -= j["pallets"]
            j["pallets"] = 0
            j["done"] = True
            if j["kind"] == "assembly":
                left[j["order"]] -= 1
                if left[j["order"]] == 0:
                    done_at[j["order"]] = t

    t = now
    order_key = lambda j: (rk(j["order"]), j["id"])
    while True:
        for st in state["stations"]:                    # dispečing ako v MES
            if st in busy:
                continue
            cands = [j for j in jobs if not j.get("done") and j["ops"][j["pos"]]["station"] == st
                     and j["ready"] <= t and j["ops"][j["pos"]]["status"] != "running"]
            for j in sorted(cands, key=order_key):
                op = j["ops"][j["pos"]]
                if not blocker(j, op):
                    start(j, op, t)
                    break
        if not events:
            break
        t, _, kind, st = heapq.heappop(events)
        if kind == "end":
            finish(st, t)
        while events and events[0][0] <= t + 1e-9:      # súčasné udalosti spolu
            _, _, k2, s2 = heapq.heappop(events)
            if k2 == "end":
                finish(s2, t)
    finish_t = {o: done_at.get(o, INF) for o in state["orders"]}
    return {"finish": finish_t, "makespan": max(finish_t.values(), default=now), "bars": bars,
            "now": now}


def _bar(j, op, start, end) -> dict:
    return {"station": op["station"], "start": start, "end": end, "kind": j["kind"],
            "variant": j["variant"], "status": "done", "order": max(j["order"], 0),
            "unit": j["unit"], "job": j["id"], "program": op["program"], "param": op["param"]}

# ==============================================================================
# END SECTION: 3
# ==============================================================================

# ==============================================================================
# SECTION: 4 OPTIMALIZÁCIA
# ==============================================================================


def score(state: dict, res: dict, objective: str) -> tuple:
    """Menšie = lepšie. Nedokončené zákazky (INF) sú vždy horšie."""
    now, orders = state["now"], state["orders"]
    fin = res["finish"]
    unfinished = sum(1 for v in fin.values() if v == INF)
    flow = {o: (v - now if v != INF else 1e9) for o, v in fin.items()}
    weighted = sum(PRIO_WEIGHT.get(orders[o]["prio"], 1) * f for o, f in flow.items())
    mk = res["makespan"] - now if res["makespan"] != INF else 1e9
    if objective == "priority":
        return (unfinished, weighted, mk)
    return (unfinished, mk, weighted)


def _rank(seq: list) -> dict:
    return {o: i for i, o in enumerate(seq)}


def summary(state: dict, res: dict, seq: list) -> dict:
    now, orders = state["now"], state["orders"]
    fin = res["finish"]
    return {"seq": seq,
            "finish": {o: (None if v == INF else v) for o, v in fin.items()},
            "makespan": None if res["makespan"] == INF else res["makespan"],
            "weighted": sum(PRIO_WEIGHT.get(orders[o]["prio"], 1) * (v - now)
                            for o, v in fin.items() if v != INF),
            "unfinished": [o for o, v in fin.items() if v == INF],
            "bars": res["bars"]}


def optimize(state: dict, objective: str = "makespan", budget_s: float = 1.5,
             max_evals: int = 3000) -> dict:
    """Poradie zákaziek s najlepším cieľom. Vráti plány opt / fifo / priority a štatistiku."""
    if objective not in OBJECTIVES:
        raise ValueError("Cieľ: makespan alebo priority")
    orders = state["orders"]
    fifo = sorted(orders)
    prio = sorted(orders, key=lambda o: (orders[o]["prio"], o))
    cache = {}
    t0 = time.monotonic()

    def ev(seq):
        key = tuple(seq)
        if key not in cache:
            cache[key] = score(state, simulate(state, _rank(seq)), objective)
        return cache[key]

    best = min((fifo, prio), key=ev)
    best_s = ev(best)
    improved = True
    while improved and time.monotonic() - t0 < budget_s and len(cache) < max_evals:
        improved = False
        n = len(best)
        moves = [(i, k) for i in range(n) for k in range(n) if i != k]
        for i, k in moves:                              # presun zákazky i na miesto k
            if time.monotonic() - t0 >= budget_s or len(cache) >= max_evals:
                break
            cand = best[:i] + best[i + 1:]
            cand.insert(k, best[i])
            s = ev(cand)
            if s < best_s:
                best, best_s, improved = cand, s, True
                break
    plans = {}
    for name, seq in (("opt", best), ("fifo", fifo), ("priority", prio)):
        plans[name] = summary(state, simulate(state, _rank(seq), keep_bars=True), seq)
    return {"objective": objective, "now": state["now"], "seq": best, "plans": plans,
            "evals": len(cache), "time_s": time.monotonic() - t0,
            "orders": {o: {"code": v["code"], "qty": v["qty"], "prio": v["prio"]}
                       for o, v in orders.items()}}

# ==============================================================================
# END SECTION: 4
# ==============================================================================

# ==============================================================================
# ========================= END OF FILE ========================================
# ==============================================================================
