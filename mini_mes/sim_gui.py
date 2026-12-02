# ==============================================================================
# FILENAME: sim_gui.py
# VERSION: 1.04.00
# AUTHOR: Claude (pre Petra)
# DATE: 2026-11-14
# LAST_MODIFIED: 2026-11-14
# CHANGES: v1.04.00 - FEATURE: [S1][S2] tlačidlo NÚDZOVÝ STOP pre celú linku (prepínač)
# CHANGES: v1.03.00 - FEATURE: [S1][S2] prepínače Porucha / Zaseknutie / Odpojenie s jasným stavom
# CHANGES:           (zapnutý = červený, karta s alarmovým pruhom), voľba Po odstránení poruchy
# CHANGES:           (Dokončiť / Znova / Nepodarok), jednorazovo Reštart PLC a Nepodarok (kontrola)
# CHANGES: v1.02.00 - FEATURE: [S1][S2] posuvník "Čas operácie % katalógu" (time_factor)
# CHANGES:           nahrádza čas pre neznámy program
# CHANGES: v1.01.00 - FEATURE: [S1] handshake v2 – zobrazenie program/param a času operácie
# CHANGES: v1.00.00 - FEATURE: prvá verzia webového GUI simulátora (strana PLC)
# DESCRIPTION:
#   Webový "ovládací panel linky" pre sim_plc.py:
#     - stanice vedľa seba, farba podľa stavu PLC, priebeh práce
#     - živý obsah DB handshake (cmd, order_id, status, ack + surové bajty)
#     - prepínače: porucha, zaseknutie, odpojenie; režim po poruche
#     - jednorazovo: reštart PLC, nepodarok (kontrola)
#     - nastavenie času operácie (% katalógu) a pravdepodobnosti chyby
#     - log udalostí strany PLC
#   GET  /                         stránka
#   GET  /api/sim                  stav staníc + udalosti (JSON)
#   POST /api/sim/{id}/{action}    prepínače: fault | jam | offline; jednorazovo: reboot | scrap
#   POST /api/sim/{id}/fault_mode  {"mode": "finish" | "restart" | "scrap"}
#   POST /api/sim/estop            núdzový stop celej linky (prepínač)
#   POST /api/sim/{id}/params      {"time_factor": 1.5, "error_rate": 0.1}
#   NEROBÍ: logiku stanice (tá je v sim_plc.py), nič nevie o MES.
# USAGE:
#   Spúšťa ho sim_plc.py (predvolene na http://127.0.0.1:8001).
#   app = create_app(stations, events)
# ==============================================================================

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

# ==============================================================================
# SECTION: 1 HTML STRÁNKA
# ==============================================================================

