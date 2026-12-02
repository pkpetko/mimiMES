#!/usr/bin/env python3
# ==============================================================================
# FILENAME: web.py
# VERSION: 1.11.00
# AUTHOR: Claude (pre Petra)
# DATE: 2026-11-14
# LAST_MODIFIED: 2026-11-14
# CHANGES: v1.11.00 - FEATURE: [S1] odkaz Katalóg, expedícia hotových výrobkov (všetky / po zákazke),
# CHANGES:           inventúra aj počas výroby, konfigurátor len z aktívnych variantov (obnoví sa po zmene)
# CHANGES: v1.11.00 - FEATURE: [S2] GET /katalog, /api/katalog (+ variant, times, reset), POST /api/ship
# CHANGES: v1.10.01 - FIX: [S1] konfigurátor výrobku prepisoval onchange všetkých <select> na stránke
# CHANGES:           (stratégia, cieľ plánu, filter logu sa neodoslali a skočili späť)
# CHANGES: v1.10.00 - FEATURE: [S1] stratégia Optimalizované, cieľ plánu, Prepočítať plán, panel Plán a
# CHANGES:           predikcia (poradie, predikované konce: optimalizované / FIFO / priorita)
# CHANGES: v1.10.00 - FEATURE: [S2] GET/POST /api/plan, GET /plan (Gantt predikcie), objective v /api/control
# CHANGES: v1.09.00 - FEATURE: [S1] panel Nová simulácia: sklad Auto (náhodne, seed) / Manuál (počty);
# CHANGES:           úprava pozície skladu klikom (inventúra pri zastavenej výrobe)
# CHANGES: v1.09.00 - FEATURE: [S2] POST /api/reset s "stock" (počty), POST /api/stock/{pos}
# CHANGES: v1.08.00 - FEATURE: [S1] alarm "linka stojí" s príčinami, polotovary v potrebe dielov
# CHANGES:           (+ naskladniť chýbajúce), log výroby s filtrom a stiahnutím súboru
# CHANGES: v1.08.00 - FEATURE: [S2] GET /api/log, GET /api/log/files, GET /log/{súbor}
# CHANGES: v1.07.00 - FEATURE: [S1] ovládací panel (Auto/Manuál, Štart/Stop, stratégia), priorita pri
# CHANGES:           zadaní a v tabuľke zákaziek, potreba dielov, úlohy na sklad
# CHANGES: v1.07.00 - FEATURE: [S2] POST /api/control, POST /api/orders/{id}/priority, priority v zákazke
# CHANGES: v1.06.00 - FEATURE: [S1] stanica zobrazuje poruchu / nereaguje; [S2] uvoľnenie stanice
# CHANGES:           zrušené (rozbehne sa sama)
# CHANGES: v1.05.01 - FEATURE: [S1] zablokovaná stanica + tlačidlo Uvoľniť; [S2] POST /api/stations/{id}/release
# CHANGES: v1.05.00 - FEATURE: [S1] odkaz na velín; [S2] GET /linka a /api/linka (velín linky)
# CHANGES: v1.04.00 - FEATURE: [S1] mriežka skladu 6x8, zásobníky ako pruhy, Nová simulácia (seed),
# CHANGES:           odkaz na report
# CHANGES: v1.04.00 - FEATURE: [S2] GET /report (report.py), POST /api/reset
# CHANGES: v1.03.01 - FEATURE: [S1] konfigurátor: počet kusov voliteľných dielov (0–9) namiesto zaškrtávacích políčok
# CHANGES: v1.03.00 - FEATURE: [S1] konfigurátor výrobku (D/H/T/Y/P, kusy), úlohy s operáciami,
# CHANGES:           sklad (súhrn), zásobníky, sim. čas, palety
# CHANGES: v1.03.00 - FEATURE: [S2] API pre úlohy, zásobníky a polotovary; reset úlohy
# CHANGES:           nahrádza reset zákazky
# CHANGES: v1.01.00 - FEATURE: [S1][S2] reset chybnej zákazky (API + tlačidlo v UI)
# CHANGES: v1.00.00 - FEATURE: prvá verzia webového UI a REST API mini-MES
# DESCRIPTION:
#   Spustí MES engine a webové rozhranie (FastAPI):
#     GET  /                          stránka MES
#     GET  /api/state                 stanice, zákazky, úlohy, sklad, zásobníky (JSON)
#     POST /api/orders                {"code": "D2-H4-T-P", "qty": 3, "priority": 1} -> zákazka
#     POST /api/orders/{id}/priority  {"priority": 1..5}
#     POST /api/control               {"mode": "auto|manual", "running": true|false,
#                                      "strategy": "fifo|priority|opt",
#                                      "objective": "makespan|priority"} (každé pole voliteľné)
#     POST /api/jobs/{id}/reset       chybnú úlohu vráti do výroby
#     POST /api/magazines/{part}/refill   doplní zásobník (part2/part3/part4)
#     POST /api/stock/blanks          {"part": "part0", "count": 5} -> polotovary
#     POST /api/reset                 {"seed": 42} -> nová simulácia, sklad náhodne (zmaže zákazky
#                                     a históriu); {"seed": 42, "stock": {"blank0": 10, "part0:D2": 3,
#                                     "product:D2-H1": 1}} -> sklad ručne (položky od pozície 1)
#     POST /api/stock/{pos}           {"item": "part1:H3" | null} -> úprava pozície (pri Stop)
#     GET  /report                    report behu (Gantt, vyťaženie, protokol) – report.py
#     GET  /linka                     velín linky na projektor (linka.py)
#     GET  /api/linka                 dáta velína (JSON)
#     GET  /api/log?limit=200&level=INFO|VAROVANIE|ALARM   log výroby (najnovšie prvé)
#     GET  /api/log/files             zoznam denných súborov logu
#     GET  /api/plan[?bars=true]      výsledok optimalizátora (poradie, predikcia, porovnanie, pruhy)
#     POST /api/plan                  prepočítať plán teraz (vráti výsledok)
#     GET  /plan                      Gantt predikcie (optimalizované / FIFO / priorita)
#     GET  /katalog                   editor variantov a časov; GET /api/katalog = dáta
#     POST /api/katalog/variant       {"part": "part0", "v": null|3, "nazov": "...", "cas": "5:38",
#                                     "aktivny": true} -> nový / upravený variant
#     DELETE /api/katalog/variant/{part}/{v}   zmaže nepoužitý variant
#     POST /api/katalog/times         {"vyskladnenie": "0:30", "montaz": "0:48", "doprava": "0:20", ...}
#     POST /api/katalog/reset         zruší úpravy (pôvodný katalog.yaml)
#     POST /api/ship                  {"order_id": null|3} -> expedícia hotových výrobkov zo skladu
#     GET  /log/vyroba_RRRRMMDD.log   stiahnutie súboru logu
#   NEROBÍ: prihlasovanie, úpravy/mazanie zákaziek.
# USAGE:
#   python web.py [--config config.yaml]
#   potom v prehliadači http://127.0.0.1:8000
# EXIT CODES:
#   0 = ukončené, 1 = chyba konfigurácie
# ==============================================================================

