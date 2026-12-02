# ==============================================================================
# FILENAME: linka.py
# VERSION: 1.03.01
# AUTHOR: Claude (pre Petra)
# DATE: 2026-11-14
# LAST_MODIFIED: 2026-11-14
# CHANGES: v1.03.01 - FEATURE: [S1] stav výroby: stratégia Optimalizované
# CHANGES: v1.03.00 - FEATURE: [S1] alarm "linka stojí" s príčinami; sklad s popisom pozícií (číslo,
# CHANGES:           obsah, zákazka) a detailom vybranej pozície
# CHANGES: v1.02.00 - FEATURE: [S1] stav výroby (beží/zastavená, režim, stratégia), priorita zákazky,
# CHANGES:           diely vyrábané na sklad
# CHANGES: v1.01.00 - FEATURE: [S1] porucha stroja (pozastavená operácia) a "nereaguje" namiesto
# CHANGES:           zablokovanej stanice
# CHANGES: v1.00.01 - FEATURE: [S1] zablokovaná stanica (zaseknutý stroj) – text a výzva na uvoľnenie
# CHANGES: v1.00.00 - FEATURE: velín linky – schéma s dopravníkom, semafory staníc (porucha
# CHANGES:           len keď stanica stojí, úlohy s chybou ako červený riadok),
# CHANGES:           aktivita, časovače, rad, stavové pruhy kusov/zákaziek/všetkého
# DESCRIPTION:
#   HTML stránka velína (/linka) pre projektor. Štýl priemyselného HMI (ISA-101):
#   pokojná sivá plocha, farba vyhradená pre stav. Semafor: červená = pracuje,
#   zelená = voľná, blikajúca červená = porucha, sivá = offline.
#   Dáta číta z /api/linka (MesEngine.line_view) každých 0,5 s.
#   Bez webových fontov a knižníc – funguje offline.
#   NEROBÍ: žiadne ovládanie (zákazky a zásahy sú na hlavnej stránke MES).
# USAGE:
#   from linka import LINKA_PAGE   (servíruje web.py na GET /linka)
# ==============================================================================

# ==============================================================================
# SECTION: 1 HTML STRÁNKA
# ==============================================================================