PAGE = """<!DOCTYPE html>
<html lang="sk"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Simulátor linky</title>
<style>
 body{font-family:system-ui,sans-serif;margin:1rem;background:#fafafa;color:#1f2427}
 h1{margin:.2rem 0 1rem}
 .line{display:flex;gap:.4rem;align-items:stretch;overflow-x:auto;padding-bottom:.5rem}
 .arrow{align-self:center;font-size:1.6rem;color:#999}
 .st{flex:1 1 0;min-width:200px;border:3px solid #ccc;border-radius:10px;padding:.6rem;background:#fff}
 .st h3{margin:0 0 .3rem;font-size:1.05rem}
 .badge{display:inline-block;padding:.1rem .5rem;border-radius:6px;font-weight:600;color:#fff;font-size:.85rem}
 .b-idle{background:#7a9a7a}.b-busy{background:#e0a800}.b-done{background:#2e9d46}
 .b-error{background:#d33}.b-porucha{background:#b00}.b-nepodarok{background:#7b3fa0}.b-offline{background:#555}
 .st.busy{border-color:#e0a800}.st.done{border-color:#2e9d46}
 .st.alarm{border-color:#d33;background:#fff4f3}
 .alarmbar{display:none;margin:-.6rem -.6rem .5rem;padding:.35rem .6rem;background:#d33;color:#fff;
  font-weight:700;font-size:.85rem;border-radius:6px 6px 0 0}
 .st.alarm .alarmbar{display:block}
 .bar{height:8px;background:#ddd;border-radius:4px;margin:.4rem 0}
 .bar div{height:100%;background:#e0a800;border-radius:4px;width:0}
 .bar div.paused{background:#d33}
 table{font-family:ui-monospace,monospace;font-size:.82rem;border-collapse:collapse;width:100%}
 td{padding:1px 3px} td:first-child{color:#666}
 .raw{font-family:ui-monospace,monospace;font-size:.72rem;color:#666;margin:.2rem 0}
 .flag{font-size:.8rem;color:#b00;min-height:1em;font-weight:600}
 .sec{font-size:.78rem;color:#666;margin:.55rem 0 .2rem}
 /* prepínače: vypnutý = sivý, zapnutý = celý červený */
 .sw{display:flex;align-items:center;gap:.5rem;width:100%;background:#fff;border:1px solid #c9c9c9;
  border-radius:8px;padding:.32rem .5rem;margin:.18rem 0;cursor:pointer;font-size:.9rem;color:inherit}
 .track{width:38px;height:20px;border-radius:10px;background:#b7b7b7;position:relative;flex:none;transition:background .15s}
 .knob{position:absolute;top:2px;left:2px;width:16px;height:16px;border-radius:50%;background:#fff;
  box-shadow:0 1px 2px rgba(0,0,0,.35);transition:left .15s}
 .swl{flex:1;text-align:left}
 .sws{font-size:.75rem;color:#888;min-width:4.6em;text-align:right}
 .sw[aria-checked="true"]{border-color:#d33;background:#d33;color:#fff}
 .sw[aria-checked="true"] .track{background:#8f0d0d}
 .sw[aria-checked="true"] .knob{left:20px}
 .sw[aria-checked="true"] .sws{color:#fff;font-weight:700}
 /* režim po poruche */
 .seg{display:flex;border:1px solid #666;border-radius:8px;overflow:hidden}
 .seg button{flex:1;border:0;border-right:1px solid #666;background:#fff;padding:.32rem .2rem;font-size:.8rem;cursor:pointer}
 .seg button:last-child{border-right:0}
 .seg button.sel{background:#2b3135;color:#fff;font-weight:600}
 /* jednorazové akcie */
 .once{display:flex;gap:.3rem}
 .once button{flex:1;background:#fff;border:1px dashed #555;border-radius:6px;padding:.3rem;font-size:.82rem;cursor:pointer}
 .once button:active{background:#eee}
 label{display:block;font-size:.8rem;margin-top:.35rem} input[type=range]{width:100%}
 #log{font-family:ui-monospace,monospace;font-size:.85rem;background:#fff;border:1px solid #ddd;
      border-radius:8px;padding:.5rem;max-height:260px;overflow-y:auto}
 button:focus-visible{outline:3px solid #2f6f9f;outline-offset:2px}
 .top{display:flex;align-items:center;gap:1.5rem;flex-wrap:wrap;margin-bottom:1rem}
 .top h1{margin:0}
 .estop{width:92px;height:92px;border-radius:50%;border:6px solid #e8c200;background:#c8102e;color:#fff;
  font-weight:800;font-size:.8rem;line-height:1.1;cursor:pointer;box-shadow:0 4px 0 #7d0a1c}
 .estop[aria-pressed="true"]{box-shadow:0 1px 0 #7d0a1c;transform:translateY(3px);
  outline:4px solid #c8102e;outline-offset:4px}
</style></head><body>
<div class="top"><h1>Simulátor linky <small style="font-weight:normal;color:#888">(strana PLC)</small></h1>
 <button class="estop" id="estop" onclick="estop()" aria-pressed="false">NÚDZOVÝ STOP</button></div>
<div class="line" id="line"></div>
<h2>Udalosti PLC</h2><div id="log"></div>
<script>
let built = false;
const STATUS = ['idle','busy','done','error','porucha','nepodarok'];
const MODES = {finish:'Dokončiť', restart:'Znova', scrap:'Nepodarok'};

function sw(id, kind, label){
  return `<button class="sw" role="switch" aria-checked="false" id="sw-${kind}-${id}"
    onclick="act('${id}','${kind}')"><span class="track"><span class="knob"></span></span>
    <span class="swl">${label}</span><span class="sws" id="sws-${kind}-${id}">vypnuté</span></button>`;
}

function card(st){
  const modes = Object.entries(MODES).filter(([m]) => m!=='scrap' || st.can_scrap)
    .map(([m,l]) => `<button data-m="${m}" onclick="mode('${st.id}','${m}')">${l}</button>`).join('');
  return `<div class="st" id="c-${st.id}">
   <div class="alarmbar" id="a-${st.id}"></div>
   <h3>${st.name} <span class="badge" id="b-${st.id}"></span></h3>
   <div>Úloha: <b id="o-${st.id}">-</b> · port ${st.port}</div>
   <div class="bar"><div id="p-${st.id}"></div></div>
   <table>
    <tr><td>cmd</td><td id="d-cmd-${st.id}"></td></tr>
    <tr><td>order_id</td><td id="d-oid-${st.id}"></td></tr>
    <tr><td>status</td><td id="d-st-${st.id}"></td></tr>
    <tr><td>ack</td><td id="d-ack-${st.id}"></td></tr>
    <tr><td>program</td><td id="d-prg-${st.id}"></td></tr>
    <tr><td>param</td><td id="d-par-${st.id}"></td></tr>
   </table>
   <div class="raw" id="r-${st.id}"></div>
   <div class="flag" id="f-${st.id}"></div>
   <div class="sec">Prepínače</div>
   ${sw(st.id,'fault','Porucha')}${sw(st.id,'jam','Zaseknutie')}${sw(st.id,'offline','Odpojenie')}
   <div class="sec">Po odstránení poruchy</div>
   <div class="seg" id="seg-${st.id}">${modes}</div>
   <div class="sec">Jednorazovo</div>
   <div class="once"><button onclick="act('${st.id}','reboot')">Reštart PLC</button>
    ${st.id==='kontrola' ? `<button onclick="act('${st.id}','scrap')">Nepodarok</button>` : ''}</div>
   <label>Čas operácie: <b id="wl-${st.id}"></b> % katalógu
    <input type="range" min="25" max="300" step="5" id="w-${st.id}"
     oninput="document.getElementById('wl-${st.id}').textContent=this.value"
     onchange="params('${st.id}')"></label>
   <label>Pravdepodobnosť chyby: <b id="el-${st.id}"></b> %
    <input type="range" min="0" max="100" step="5" id="e-${st.id}"
     oninput="document.getElementById('el-${st.id}').textContent=this.value"
     onchange="params('${st.id}')"></label>
  </div>`;
}

function build(stations){
  document.getElementById('line').innerHTML =
    stations.map(card).join('<div class="arrow">→</div>');
  for(const st of stations){
    document.getElementById(`w-${st.id}`).value = Math.round(st.time_factor*100);
    document.getElementById(`wl-${st.id}`).textContent = Math.round(st.time_factor*100);
    document.getElementById(`e-${st.id}`).value = Math.round(st.error_rate*100);
    document.getElementById(`el-${st.id}`).textContent = Math.round(st.error_rate*100);
  }
  built = true;
}

function setSw(id, kind, on, onText){
  const b = document.getElementById(`sw-${kind}-${id}`);
  b.setAttribute('aria-checked', on ? 'true' : 'false');
  document.getElementById(`sws-${kind}-${id}`).textContent = on ? onText : 'vypnuté';
}

function update(st){
  const shown = st.offline ? 'offline' : st.status;
  const alarms = [];
  if(st.estop) alarms.push('NÚDZOVÝ STOP');
  if(st.fault) alarms.push('PORUCHA – stroj stojí');
  if(st.jammed) alarms.push('ZASEKNUTÁ – ignoruje štart');
  if(st.offline) alarms.push('ODPOJENÁ – PLC nekomunikuje');
  const c = document.getElementById(`c-${st.id}`);
  c.className = 'st ' + (alarms.length ? 'alarm' : shown);
  document.getElementById(`a-${st.id}`).textContent = alarms.join(' · ');
  const b = document.getElementById(`b-${st.id}`);
  b.className = `badge b-${shown}`; b.textContent = shown;
  const active = st.status_code === 1 || (st.status_code === 4 && st.paused);
  document.getElementById(`o-${st.id}`).textContent = active ? st.order_id : '-';
  const p = document.getElementById(`p-${st.id}`);
  p.style.width = `${Math.round(st.progress*100)}%`; p.className = st.paused ? 'paused' : '';
  document.getElementById(`d-cmd-${st.id}`).textContent = st.cmd + (st.cmd===1 ? ' (štart)' : '');
  document.getElementById(`d-oid-${st.id}`).textContent = st.order_id;
  document.getElementById(`d-st-${st.id}`).textContent = `${st.status_code} (${STATUS[st.status_code] ?? '?'})`;
  document.getElementById(`d-ack-${st.id}`).textContent = st.ack;
  document.getElementById(`d-prg-${st.id}`).textContent = st.program +
    (active ? ` (${Math.round(st.op_time_sim_s)} s)` : '');
  document.getElementById(`d-par-${st.id}`).textContent = st.param;
  document.getElementById(`r-${st.id}`).textContent = `DB: ${st.raw}`;
  const flags = [];
  if(st.paused) flags.push('operácia pozastavená');
  if(st.scrap_next) flags.push('ďalšia operácia skončí nepodarkom');
  document.getElementById(`f-${st.id}`).textContent = flags.join(' · ');
  setSw(st.id, 'fault', st.fault, 'ZAPNUTÁ');
  setSw(st.id, 'jam', st.jammed, 'ZAPNUTÉ');
  setSw(st.id, 'offline', st.offline, 'ODPOJENÁ');
  document.querySelectorAll(`#seg-${st.id} button`).forEach(x =>
    x.classList.toggle('sel', x.dataset.m === st.fault_mode));
}

async function refresh(){
  try{
    const r = await fetch('/api/sim'); const s = await r.json();
    if(!built) build(s.stations);
    const es = document.getElementById('estop');
    es.setAttribute('aria-pressed', s.estop ? 'true' : 'false');
    es.textContent = s.estop ? 'UVOĽNIŤ N-STOP' : 'NÚDZOVÝ STOP';
    s.stations.forEach(update);
    document.getElementById('log').innerHTML =
      s.events.map(e=>`<div>${e.time} <b>${e.station}</b> ${e.msg}</div>`).join('');
  }catch(e){ /* simulátor práve nebeží */ }
}
async function estop(){ await fetch('/api/sim/estop',{method:'POST'}); refresh(); }
async function act(id, action){ await fetch(`/api/sim/${id}/${action}`,{method:'POST'}); refresh(); }
async function mode(id, m){
  await fetch(`/api/sim/${id}/fault_mode`,{method:'POST',headers:{'Content-Type':'application/json'},
                                          body:JSON.stringify({mode:m})});
  refresh();
}
async function params(id){
  const body = {time_factor: parseFloat(document.getElementById(`w-${id}`).value)/100,
                error_rate: parseFloat(document.getElementById(`e-${id}`).value)/100};
  await fetch(`/api/sim/${id}/params`,{method:'POST',headers:{'Content-Type':'application/json'},
                                       body:JSON.stringify(body)});
  refresh();
}
refresh(); setInterval(refresh, 500);
</script></body></html>"""