import argparse
import logging
import sys
from contextlib import asynccontextmanager
from typing import Optional

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel

from mes_core import MesEngine, load_config
from linka import LINKA_PAGE
from katalog_page import KATALOG_PAGE
from plan import build_plan_page
from report import build_report

log = logging.getLogger("web")

# ==============================================================================
# SECTION: 1 HTML STRÁNKA
# ==============================================================================

PAGE = """<!DOCTYPE html>
<html lang="sk"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>mini-MES</title>
<style>
 body{font-family:system-ui,sans-serif;margin:1rem;max-width:1250px}
 h1{margin:.2rem 0} h2{margin:1.2rem 0 .4rem;font-size:1.1rem}
 .top{display:flex;gap:1.5rem;align-items:baseline;flex-wrap:wrap}
 .clock{font-family:ui-monospace,monospace;font-size:1.2rem}
 .box{border:1px solid #ccc;border-radius:8px;padding:.6rem;margin:.4rem 0}
 .stations{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:.6rem}
 .st{border:1px solid #ccc;border-radius:8px;padding:.5rem;font-size:.9rem}
 .st b{display:block;margin-bottom:.2rem}
 .IDLE{background:#eef7ee}.BUSY,.STARTING{background:#fff6dd}
 .FINISHING{background:#e8f0ff}.OFFLINE{background:#f3f3f3;color:#888}
 .st.FAULT{background:#fde7e6;border-color:#d03b3b}
 .blk{color:#b8322c;font-weight:600;margin-top:.3rem}
 table{border-collapse:collapse;width:100%;font-size:.9rem}
 td,th{border-bottom:1px solid #ddd;padding:.25rem;text-align:left;vertical-align:top}
 .op{display:inline-block;padding:0 .3rem;margin:1px;border-radius:4px;font-size:.8em;background:#eee}
 .o-running{background:#ffd966}.o-done{background:#b6e3b6}.o-error{background:#f4a3a3}
 .s-error{color:#c00;font-weight:600}.s-done{color:#2e7d32}.s-scrapped{color:#999}
 .note{color:#a15c00;font-size:.85em}
 .cols{display:grid;grid-template-columns:2fr 1fr;gap:1rem}
 button,select,input{font-size:.95rem;padding:.25rem .5rem}
 @media(max-width:800px){.cols{grid-template-columns:1fr}}
 .grid{display:grid;grid-template-columns:repeat(8,1fr);gap:3px}
 .cell{aspect-ratio:1.25;border-radius:4px;font-size:.68rem;display:flex;flex-direction:column;
  align-items:center;justify-content:center;line-height:1.1;border:2px solid transparent;
  background:#f1f0ec;color:#898781}
 .cell .p{font-size:.6rem;opacity:.75}
 .c-blank{background:#d9d6cc;color:#0b0b0b}.c-part0{background:#2a78d6;color:#fff}
 .c-part1{background:#eb6834;color:#fff}.c-product{background:#008300;color:#fff}
 .c-res{border-color:#0b0b0b;border-style:dashed}.c-lock{border-color:#eda100;border-style:solid}
 .glegend{display:flex;flex-wrap:wrap;gap:.3rem .8rem;font-size:.78rem;color:#52514e;margin:.4rem 0}
 .glegend i{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:.3rem;vertical-align:-1px}
 .mag{display:grid;grid-template-columns:5.5em 1fr 4em auto;gap:.5rem;align-items:center;margin:.3rem 0;font-size:.9rem}
 .track{height:10px;background:#e1e0d9;border-radius:5px;overflow:hidden}
 .fill{height:100%;background:#2a78d6;border-radius:5px}
 .fill.low{background:#d03b3b}
 .ctl{display:flex;gap:1.2rem;align-items:center;flex-wrap:wrap;border:2px solid #b9beba;border-radius:10px;
  padding:.6rem .8rem;margin:.6rem 0;background:#f4f5f3}
 .ctl .lbl{font-size:.85rem;color:#555}
 .seg{display:inline-flex;border:1px solid #555;border-radius:8px;overflow:hidden;vertical-align:middle}
 .seg button{border:0;border-right:1px solid #555;background:#fff;padding:.35rem .8rem;cursor:pointer}
 .seg button:last-child{border-right:0}
 .seg button.sel{background:#2b3135;color:#fff;font-weight:600}
 .run{font-size:1.05rem;font-weight:700;padding:.55rem 1.2rem;border-radius:8px;border:2px solid;cursor:pointer;min-width:15em}
 .run.on{background:#26ad48;border-color:#1b7f35;color:#fff}
 .run.off{background:#fff;border-color:#b8322c;color:#b8322c}
 .prio{font-size:.9rem;padding:.1rem .2rem}
 .short{color:#b8322c;font-weight:700}
 #simbox summary{cursor:pointer} .simrow{display:flex;gap:.8rem;align-items:center;flex-wrap:wrap;margin:.5rem 0}
 .sgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:.3rem 1.2rem;max-width:1000px}
 .sgrid label{display:flex;justify-content:space-between;gap:.4rem;align-items:center;font-size:.9rem;white-space:nowrap}
 .sgrid input{flex:0 0 4.5em;width:4.5em}
 .cell{cursor:pointer}.cell.sel{outline:3px solid #0b0b0b;outline-offset:1px}
 .posed{border:1px solid #b9beba;border-radius:8px;padding:.5rem;margin:.4rem 0;background:#f4f5f3;font-size:.9rem}
 .plantab{width:auto;min-width:60%;margin:.4rem 0}.plantab td,.plantab th{padding:.2rem .7rem}
 .plantab .best{font-weight:700;color:#1b7f35}.plantab .act{background:#eef4ea}
 .alarm{display:none;background:#b8322c;color:#fff;border-radius:10px;padding:.6rem .9rem;margin:.6rem 0}
 .alarm b{font-size:1.1rem}.alarm ul{margin:.3rem 0 0 1.2rem;padding:0}.alarm .hint{color:#ffe1dc}
 tr.blank td{background:#f6f5f1} tr.blank:first-of-type td{border-top:2px solid #b9beba}
 .logbar{display:flex;gap:1rem;align-items:center;flex-wrap:wrap;margin:.3rem 0}
 .logwrap{max-height:22rem;overflow:auto;border:1px solid #ddd;border-radius:6px}
 .log td{font-size:.82rem;white-space:nowrap}.log td.m{white-space:normal}
 .lv-VAROVANIE td{background:#fff4dc}.lv-ALARM td{background:#fde2df;font-weight:600}
</style></head><body>
<div class="top"><h1>mini-MES</h1>
 <span>Sim. čas: <span class="clock" id="clock">-</span> (<span id="scale"></span>×)</span>
 <span>Palety: <b id="pallets">-</b></span>
 <span>Seed: <b id="seedv">-</b></span>
 <a href="/linka" target="_blank">Velín linky</a>
 <a href="/report" target="_blank">Report behu</a>
 <a href="/katalog" target="_blank">Katalóg</a>
 <button onclick="simbox.open = !simbox.open">Nová simulácia…</button></div>

<details class="box" id="simbox"><summary><b>Nová simulácia</b> – zmaže zákazky a históriu a naplní sklad</summary>
 <div class="simrow"><span class="lbl">Sklad </span><span class="seg" id="smseg"><button data-m="auto"
   onclick="setSM('auto')">Auto</button><button data-m="manual" onclick="setSM('manual')">Manuál</button></span>
  <span id="smhint" class="lbl"></span></div>
 <div id="sm-auto" class="simrow">Seed <input id="seedin" type="number" value="42" style="width:6em">
  <small>rovnaký seed = rovnaký náhodný sklad</small></div>
 <div id="sm-manual" class="simrow" style="display:none">
  <div class="sgrid" id="scounts"></div>
  <div class="simrow">Výrobky <input id="sprod" placeholder="napr. D2-H1:2, D3-H2-T:1" style="width:22em">
   <small>kód:počet, oddelené čiarkou</small></div>
  <div class="simrow"><b id="ssum"></b> <button onclick="fillCounts(0)">Vynulovať</button>
   <small>položky sa uložia od pozície 1; jednotlivé pozície potom upravíš klikom v mriežke skladu</small></div>
 </div>
 <div class="simrow"><button onclick="newSim()"><b>Spustiť od nuly</b></button></div>
</details>

<div class="ctl">
 <span><span class="lbl">Režim </span><span class="seg" id="modeseg"><button data-m="auto"
   onclick="setMode('auto')">Auto</button><button data-m="manual" onclick="setMode('manual')">Manuál</button></span></span>
 <button class="run off" id="runbtn" onclick="toggleRun()">ZASTAVENÁ – Štart</button>
 <span><span class="lbl">Stratégia </span><select id="strat" onchange="setStrategy(this.value)">
   <option value="fifo">Poradie zadania (FIFO)</option><option value="priority">Priorita</option>
   <option value="opt">Optimalizované (plán)</option></select></span>
 <span><span class="lbl">Cieľ plánu </span><select id="objsel" onchange="setObjective(this.value)">
   <option value="makespan">najkratší celkový čas</option><option value="priority">priorita (vážený čas)</option></select></span>
 <button onclick="replan()">Prepočítať plán</button>
 <span class="lbl" id="modehint"></span>
</div>

<div class="alarm" id="alarm"></div>

<div class="box" id="planbox"><b>Plán a predikcia</b> <span id="planhead" class="lbl">–</span>
 <a href="/plan" target="_blank">Gantt predikcie</a>
 <table class="plantab"><thead><tr><th>Zákazka</th><th>Priorita</th><th>Poradie</th>
  <th id="ph-opt">Optimalizované</th><th id="ph-fifo">FIFO</th><th id="ph-priority">Priorita</th></tr></thead>
  <tbody id="planrows"></tbody></table>
 <small class="lbl">Predikovaný koniec od okamihu výpočtu (ideálny priebeh bez porúch). Poradie sa použije pri
  stratégii <b>Optimalizované</b>; ostatné stĺpce ukazujú, ako by to dopadlo inak.</small></div>

<div class="box">
 Doska <select id="d"></select> Držiak <select id="h"></select>
 <span id="opts"></span>
 Kusov <input id="qty" type="number" value="1" min="1" max="50" style="width:4em">
 Priorita <select id="prio"><option value="1">1 (najvyššia)</option><option value="2">2</option>
  <option value="3" selected>3</option><option value="4">4</option><option value="5">5 (najnižšia)</option></select>
 <button onclick="newOrder()">Nová zákazka</button>
 <b id="code"></b> <span id="msg"></span>
</div>

<h2>Stanice</h2><div class="stations" id="stations"></div>

<div class="cols"><div>
 <h2>Zákazky</h2>
 <table><thead><tr><th>#</th><th>Výrobok</th><th>Ks</th><th>Priorita</th><th>Stav</th><th>Kusy</th><th>Priebežný čas</th></tr></thead>
 <tbody id="orders"></tbody></table>
 <h2>Úlohy</h2>
 <table><thead><tr><th>#</th><th>Zák.</th><th>Kus</th><th>Typ</th><th>Stav</th><th>Operácie</th><th></th></tr></thead>
 <tbody id="jobs"></tbody></table>
</div><div>
 <h2>Potreba dielov</h2>
 <table><thead><tr><th>Diel</th><th>treba</th><th>sklad</th><th>vo výrobe</th><th>chýba</th></tr></thead>
 <tbody id="net"></tbody></table>
 <h2>Sklad <small id="free"></small></h2>
 <div class="grid" id="grid"></div>
 <div class="posed" id="posed" style="display:none"></div>
 <div class="glegend"><span><i style="background:#d9d6cc"></i>polotovar (P-D / P-H)</span>
  <span><i style="background:#2a78d6"></i>doska</span><span><i style="background:#eb6834"></i>držiak</span>
  <span><i style="background:#008300"></i>výrobok</span><span><i style="background:#f1f0ec"></i>prázdne</span>
  <span><i style="border:2px dashed #0b0b0b"></i>rezervované</span>
  <span><i style="border:2px solid #eda100"></i>prebieha operácia</span></div>
 <table><tbody id="stock"></tbody></table>
 <div style="margin-top:.4rem">
  <button onclick="blanks('part0')">+5 polotovar dosky</button>
  <button onclick="blanks('part1')">+5 polotovar držiaka</button>
  <button id="shipbtn" onclick="ship(null)">Expedovať hotové výrobky</button></div>
 <h2>Zásobníky pri montáži</h2>
 <div id="mags"></div>
</div></div>

<h2>Log výroby</h2>
<div class="logbar">
 <label>Zobraziť <select id="loglevel" onchange="refreshLog()">
  <option value="INFO">všetko</option><option value="VAROVANIE">varovania a alarmy</option>
  <option value="ALARM">len alarmy</option></select></label>
 <span>Súbor logu: <span id="logfiles">-</span></span>
 <small>posledných 200 záznamov, najnovšie hore; celý priebeh je v súbore</small>
</div>
<div class="logwrap"><table class="log"><thead><tr><th>Sim. čas</th><th>Čas</th><th>Úroveň</th><th>Zdroj</th>
 <th>Správa</th></tr></thead><tbody id="logrows"></tbody></table></div>

<script>
const ST_NAMES = {sklad:'Sklad',sustruh:'Sústruh',frezovacka:'Frézovačka',montaz:'Montáž',kontrola:'Kontrola'};
const KIND = {part0:'Doska D', part1:'Držiak H', assembly:'Montáž'};
let built = '';
const fmt = s => { if(s==null) return '-'; s=Math.round(s); const h=Math.floor(s/3600),
  m=Math.floor(s%3600/60), x=s%60; return (h?h+':'+String(m).padStart(2,'0'):m)+':'+String(x).padStart(2,'0'); };
function code(){
  let c = `D${d.value}-H${h.value}`;
  document.querySelectorAll('.opt').forEach(o=>{ c += ('-'+o.dataset.l).repeat(parseInt(o.value)||0); });
  return c;
}
function build(k){
  const keep = [d.value, h.value];
  d.innerHTML = k.variants0.map(v=>`<option>${v}</option>`).join('');
  h.innerHTML = k.variants1.map(v=>`<option>${v}</option>`).join('');
  if(k.variants0.includes(+keep[0])) d.value = keep[0];
  if(k.variants1.includes(+keep[1])) h.value = keep[1];
  opts.innerHTML = Object.entries(k.letters).map(([l,n])=>
    `<label>${n} <input type="number" class="opt" data-l="${l}" value="0" min="0" max="9" style="width:3em"></label>`).join(' ');
  [d, h, ...document.querySelectorAll('.opt')].forEach(e=>e.oninput=e.onchange=()=>codeEl.textContent=code());
  codeEl.textContent = code();
}
const d = document.getElementById('d'), h = document.getElementById('h'),
      opts = document.getElementById('opts'), codeEl = document.getElementById('code');
async function refresh(){
  const s = await (await fetch('/api/state')).json();
  const kk = JSON.stringify(s.katalog);
  if(kk !== built){ build(s.katalog); built = kk; }     // aj po zmene variantov v katalógu
  shipbtn.textContent = `Expedovať hotové výrobky (${s.shippable})`; shipbtn.disabled = !s.shippable;
  clock.textContent = fmt(s.sim_time_s); scale.textContent = s.time_scale;
  pallets.textContent = `${s.pallets.used} / ${s.pallets.total}`;
  stations.innerHTML = s.stations.map(st=>`<div class="st ${st.fault||st.no_response?'FAULT':st.state}"><b>${st.name}</b>
    MES: ${st.state} · PLC: ${st.plc_status}<br>Úloha: ${st.job_id ?? '-'}
    ${st.program!=null ? `· prog ${st.program}/${st.param}` : ''}
    ${st.fault ? '<div class="blk">Porucha – stroj stojí, po odstránení pokračuje</div>' : ''}
    ${st.no_response ? '<div class="blk">Nereaguje na štart – čaká na uvoľnenie stroja</div>' : ''}</div>`).join('');
  const c = s.control;
  document.querySelectorAll('#modeseg button').forEach(b=>b.classList.toggle('sel', b.dataset.m===c.mode));
  runbtn.className = 'run ' + (c.running ? 'on' : 'off');
  runbtn.textContent = c.running ? 'VÝROBA BEŽÍ – Stop' : 'ZASTAVENÁ – Štart';
  if(document.activeElement !== strat) strat.value = c.strategy;
  if(document.activeElement !== objsel) objsel.value = c.objective;
  modehint.textContent = c.mode==='auto' ? 'výroba sa spustí sama po zadaní zákazky'
                                         : 'výroba sa spustí tlačidlom Štart';
  curStrategy = c.strategy;
  if(!(document.activeElement && document.activeElement.classList.contains('prio')))
  orders.innerHTML = s.orders.map(o=>{
    const done = o.units.filter(u=>u.status==='done').length;
    const src = o.units.map(u=>`D:${u.src0 ?? '–'} H:${u.src1 ?? '–'}`).join('<br>');
    const ps = [1,2,3,4,5].map(p=>`<option ${p===o.priority?'selected':''}>${p}</option>`).join('');
    return `<tr><td>${o.id}</td><td>${o.code}</td><td>${o.qty}</td>
      <td>${o.status==='done' ? o.priority : `<select class="prio" onchange="setPrio(${o.id}, this.value)">${ps}</select>`}</td>
      <td class="s-${o.status}">${o.status==='done'?'hotová':'otvorená'}</td>
      <td>${done}/${o.qty}<br><small>${src}</small></td><td>${fmt(o.lead_s)}${o.in_stock ?
        `<br><button onclick="ship(${o.id})">Expedovať (${o.in_stock})</button>` : ''}</td></tr>`;}).join('');
  net.innerHTML = s.net.map(n=>`<tr class="${n.blank?'blank':''}"><td>${n.name}</td>
    <td>${n.need}</td><td>${n.stock}</td><td>${n.production ?? '–'}</td>
    <td class="${n.short?'short':''}">${n.short}${n.blank && n.short ?
      ` <button onclick="blanks('${n.item==='blank0'?'part0':'part1'}', ${n.short})">naskladniť</button>` : ''}</td></tr>`).join('');
  const a = s.alarm;
  alarm.style.display = a ? 'block' : 'none';
  if(a) alarm.innerHTML = `<b>LINKA STOJÍ</b> – výroba beží, ale nič sa nehýbe už ${fmt(a.dur_s)}
    (od sim. ${fmt(a.since_sim)}). Príčiny:<ul>${a.reasons.map(x=>`<li>${x.count}× ${x.text}${x.hint ?
    ` <span class="hint">→ ${x.hint}</span>` : ''}</li>`).join('')}</ul>`;
  jobs.innerHTML = s.jobs.map(j=>`<tr><td>${j.id}</td><td>${j.order_id ? 'Z'+j.order_id : '–'}</td>
    <td>${j.unit_id || 'sklad'}</td>
    <td>${KIND[j.kind]}${j.kind==='assembly'?'':j.variant}</td>
    <td class="s-${j.status}">${j.status}${j.note?`<div class="note">${j.note}</div>`:''}</td>
    <td>${j.ops.map(o=>`<span class="op o-${o.status}">${ST_NAMES[o.station]||o.station}</span>`).join('→')}</td>
    <td>${j.status==='error'?`<button onclick="resetJob(${j.id})">Reset</button>`:''}</td></tr>`).join('');
  free.textContent = `(voľné ${s.stock.free} / ${s.stock.total})`;
  seedv.textContent = s.seed ?? '-';
  grid.innerHTML = s.stock.positions.map(p=>{
    const it = p.item || '';
    const [type, v] = it.split(':');
    let cls = 'cell', txt = '', what = 'prázdne';
    if(type==='blank0'){cls+=' c-blank'; txt='P-D'; what='polotovar dosky';}
    else if(type==='blank1'){cls+=' c-blank'; txt='P-H'; what='polotovar držiaka';}
    else if(type==='part0'){cls+=' c-part0'; txt=v; what='doska '+v;}
    else if(type==='part1'){cls+=' c-part1'; txt=v; what='držiak '+v;}
    else if(type==='product'){cls+=' c-product'; txt=v.split('-').slice(0,2).join('-'); what='výrobok '+v;}
    if(p.unit_id){cls+=' c-res'; what+=` · rezervované pre kus ${p.unit_id}`;}
    if(p.job_id){cls+=' c-lock'; what+=` · prebieha operácia úlohy ${p.job_id}`;}
    if(p.pos===selPos) cls+=' sel';
    return `<div class="${cls}" title="Pozícia ${p.pos}: ${what}" onclick="pickPos(${p.pos})"><span class="p">${p.pos}</span>${txt}</div>`;
  }).join('');
  lastS = s;
  if(selPos) drawPosEd();
  stock.innerHTML = Object.entries(s.stock.counts).map(([k,n])=>
    `<tr><td>${k.replace('blank0','polotovar dosky').replace('blank1','polotovar držiaka')}</td><td>${n}</td></tr>`).join('');
  mags.innerHTML = s.magazines.map(m=>{ const pc = Math.round(m.qty/m.capacity*100);
    return `<div class="mag"><span>${m.name}</span>
    <div class="track" title="${m.qty} / ${m.capacity} ks"><div class="fill${pc<=20?' low':''}" style="width:${pc}%"></div></div>
    <span>${m.qty} / ${m.capacity}</span><button onclick="refill('${m.part}')">Doplniť</button></div>`;}).join('');
}
async function post(url, body){
  const r = await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},
                             body: body ? JSON.stringify(body) : null});
  const j = await r.json(); msg.textContent = r.ok ? '' : (j.detail || 'chyba'); refresh(); return j;
}
async function newOrder(){
  const j = await post('/api/orders', {code: code(), qty: parseInt(qty.value), priority: parseInt(prio.value)});
  if(j.order_id) msg.textContent = `Zákazka ${j.order_id} zaradená`;
}
const resetJob = id => post(`/api/jobs/${id}/reset`);
const setMode = m => post('/api/control', {mode: m});
const toggleRun = () => post('/api/control', {running: !runbtn.classList.contains('on')});
const setStrategy = v => post('/api/control', {strategy: v});
const setObjective = v => post('/api/control', {objective: v});
let curStrategy = 'fifo';
async function replan(){ planhead.textContent = 'počítam…'; await post('/api/plan'); refreshPlan(); }
async function refreshPlan(){
  const v = await (await fetch('/api/plan')).json(), r = v.result;
  ['opt','fifo','priority'].forEach(k=>document.getElementById('ph-'+k).className = k===curStrategy ? 'act' : '');
  if(!r){ planhead.textContent = v.busy ? 'počítam…' : 'žiadne otvorené zákazky'; planrows.innerHTML=''; return; }
  const t = x => x==null ? 'nedokončí' : '+' + fmt(x);
  planhead.textContent = `poradie ${r.seq.map(o=>'Z'+o).join(' → ')} · cieľ: ${r.objective_name} · ` +
    `prepočítané pred ${fmt(r.age_s)} (${r.reason}), ${r.evals} variantov za ${r.calc_s.toFixed(2)} s` + (v.busy ? ' · počítam…' : '');
  const keys = ['opt','fifo','priority'];
  const best = (vals) => { const ok = vals.filter(x=>x!=null); return ok.length ? Math.min(...ok) : null; };
  const rows = Object.keys(r.orders).sort((a,b)=>a-b).map(o=>{
    const vals = keys.map(k=>r.plans[k].finish[o]); const b = best(vals);
    return `<tr><td>Z${o} · ${r.orders[o].qty}× ${esc(r.orders[o].code)}</td><td>${r.orders[o].prio}</td>
      <td>${r.seq.indexOf(+o)+1}</td>${vals.map((x,i)=>`<td class="${x===b?'best':''} ${keys[i]===curStrategy?'act':''}">${t(x)}</td>`).join('')}</tr>`;});
  const mk = keys.map(k=>r.plans[k].makespan), bm = best(mk);
  const wt = keys.map(k=>r.plans[k].weighted/16), bw = best(wt);
  rows.push(`<tr><td colspan="3"><b>Koniec všetkého</b></td>${mk.map((x,i)=>`<td class="${x===bm?'best':''} ${keys[i]===curStrategy?'act':''}"><b>${t(x)}</b></td>`).join('')}</tr>`);
  rows.push(`<tr><td colspan="3">Vážený čas / 16 (priorita 1 = 16×)</td>${wt.map((x,i)=>`<td class="${x===bw?'best':''} ${keys[i]===curStrategy?'act':''}">${fmt(x)}</td>`).join('')}</tr>`);
  planrows.innerHTML = rows.join('');
}
const setPrio = (id, p) => { document.activeElement.blur(); post(`/api/orders/${id}/priority`, {priority: parseInt(p)}); };
const refill = p => post(`/api/magazines/${p}/refill`);
async function ship(order){
  const what = order ? `výrobky zákazky Z${order}` : 'všetky hotové výrobky';
  if(!confirm(`Expedovať ${what} zo skladu?`)) return;
  const j = await post('/api/ship', {order_id: order});
  if(j.shipped) msg.textContent = `Expedované: ${j.shipped} ks`;
}
const blanks = (p, n) => post('/api/stock/blanks', {part: p, count: n || 5});
const esc = t => String(t ?? '').replace(/[&<>]/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
async function refreshLog(){
  const rows = await (await fetch('/api/log?limit=200&level='+loglevel.value)).json();
  logrows.innerHTML = rows.map(l=>`<tr class="lv-${l.level}"><td>${fmt(l.sim_s)}</td>
    <td>${new Date(l.t*1000).toLocaleTimeString('sk-SK')}</td><td>${l.level}</td>
    <td>${esc(ST_NAMES[l.src]||l.src)}</td><td class="m">${esc(l.msg)}</td></tr>`).join('')
    || '<tr><td colspan="5">zatiaľ prázdny</td></tr>';
  const f = await (await fetch('/api/log/files')).json();
  logfiles.innerHTML = f.map(n=>`<a href="/log/${n}" download>${n}</a>`).join(', ') || '-';
}
// --- nová simulácia: sklad Auto / Manuál ---
let sm = 'auto', lastS = null, selPos = null;
function stockItems(k){
  const it = [['blank0','polotovar dosky'],['blank1','polotovar držiaka']];
  k.all0.forEach(v=>it.push(['part0:D'+v,'doska D'+v]));
  k.all1.forEach(v=>it.push(['part1:H'+v,'držiak H'+v]));
  return it;
}
function setSM(m){
  sm = m;
  document.querySelectorAll('#smseg button').forEach(b=>b.classList.toggle('sel', b.dataset.m===m));
  document.getElementById('sm-auto').style.display = m==='auto' ? 'flex' : 'none';
  document.getElementById('sm-manual').style.display = m==='manual' ? 'block' : 'none';
  smhint.textContent = m==='auto' ? 'náhodný sklad podľa seed' : 'sklad zadáš ručne';
  if(m==='manual' && !scounts.children.length && lastS) buildCounts(lastS);
}
function buildCounts(s){
  const now = {};
  s.stock.positions.forEach(p=>{ if(p.item) now[p.item] = (now[p.item]||0) + 1; });
  scounts.innerHTML = stockItems(s.katalog).map(([k,n])=>
    `<label>${n} <input type="number" min="0" max="48" data-k="${k}" value="${now[k]||0}"></label>`).join('');
  sprod.value = Object.entries(now).filter(([k])=>k.startsWith('product:'))
    .map(([k,n])=>k.slice(8)+':'+n).join(', ');
  scounts.querySelectorAll('input').forEach(e=>e.oninput=sumCounts); sprod.oninput = sumCounts; sumCounts();
}
function fillCounts(v){ scounts.querySelectorAll('input').forEach(e=>e.value=v); sprod.value=''; sumCounts(); }
function manualStock(){
  const st = {};
  scounts.querySelectorAll('input').forEach(e=>{ const n=parseInt(e.value)||0; if(n) st[e.dataset.k]=n; });
  for(const part of sprod.value.split(',').map(x=>x.trim()).filter(Boolean)){
    const [c, n] = part.split(':'); st['product:'+c.trim().toUpperCase()] = (st['product:'+c.trim().toUpperCase()]||0) + (parseInt(n)||1);
  }
  return st;
}
function sumCounts(){
  const n = Object.values(manualStock()).reduce((a,b)=>a+b,0), tot = lastS ? lastS.stock.total : 48;
  ssum.textContent = `spolu ${n} / ${tot} pozícií`; ssum.className = n>tot ? 'short' : '';
}
async function newSim(){
  const seed = parseInt(seedin.value) || 0;
  const body = sm==='auto' ? {seed} : {seed, stock: manualStock()};
  const what = sm==='auto' ? `náhodne (seed ${seed})` : 'podľa zadaných počtov';
  if(!confirm(`Zmazať všetky zákazky a históriu a naplniť sklad ${what}?`)) return;
  const j = await post('/api/reset', body);
  if(j.seed !== undefined){ msg.textContent = 'Nová simulácia, sklad ' + what; simbox.open = false; }
}
// --- úprava pozície skladu (inventúra) ---
function pickPos(pos){ selPos = selPos===pos ? null : pos; drawPosEd(); if(lastS) refresh(); }
function drawPosEd(){
  const p = lastS && lastS.stock.positions.find(x=>x.pos===selPos);
  if(!p){ posed.style.display='none'; return; }
  if(posed.contains(document.activeElement)) return;      // neprekresľovať počas výberu
  posed.style.display='block';
  let block = '';
  if(p.job_id) block = `Na pozícii prebieha operácia úlohy ${p.job_id}.`;
  else if(p.unit_id) block = `Pozícia je rezervovaná pre kus ${p.unit_id}.`;
  const opts = [['', 'prázdne'], ...stockItems(lastS.katalog)];
  const isProd = (p.item||'').startsWith('product:');
  posed.innerHTML = `<b>Pozícia ${p.pos}</b>: ${p.item ? esc(p.item) : 'prázdne'}<br>` + (block ?
    `<span class="note">${block}</span>` :
    `nový obsah <select id="pe-sel">${opts.map(([k,n])=>`<option value="${k}" ${k===(p.item||'')?'selected':''}>${n}</option>`).join('')}
     <option value="product" ${isProd?'selected':''}>výrobok…</option></select>
     <input id="pe-code" placeholder="kód výrobku" value="${isProd?p.item.slice(8):''}" style="width:9em">
     <button onclick="savePos(${p.pos})">Uložiť</button> <button onclick="pickPos(${p.pos})">Zavrieť</button>`);
}
async function savePos(pos){
  const v = document.getElementById('pe-sel').value;
  const item = v==='product' ? 'product:'+document.getElementById('pe-code').value.trim() : (v || null);
  document.activeElement.blur();
  const j = await post(`/api/stock/${pos}`, {item});
  if(j.pos) msg.textContent = `Pozícia ${pos} upravená`;
}
refresh().then(()=>setSM('auto')); setInterval(refresh, 1000);
refreshLog(); setInterval(refreshLog, 2000);
refreshPlan(); setInterval(refreshPlan, 2000);
</script></body></html>"""