LINKA_PAGE = """<!DOCTYPE html>
<html lang="sk"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Linka iCIM 3000 – velín</title>
<style>
:root{
 --panel:#d9dcd8; --plate:#eef0ed; --plate-edge:#b9beba; --ink:#1f2427; --ink-2:#555c61;
 --steel:#8b939a; --track:#c3c8c4; --bar:#2f6f9f; --bar-done:#3f7f4f; --late:#b8322c;
 --red:#e3342f; --green:#26ad48; --off:#9aa0a3; --offline:#6f7579;
 --font: Bahnschrift, "DIN Alternate", "Roboto Condensed", "DejaVu Sans Condensed", "Arial Narrow", sans-serif;
}
*{box-sizing:border-box}
body{margin:0;background:var(--panel);color:var(--ink);font-family:var(--font);font-size:16px}
.wrap{max-width:1500px;margin:0 auto;padding:18px 22px 26px}
.num{font-variant-numeric:tabular-nums}

/* hlavička */
header{display:grid;grid-template-columns:auto 1fr auto;gap:28px;align-items:center;
 padding-bottom:16px;border-bottom:2px solid var(--plate-edge)}
h1{font-size:1.55rem;font-weight:600;margin:0;letter-spacing:.01em}
.clock{font-size:2.6rem;font-weight:600;line-height:1}
.clock small{display:block;font-size:.8rem;font-weight:400;color:var(--ink-2);margin-top:4px}
.total .lbl{display:flex;justify-content:space-between;color:var(--ink-2);font-size:.95rem;margin-bottom:6px}
.total .lbl b{color:var(--ink);font-size:1.15rem}
.bar{height:14px;background:var(--track);border-radius:7px;overflow:hidden}
.bar i{display:block;height:100%;background:var(--bar);border-radius:7px;transition:width .4s linear}
.total .bar{height:22px;border-radius:11px}
.side{display:grid;gap:6px;font-size:.92rem;color:var(--ink-2);min-width:230px}
.side .row{display:grid;grid-template-columns:5.2em 1fr 3.4em;gap:8px;align-items:center}
.side .bar{height:8px}
.side .bar i.low{background:var(--late)}

/* schéma linky */
.plant{position:relative;display:grid;grid-template-columns:1fr 1.15fr 1fr;
 grid-template-rows:auto auto;gap:34px 70px;padding:34px 30px;margin-top:18px}
.loop{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}
.st{position:relative;background:var(--plate);border:1px solid var(--plate-edge);border-radius:6px;
 padding:14px 16px 12px;box-shadow:0 1px 0 #fff inset, 0 2px 0 rgba(0,0,0,.08)}
.st .head{display:grid;grid-template-columns:auto 1fr auto;gap:12px;align-items:center}
.st h2{margin:0;font-size:1.35rem;font-weight:600}
.state{font-size:.95rem;color:var(--ink-2)}
.lamp{width:30px;height:30px;border-radius:50%;background:var(--off);
 box-shadow:inset 0 -3px 5px rgba(0,0,0,.25), 0 0 0 3px #b4b9b5}
.lamp.busy{background:radial-gradient(circle at 38% 32%,#ff9b8f 0,var(--red) 45%,#a3201b 100%);
 box-shadow:inset 0 -3px 5px rgba(0,0,0,.2),0 0 0 3px #b4b9b5,0 0 18px 4px rgba(227,52,47,.55)}
.lamp.free{background:radial-gradient(circle at 38% 32%,#9ff0b0 0,var(--green) 45%,#167a2f 100%);
 box-shadow:inset 0 -3px 5px rgba(0,0,0,.2),0 0 0 3px #b4b9b5,0 0 18px 4px rgba(38,173,72,.5)}
.lamp.error{background:radial-gradient(circle at 38% 32%,#ff9b8f 0,var(--red) 45%,#a3201b 100%);
 animation:blink 1s steps(2,jump-none) infinite}
.lamp.offline{background:var(--offline)}
@keyframes blink{0%{opacity:1;box-shadow:inset 0 -3px 5px rgba(0,0,0,.2),0 0 0 3px #b4b9b5,0 0 22px 6px rgba(227,52,47,.7)}
 100%{opacity:.25;box-shadow:inset 0 -3px 5px rgba(0,0,0,.2),0 0 0 3px #b4b9b5}}
@media (prefers-reduced-motion:reduce){.lamp.error{animation:none;outline:3px dashed var(--red);outline-offset:3px}}
.st.error .state,.st .late{color:var(--late);font-weight:600}
.act{margin:12px 0 8px;min-height:2.7em}
.act .what{font-size:1.18rem;font-weight:600}
.act .who{color:var(--ink-2);font-size:.95rem;margin-top:2px}
.act .errline{color:var(--late);font-size:.95rem;font-weight:600;margin-top:3px;min-height:0}
.act .errline:empty{display:none}
.st .bar{height:10px}
.optime{display:flex;justify-content:space-between;font-size:.9rem;color:var(--ink-2);margin-top:5px}
.timers{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:12px 0 0;padding-top:10px;
 border-top:1px solid var(--plate-edge)}
.timers div{margin:0}
.timers dt{font-size:.82rem;color:var(--ink-2)}
.timers dd{margin:2px 0 0;font-size:1.3rem;font-weight:600}
#st-frezovacka{grid-column:1;grid-row:1} #st-sustruh{grid-column:1;grid-row:2}
#st-sklad{grid-column:2;grid-row:1 / span 2;align-self:center}
#st-kontrola{grid-column:3;grid-row:1} #st-montaz{grid-column:3;grid-row:2}
.rack{display:grid;grid-template-columns:repeat(8,1fr);gap:3px;margin-top:12px}
.rack button{aspect-ratio:1;border-radius:2px;background:#dfe2df;border:1px solid #cfd3cf;padding:2px 1px;
 font:inherit;color:#6f767c;display:grid;grid-template-rows:auto 1fr auto;align-items:center;
 justify-items:center;line-height:1;cursor:pointer;min-width:0;overflow:hidden}
.rack button .ps{font-size:.62rem;opacity:.75;justify-self:start;padding-left:2px}
.rack button .it{font-size:.82rem;font-weight:600;white-space:nowrap}
.rack button .ow{font-size:.62rem;font-weight:600;min-height:.62rem}
.rack .b{background:#b9b3a2;border-color:#a39d8c;color:#1d2124}.rack .d{background:#2f6f9f;border-color:#265c85;color:#fff}
.rack .h{background:#c8742f;border-color:#a95f24;color:#fff}.rack .p{background:#3f7f4f;border-color:#326641;color:#fff}
.rack .res{border:2px dashed #1d2124}
.rack .lock{outline:3px solid var(--red);outline-offset:-2px}
.rack .sel{box-shadow:0 0 0 3px #1d2124}
.rackinfo{margin-top:8px;font-size:.95rem;min-height:1.3em}
.alarm{display:none;margin-top:14px;background:var(--late);color:#fff;border-radius:6px;padding:10px 16px;font-size:1.05rem}
.alarm b{font-size:1.25rem;margin-right:8px}.alarm ul{margin:6px 0 0 1.2em;padding:0}.alarm .hint{opacity:.85}
.racklegend{display:flex;flex-wrap:wrap;gap:4px 12px;font-size:.8rem;color:var(--ink-2);margin-top:8px}
.racklegend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:4px;vertical-align:-1px}

/* zákazky */
.orders{margin-top:8px;background:var(--plate);border:1px solid var(--plate-edge);border-radius:6px;padding:6px 18px 10px}
.orders h3{font-size:1.1rem;margin:10px 0 6px;font-weight:600}
.ord{display:grid;grid-template-columns:3.2em 11em 1fr 4.2em 7.5em;gap:14px;align-items:center;
 padding:9px 0;border-top:1px solid #dadedb}
.ord .z{font-size:1.2rem;font-weight:600}
.ord .z small{display:block;font-size:.75rem;font-weight:400;color:var(--ink-2)}
.runstate{margin-top:8px;display:inline-block;padding:3px 10px;border-radius:4px;font-weight:600;font-size:.95rem}
.runstate.on{background:var(--green);color:#fff}
.runstate.off{background:#fff;color:var(--late);border:2px solid var(--late)}
.ord .code{font-size:1.05rem}
.ord .pct{text-align:right;font-weight:600;font-size:1.1rem}
.ord .cnt{color:var(--ink-2);font-size:.95rem}
.units{display:flex;gap:6px;margin-top:6px}
.units .bar{flex:1;height:6px}
.units .bar i.done,.ord.done .bar i{background:var(--bar-done)}
.empty{color:var(--ink-2);padding:12px 0}
@media (max-width:1100px){
 .plant{grid-template-columns:1fr 1fr;gap:18px}.loop{display:none}
 #st-frezovacka,#st-sustruh,#st-kontrola,#st-montaz,#st-sklad{grid-column:auto;grid-row:auto}
 #st-sklad{grid-column:1 / span 2}
 header{grid-template-columns:1fr}.ord{grid-template-columns:3em 1fr 4em}.ord .cnt,.ord .code{grid-column:2}}
</style></head><body><div class="wrap">

<header>
 <div><h1>Linka iCIM 3000</h1>
  <div class="clock num" id="clock">0:00<small>čas výroby (od prvej zákazky)</small></div>
  <div class="runstate" id="runstate"></div></div>
 <div class="total">
  <div class="lbl"><span>Všetky zákazky <b class="num" id="tpct">0 %</b></span>
   <span class="num" id="tunits"></span><span class="num" id="teta"></span></div>
  <div class="bar"><i id="tbar" style="width:0"></i></div></div>
 <div class="side" id="side"></div>
</header>
<div class="alarm" id="alarm" role="alert"></div>

<section class="plant" id="plant">
 <svg class="loop" id="loop" aria-hidden="true"></svg>
</section>

<section class="orders"><h3>Zákazky</h3><div id="orders"></div></section>
</div>

<script>
const ORDER = ['frezovacka','sustruh','sklad','kontrola','montaz'];
const STATE = {busy:'pracuje', free:'voľná', error:'porucha', offline:'offline', noresp:'nereaguje'};
const fmt = s => { if(s==null) return '–'; s=Math.max(0,Math.round(s)); const h=Math.floor(s/3600),
  m=Math.floor(s%3600/60), x=s%60; return (h? h+':'+String(m).padStart(2,'0') : m)+':'+String(x).padStart(2,'0'); };
const pct = v => Math.round(v*100) + ' %';
let built = false, selPos = null, lastStock = [];

function card(id){
  const rack = id==='sklad' ? `<div class="rack" id="rack"></div><div class="racklegend">
    <span><i style="background:#b9b3a2"></i>polotovar</span><span><i style="background:#2f6f9f"></i>doska</span>
    <span><i style="background:#c8742f"></i>držiak</span><span><i style="background:#3f7f4f"></i>výrobok</span>
    <span><i style="outline:2px solid #e3342f"></i>práve sa presúva</span>
    <span><i style="border:2px dashed #1d2124"></i>rezervované (Z = zákazka)</span></div>
    <div class="rackinfo" id="rackinfo">Ťukni na pozíciu pre detail.</div>` : '';
  return `<article class="st" id="st-${id}">
   <div class="head"><span class="lamp" id="l-${id}"></span><h2 id="n-${id}"></h2><span class="state" id="s-${id}"></span></div>
   <div class="act"><div class="what" id="w-${id}"></div><div class="who" id="o-${id}"></div>
    <div class="errline" id="x-${id}"></div></div>
   <div class="bar"><i id="b-${id}" style="width:0"></i></div>
   <div class="optime num"><span id="e-${id}"></span><span id="r-${id}"></span></div>
   <dl class="timers num">
    <div><dt>Práca spolu</dt><dd id="t1-${id}">0:00</dd></div>
    <div><dt>Vyťaženie</dt><dd id="t2-${id}">0 %</dd></div>
    <div><dt>V rade</dt><dd id="t3-${id}">0</dd></div></dl>${rack}</article>`;
}

function drawLoop(){
  // dopravníkový okruh cez stredy staníc (len na širokej obrazovke)
  const plant = document.getElementById('plant'), svg = document.getElementById('loop');
  const pr = plant.getBoundingClientRect();
  const c = id => { const r = document.getElementById('st-'+id).getBoundingClientRect();
    return {x:r.left-pr.left+r.width/2, y:r.top-pr.top+r.height/2}; };
  const f=c('frezovacka'), s=c('sustruh'), k=c('kontrola'), m=c('montaz');
  const x1=f.x, x2=k.x, y1=f.y, y2=s.y, rr=40;
  svg.setAttribute('viewBox', `0 0 ${pr.width} ${pr.height}`);
  svg.innerHTML = `<defs><marker id="arr" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="5" markerHeight="5" orient="auto">
     <path d="M0,1 L9,5 L0,9 z" fill="#8b939a"/></marker></defs>
    <rect x="${x1}" y="${y1}" width="${x2-x1}" height="${y2-y1}" rx="${rr}" fill="none"
      stroke="#aab0b5" stroke-width="16"/>
    <rect x="${x1}" y="${y1}" width="${x2-x1}" height="${y2-y1}" rx="${rr}" fill="none"
      stroke="#8b939a" stroke-width="2" stroke-dasharray="2 14"/>
    <path d="M${(x1+x2)/2-60},${y1} h120" stroke="#8b939a" stroke-width="3" marker-end="url(#arr)" fill="none"/>
    <path d="M${(x1+x2)/2+60},${y2} h-120" stroke="#8b939a" stroke-width="3" marker-end="url(#arr)" fill="none"/>`;
}

function partOf(c){
  return c.kind==='part0' ? 'Doska D'+c.variant : c.kind==='part1' ? 'Držiak H'+c.variant : 'Výrobok '+c.code;
}
function whoOf(c){
  return c.unit ? `zákazka Z${c.order}, kus ${c.unit}` : `na sklad (potreba Z${c.order})`;
}
function what(st){
  const c = st.current;
  if(st.no_response) return ['Nereaguje na príkaz', 'po uvoľnení stroja sa operácia rozbehne sama'];
  if(st.fault) return ['Porucha – stroj stojí', c ? `pozastavené: ${partOf(c)}, ${whoOf(c)}` : 'po odstránení bude pripravená'];
  if(!c) return [st.light==='offline' ? 'bez spojenia s PLC' : (st.light==='error' ? 'stojí kvôli poruche' : 'čaká na prácu'), ''];
  const part = c.kind==='part0' ? 'Doska D'+c.variant : c.kind==='part1' ? 'Držiak H'+c.variant : 'Výrobok '+c.code;
  const who = whoOf(c);
  if(st.id==='sklad') return [`${c.name[0].toUpperCase()+c.name.slice(1)}, pozícia ${c.param}`,
    `${c.kind==='assembly' && c.name==='vyskladnenie' ? 'diely pre výrobok '+c.code : part}, ${who}`];
  if(st.id==='montaz') return [`${part}, ${c.param} ${c.param===1?'montáž':'montáže'}`, who];
  if(st.id==='kontrola') return [`Kontrola rozmeru, ${part}`, who];
  return [`${part}, program ${c.program}`, who];
}

function render(v){
  const plant = document.getElementById('plant');
  if(!built){
    ORDER.forEach(id => plant.insertAdjacentHTML('beforeend', card(id)));
    built = true; drawLoop(); addEventListener('resize', drawLoop);
  }
  clock.firstChild.nodeValue = fmt(v.run_s);
  const ctl = v.control;
  runstate.className = 'runstate ' + (ctl.running ? 'on' : 'off');
  runstate.textContent = (ctl.running ? 'Výroba beží' : 'Výroba zastavená') +
    (ctl.mode === 'auto' ? ', režim Auto' : ', režim Manuál') +
    ({priority: ', podľa priority', opt: ', optimalizované poradie'}[ctl.strategy] || ', podľa poradia');
  tpct.textContent = pct(v.progress);
  tbar.style.width = (v.progress*100).toFixed(1)+'%';
  tunits.textContent = `hotové ${v.done_units} / ${v.units_total} kusov`;
  teta.textContent = v.eta_s!=null ? `koniec najskôr ${fmt(v.eta_s)} (${v.eta_station})` : (v.units_total ? 'všetko hotové' : 'žiadne zákazky');
  side.innerHTML = `<div class="row"><span>Palety</span><div class="bar"><i style="width:${v.pallets.used/v.pallets.total*100}%"></i></div><span class="num">${v.pallets.used} / ${v.pallets.total}</span></div>` +
    v.magazines.map(m=>{const p=m.qty/m.capacity; return `<div class="row"><span>${m.name}</span>
      <div class="bar"><i class="${p<=.2?'low':''}" style="width:${p*100}%"></i></div><span class="num">${m.qty} / ${m.capacity}</span></div>`;}).join('');

  for(const st of v.stations){
    const id = st.id, c = st.current;
    document.getElementById('st-'+id).className = 'st ' + st.light;
    document.getElementById('l-'+id).className = 'lamp ' + st.light;
    document.getElementById('n-'+id).textContent = st.name;
    document.getElementById('s-'+id).textContent = STATE[st.no_response ? 'noresp' : st.light];
    const [w, o] = what(st);
    document.getElementById('w-'+id).textContent = w;
    document.getElementById('o-'+id).textContent = o;
    document.getElementById('x-'+id).textContent = st.errors.map(x=>
      `Úloha ${x.job} (Z${x.order}${x.unit ? ', kus '+x.unit : ''}) čaká na reset`).join('; ');
    const b = document.getElementById('b-'+id), e = document.getElementById('e-'+id), r = document.getElementById('r-'+id);
    if(c && c.planned_s > 0){
      b.style.transition = '';
      b.style.width = Math.min(c.elapsed_s/c.planned_s*100, 100).toFixed(1)+'%';
      e.textContent = 'uplynulo ' + fmt(c.elapsed_s);
      const rem = c.planned_s - c.elapsed_s;
      r.textContent = rem >= 0 ? 'zostáva ' + fmt(rem) : 'meškanie +' + fmt(-rem);
      r.className = rem >= 0 ? '' : 'late';
    } else { b.style.transition = 'none'; b.style.width = '0'; e.textContent = ''; r.textContent = ''; }
    document.getElementById('t1-'+id).textContent = fmt(st.busy_s);
    document.getElementById('t2-'+id).textContent = pct(st.util);
    document.getElementById('t3-'+id).textContent = st.queue;
  }
  const rack = document.getElementById('rack');
  lastStock = v.stock;
  rack.innerHTML = v.stock.map(p=>{
    const t = (p.item||'').split(':')[0];
    const cls = {blank0:'b',blank1:'b',part0:'d',part1:'h',product:'p'}[t] || '';
    const owner = p.who ? p.who.split(' ')[0] : '';
    const lbl = t==='product' ? p.short.split(' ').slice(0,2).join('') +
      (p.short.split(' ').length>2 ? '+' : '') : p.short;
    return `<button class="${cls}${p.res?' res':''}${p.lock?' lock':''}${p.pos===selPos?' sel':''}"
      onclick="pick(${p.pos})" title="${info(p)}"><span class="ps">${p.pos}</span>
      <span class="it">${lbl}</span><span class="ow">${owner}</span></button>`; }).join('');
  if(selPos) showInfo();
  const a = v.alarm;
  alarm.style.display = a ? 'block' : 'none';
  if(a) alarm.innerHTML = `<b>LINKA STOJÍ ${fmt(a.dur_s)}</b>výroba beží, ale žiadna stanica nepracuje. Príčiny:
    <ul>${a.reasons.map(x=>`<li>${x.count}× ${x.text}${x.hint ? ` <span class="hint">→ ${x.hint}</span>` : ''}</li>`).join('')}</ul>`;

  orders.innerHTML = v.orders.length ? v.orders.map(o=>`<div class="ord ${o.status==='done'?'done':''}">
     <span class="z">Z${o.id}<small>priorita ${o.priority}</small></span><span class="code">${o.qty}× ${o.code}</span>
     <div><div class="bar"><i style="width:${(o.progress*100).toFixed(1)}%"></i></div>
      <div class="units">${o.units.map(u=>`<div class="bar" title="kus ${u.id}: ${pct(u.progress)}"><i class="${u.status==='done'?'done':''}" style="width:${(u.progress*100).toFixed(1)}%"></i></div>`).join('')}</div></div>
     <span class="pct num">${pct(o.progress)}</span>
     <span class="cnt num">${o.done_units} / ${o.qty} ${o.qty===1?'kus':(o.qty<5?'kusy':'kusov')}</span></div>`).join('')
    : '<div class="empty">Zatiaľ žiadne zákazky. Zadaj ich na hlavnej stránke MES.</div>';
}

function info(p){
  return `Pozícia ${p.pos}: ${p.name}` + (p.origin ? ` · ${p.origin}` : '') +
    (p.who ? ` · rezervované pre ${p.who}` : '') + (p.op ? ` · ${p.op}` : '');
}
function showInfo(){
  const p = lastStock.find(x=>x.pos===selPos);
  document.getElementById('rackinfo').textContent = p ? info(p) : '';
}
function pick(pos){ selPos = selPos===pos ? null : pos;
  if(!selPos) document.getElementById('rackinfo').textContent = 'Ťukni na pozíciu pre detail.';
  tick(); }

async function tick(){
  try{ render(await (await fetch('/api/linka')).json()); }catch(e){}
}
tick(); setInterval(tick, 500);
</script></body></html>"""

# ==============================================================================
# END SECTION: 1
# ==============================================================================

# ==============================================================================
# ========================= END OF FILE ========================================
# ==============================================================================