# ==============================================================================
# END SECTION: 1
# ==============================================================================

# ==============================================================================
# SECTION: 2 APLIKÁCIA A API
# ==============================================================================

class ParamsIn(BaseModel):
    time_factor: float
    error_rate: float


class ModeIn(BaseModel):
    mode: str


def create_app(stations: list, events) -> FastAPI:
    """stations = zoznam SimStation, events = EventLog (zo sim_plc.py)."""
    by_id = {st.id: st for st in stations}
    app = FastAPI(title="Simulátor linky")

    def get(sid: str):
        st = by_id.get(sid)
        if st is None:
            raise HTTPException(status_code=404, detail=f"Neznáma stanica: {sid}")
        return st

    @app.get("/", response_class=HTMLResponse)
    def index():
        return PAGE

    @app.get("/api/sim")
    def state():
        return {"stations": [st.snapshot() for st in stations],
                "estop": any(st.estop for st in stations),
                "events": events.items()}

    @app.post("/api/sim/estop")
    def estop():
        on = not any(st.estop for st in stations)       # prepínač pre celú linku
        for st in stations:
            st.set_estop(on)
        return {"estop": on}

    @app.post("/api/sim/{sid}/params")
    def params(sid: str, body: ParamsIn):
        st = get(sid)
        st.set_params(body.time_factor, body.error_rate)
        return st.snapshot()

    @app.post("/api/sim/{sid}/fault_mode")
    def fault_mode(sid: str, body: ModeIn):
        st = get(sid)
        try:
            st.set_fault_mode(body.mode)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        return st.snapshot()

    @app.post("/api/sim/{sid}/{action}")
    def action(sid: str, action: str):
        st = get(sid)
        try:
            if action == "fault":              # prepínač
                st.set_fault(not st.fault)
            elif action == "jam":              # prepínač
                st.set_jammed(not st.jammed)
            elif action == "offline":          # prepínač
                st.set_offline(not st.offline)
            elif action == "reboot":           # jednorazovo
                st.reboot()
            elif action == "scrap":            # jednorazovo
                st.scrap()
            else:
                raise HTTPException(status_code=400, detail=f"Neznáma akcia: {action}")
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        return st.snapshot()

    return app

# ==============================================================================
# END SECTION: 2
# ==============================================================================

# ==============================================================================
# ========================= END OF FILE ========================================
# ==============================================================================