# ==============================================================================
# END SECTION: 1
# ==============================================================================

# ==============================================================================
# SECTION: 2 APLIKÁCIA A API
# ==============================================================================

class OrderIn(BaseModel):
    code: str
    qty: int = 1
    priority: int = 3


class PriorityIn(BaseModel):
    priority: int


class ControlIn(BaseModel):
    mode: Optional[str] = None
    running: Optional[bool] = None
    strategy: Optional[str] = None
    objective: Optional[str] = None


class BlanksIn(BaseModel):
    part: str
    count: int = 5


class ResetIn(BaseModel):
    seed: int = 42
    stock: Optional[dict] = None      # None = náhodný sklad; {položka: počet} = ručne


class ShipIn(BaseModel):
    order_id: Optional[int] = None    # None = všetky hotové výrobky


class VariantIn(BaseModel):
    part: str
    v: Optional[int] = None           # None = nový variant
    nazov: str = ""
    cas: str
    aktivny: bool = True


class StockPosIn(BaseModel):
    item: Optional[str] = None        # None = prázdna pozícia


def create_app(cfg: dict) -> FastAPI:
    engine = MesEngine(cfg)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine.start()
        yield
        engine.stop()

    app = FastAPI(title="mini-MES", lifespan=lifespan)

    def guarded(fn, *args):
        try:
            return fn(*args)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/", response_class=HTMLResponse)
    def index():
        return PAGE

    @app.get("/api/state")
    def state():
        return engine.snapshot()

    @app.post("/api/orders")
    def new_order(body: OrderIn):
        return {"order_id": guarded(engine.create_order, body.code, body.qty, body.priority)}

    @app.post("/api/orders/{order_id}/priority")
    def order_priority(order_id: int, body: PriorityIn):
        guarded(engine.set_priority, order_id, body.priority)
        return {"order_id": order_id, "priority": body.priority}

    @app.post("/api/control")
    def control(body: ControlIn):
        if body.mode is not None:
            guarded(engine.set_mode, body.mode)
        if body.objective is not None:
            guarded(engine.set_objective, body.objective)
        if body.strategy is not None:
            guarded(engine.set_strategy, body.strategy)
        if body.running is not None:
            engine.set_running(body.running)
        return engine.control()

    @app.post("/api/jobs/{job_id}/reset")
    def reset_job(job_id: int):
        guarded(engine.reset_job, job_id)
        return {"job_id": job_id, "reset": True}

    @app.post("/api/magazines/{part}/refill")
    def refill(part: str):
        guarded(engine.refill_magazine, part)
        return {"part": part, "refilled": True}

    @app.post("/api/stock/blanks")
    def blanks(body: BlanksIn):
        return {"added": guarded(engine.add_blanks, body.part, body.count)}

    @app.post("/api/reset")
    def reset(body: ResetIn):
        guarded(engine.reset_all, body.seed, body.stock)
        return {"seed": body.seed, "stock_mode": "auto" if body.stock is None else "manual"}

    @app.post("/api/stock/{pos}")
    def stock_pos(pos: int, body: StockPosIn):
        guarded(engine.set_stock_pos, pos, body.item)
        return {"pos": pos, "item": body.item}

    @app.get("/linka", response_class=HTMLResponse)
    def linka():
        return LINKA_PAGE

    @app.get("/api/linka")
    def linka_data():
        return engine.line_view()

    @app.post("/api/ship")
    def ship(body: ShipIn):
        return {"shipped": guarded(engine.ship_products, body.order_id)}

    @app.get("/katalog", response_class=HTMLResponse)
    def katalog_page():
        return KATALOG_PAGE

    @app.get("/api/katalog")
    def katalog_get():
        return engine.katalog_view()

    @app.post("/api/katalog/variant")
    def katalog_variant(body: VariantIn):
        v = guarded(engine.kat_set_variant, body.part, body.v, body.nazov, body.cas, body.aktivny)
        return {"part": body.part, "v": v, "program": engine.kat.PARTS[body.part][0] + v}

    @app.delete("/api/katalog/variant/{part}/{v}")
    def katalog_variant_del(part: str, v: int):
        guarded(engine.kat_delete_variant, part, v)
        return {"part": part, "v": v, "deleted": True}

    @app.post("/api/katalog/times")
    def katalog_times(body: dict):
        guarded(engine.kat_set_times, body)
        return engine.katalog_view()["times"]

    @app.post("/api/katalog/reset")
    def katalog_reset():
        guarded(engine.kat_reset)
        return {"reset": True}

    @app.get("/api/plan")
    def plan_get(bars: bool = False):
        return engine.plan_view(bars=bars)

    @app.post("/api/plan")
    def plan_post():
        guarded(engine.compute_plan, "tlačidlo Prepočítať")
        return engine.plan_view()

    @app.get("/plan", response_class=HTMLResponse)
    def plan_page():
        return build_plan_page(engine.plan_view(bars=True))

    @app.get("/api/log")
    def log_rows(limit: int = 200, level: str = "INFO"):
        return engine.log_view(limit=max(1, min(limit, 5000)), level=level)

    @app.get("/api/log/files")
    def log_files():
        return engine.log_files()

    @app.get("/log/{name}")
    def log_file(name: str):
        if name not in engine.log_files():            # len vlastné súbory logu (bez ciest)
            raise HTTPException(status_code=404, detail="Súbor logu neexistuje")
        return FileResponse(engine.journal.dir / name, media_type="text/plain; charset=utf-8",
                            filename=name)

    @app.get("/report", response_class=HTMLResponse)
    def report():
        return build_report(cfg["mes"]["db_path"], cfg["mes"].get("katalog", "katalog.yaml"))

    return app

# ==============================================================================
# END SECTION: 2
# ==============================================================================

# ==============================================================================
# SECTION: 3 ŠTART
# ==============================================================================


def main() -> int:
    ap = argparse.ArgumentParser(description="mini-MES – web + engine")
    ap.add_argument("--config", default="config.yaml")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s",
                        datefmt="%H:%M:%S")
    try:
        cfg = load_config(args.config)
        app = create_app(cfg)
    except (OSError, ValueError, KeyError) as exc:
        log.error("Chyba konfigurácie: %s", exc)
        return 1
    uvicorn.run(app, host=cfg["web"]["host"], port=int(cfg["web"]["port"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

# ==============================================================================
# END SECTION: 3
# ==============================================================================

# ==============================================================================
# ========================= END OF FILE ========================================
# ==============================================================================
