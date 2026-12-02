# ==============================================================================
# FILENAME: katalog_page.py
# VERSION: 1.01.00
# AUTHOR: Claude (pre Petra)
# DATE: 2026-11-14
# LAST_MODIFIED: 2026-11-14
# CHANGES: v1.01.00 - FEATURE: [S1] Uložiť všetky zmeny (všetky upravené riadky naraz), počet neuložených,
# CHANGES:           upozornenie pri odchode zo stránky s neuloženými zmenami
# CHANGES: v1.00.00 - FEATURE: editor katalógu – varianty dosky a držiaka (pridať, upraviť názov
# CHANGES:           a čas, vyradiť/zapnúť, zmazať nepoužitý), spoločné časy operácií a dopravy
# DESCRIPTION:
#   HTML stránka /katalog (dáta a zápis cez /api/katalog v web.py). Zmeny sa ukladajú
#   do katalog_upravy.yaml a hneď platia pre MES, simulátor, optimalizátor a report.
#   NEROBÍ: nakupované diely, kapacity zásobníkov, počet paliet a pozícií skladu.
# USAGE:
#   from katalog_page import KATALOG_PAGE   # GET /katalog
# ==============================================================================

# ==============================================================================
# SECTION: 1 HTML STRÁNKA
# ==============================================================================

KATALOG_PAGE = """<!DOCTYPE html>
<html lang="sk"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>mini-MES – katalóg</title>
<style>
 body{font-family:system-ui,sans-serif;margin:1rem;max-width:1100px}
 h1{margin:.2rem 0} h2{margin:1.4rem 0 .4rem;font-size:1.1rem}
 .top{display:flex;gap:1.5rem;align-items:baseline;flex-wrap:wrap}
 .box{border:1px solid #ccc;border-radius:8px;padding:.6rem .8rem;margin:.5rem 0}
 table{border-collapse:collapse;width:100%;font-size:.92rem}
 td,th{border-bottom:1px solid #ddd;padding:.3rem .4rem;text-align:left;vertical-align:middle}
 input,button,select{font-size:.92rem;padding:.25rem .45rem}
 input.t{width:5.5em;font-variant-numeric:tabular-nums} input.n{width:16em}
 tr.off td{color:#888;background:#f6f5f1} tr.dirty td{background:#fff6dd}
 .used{color:#555;font-size:.85em} .msg{min-height:1.3em;font-weight:600}
 .ok{color:#1b7f35}.err{color:#b8322c} .note{color:#555;font-size:.88rem}
 .times{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:.4rem 1.6rem}
 .times label{display:flex;justify-content:space-between;align-items:center;gap:.5rem}
</style></head><body>
<div class="top"><h1>Katalóg – varianty a časy</h1><a href="/">← späť na MES</a>
 <span class="note" id="src"></span></div>
<div class="msg" id="msg"></div>
<p><button id="saveall" onclick="saveAll()" disabled>Uložiť všetky zmeny</button>
 <span class="note" id="dirtyinfo">žiadne neuložené zmeny</span></p>

<div id="parts"></div>

<h2>Spoločné časy</h2>
<div class="box"><div class="times" id="times"></div>
 <p><button onclick="saveTimes()">Uložiť časy</button>
 <span class="note">Montáž = čas jednej montážnej operácie (výrobok s N dielmi má N−1 operácií).
 Formát m:ss, napr. 0:48.</span></p></div>

<div class="box note">
 <b>Ako to funguje:</b> zmena sa uloží do súboru <code id="ovf">katalog_upravy.yaml</code> vedľa
 katalog.yaml a hneď platí pre plánovanie, optimalizátor, simulátor aj report. Rozbehnutá
 operácia dobehne v starom čase. Nový variant dostane ďalšie číslo a NC program
 (doska 100+číslo, držiak 200+číslo) – <b>na reálnej linke musí ten program existovať na stroji</b>.
 Variant, ktorý sa v tejto simulácii používa (zákazky, sklad, úlohy), sa nedá zmazať,
 len vyradiť z ponuky (nové zákazky ho nepoužijú).
 <p><button onclick="resetKat()">Obnoviť pôvodný katalóg</button> zruší všetky úpravy
 (súbor úprav sa odloží ako .bak).</p></div>

<script>
const PART_TITLE = {part0: 'Doska – frézovačka', part1: 'Držiak – sústruh'};
const esc = t => String(t ?? '').replace(/[&<>"]/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const fmt = s => { s=Math.round(s); const h=Math.floor(s/3600), m=Math.floor(s%3600/60), x=s%60;
  return (h? h+':'+String(m).padStart(2,'0') : m)+':'+String(x).padStart(2,'0'); };
let K = null;
function say(t, ok){ msg.textContent = t; msg.className = 'msg ' + (ok ? 'ok' : 'err'); }
async function call(method, url, body){
  const r = await fetch(url, {method, headers:{'Content-Type':'application/json'},
                              body: body ? JSON.stringify(body) : null});
  const j = await r.json().catch(()=>({}));
  if(!r.ok){ say(j.detail || 'chyba', false); return null; }
  return j;
}
function partTable(part){
  const rows = K.variants[part].map(x=>`<tr id="r-${part}-${x.v}" class="${x.aktivny?'':'off'}">
    <td><b>${x.code}</b></td><td>${x.program}</td>
    <td><input class="n" value="${esc(x.nazov)}" oninput="dirty('${part}',${x.v})"></td>
    <td><input class="t" value="${fmt(x.cas_s)}" oninput="dirty('${part}',${x.v})"></td>
    <td><label><input type="checkbox" ${x.aktivny?'checked':''} onchange="dirty('${part}',${x.v})"> v ponuke</label></td>
    <td><button onclick="saveVar('${part}',${x.v})">Uložiť</button>
     ${x.used ? `<span class="used">používa sa (${x.used}×)</span>` :
       `<button onclick="delVar('${part}',${x.v})">Zmazať</button>`}</td></tr>`).join('');
  return `<h2>${PART_TITLE[part]}</h2><div class="box"><table><thead><tr><th>Variant</th><th>NC program</th>
    <th>Názov</th><th>Čas</th><th>Ponuka</th><th></th></tr></thead><tbody>${rows}
    <tr><td><b>nový</b></td><td>–</td><td><input class="n" id="new-n-${part}" placeholder="názov (nepovinné)"></td>
    <td><input class="t" id="new-t-${part}" value="${fmt(K.default[part])}"></td><td></td>
    <td><button onclick="addVar('${part}')">Pridať variant</button></td></tr></tbody></table></div>`;
}
function render(){
  parts.innerHTML = partTable('part0') + partTable('part1');
  const labels = {vyskladnenie:'Vyskladnenie (sklad)', naskladnenie:'Naskladnenie (sklad)',
    kontrola:'Kontrola rozmeru dosky', montaz:'Montáž – 1 operácia', doprava:'Doprava medzi stanicami'};
  times.innerHTML = Object.entries(labels).map(([k,n])=>
    `<label>${n} <input class="t" data-k="${k}" value="${fmt(K.times[k])}"></label>`).join('');
  src.textContent = K.overlay ? `upravený katalóg (${K.file})` : 'pôvodný katalóg (bez úprav)';
  ovf.textContent = K.file;
}
function dirty(part, v){ document.getElementById(`r-${part}-${v}`).classList.add('dirty'); markDirty(); }
function dirtyRows(){ return [...document.querySelectorAll('tr.dirty')]; }
function timesDirty(){ return [...document.querySelectorAll('#times input')].some(e=>e.value!==e.defaultValue); }
function markDirty(){
  const n = dirtyRows().length + (timesDirty() ? 1 : 0);
  saveall.disabled = !n;
  dirtyinfo.textContent = n ? `neuložené: ${dirtyRows().length} variant(y)` +
    (timesDirty() ? ' + spoločné časy' : '') : 'žiadne neuložené zmeny';
}
addEventListener('beforeunload', e=>{ if(dirtyRows().length || timesDirty()){ e.preventDefault(); e.returnValue=''; } });
async function postVar(tr){
  const [, part, v] = tr.id.split('-'), inp = tr.querySelectorAll('input');
  return call('POST', '/api/katalog/variant', {part, v: +v, nazov: inp[0].value, cas: inp[1].value,
                                               aktivny: inp[2].checked});
}
async function saveAll(){
  let ok = 0;
  for(const tr of dirtyRows()){
    if(!await postVar(tr)) return;            // chyba: hláška ostane, riadky neuložené
    tr.classList.remove('dirty'); ok++;
  }
  if(timesDirty() && !await saveTimes(true)) return;
  say(`Všetky zmeny uložené (variantov: ${ok})`, true); load();
}
async function load(){
  const keep = dirtyRows().map(tr=>[tr.id, [...tr.querySelectorAll('input')].map(i=>i.type==='checkbox'?i.checked:i.value)]);
  const keepT = [...document.querySelectorAll('#times input')].filter(e=>e.value!==e.defaultValue)
    .map(e=>[e.dataset.k, e.value]);
  K = await (await fetch('/api/katalog')).json(); render();
  for(const [k, val] of keepT){ const e = document.querySelector(`#times input[data-k="${k}"]`); if(e) e.value = val; }
  for(const [id, vals] of keep){                 // neuložené úpravy iných riadkov ostanú
    const tr = document.getElementById(id); if(!tr) continue;
    tr.querySelectorAll('input').forEach((i,n)=>{ if(i.type==='checkbox') i.checked = vals[n]; else i.value = vals[n]; });
    tr.classList.add('dirty');
  }
  document.querySelectorAll('#times input').forEach(e=>e.oninput=markDirty);
  markDirty();
}
async function saveVar(part, v){
  const tr = document.getElementById(`r-${part}-${v}`);
  const j = await postVar(tr);
  if(j){ say(`Variant ${part==='part0'?'D':'H'}${v} uložený`, true); tr.classList.remove('dirty'); load(); }
}
async function addVar(part){
  const j = await call('POST', '/api/katalog/variant', {part, v: null,
    nazov: document.getElementById('new-n-'+part).value, cas: document.getElementById('new-t-'+part).value});
  if(j){ say(`Pridaný variant ${part==='part0'?'D':'H'}${j.v} (NC program ${j.program})`, true); load(); }
}
async function delVar(part, v){
  if(!confirm(`Zmazať variant ${part==='part0'?'D':'H'}${v}?`)) return;
  const j = await call('DELETE', `/api/katalog/variant/${part}/${v}`);
  if(j){ say('Variant zmazaný', true); load(); }
}
async function saveTimes(quiet){
  const t = {}; document.querySelectorAll('#times input').forEach(e=>t[e.dataset.k]=e.value);
  const j = await call('POST', '/api/katalog/times', t);
  if(j && !quiet){ say('Časy uložené', true);
    document.querySelectorAll('#times input').forEach(e=>e.defaultValue=e.value); load(); }
  if(j && quiet) document.querySelectorAll('#times input').forEach(e=>e.defaultValue=e.value);
  return j;
}
async function resetKat(){
  if(!confirm('Zrušiť všetky úpravy katalógu a vrátiť pôvodný katalog.yaml?')) return;
  const j = await call('POST', '/api/katalog/reset');
  if(j){ say('Platí pôvodný katalóg', true); load(); }
}
load();
</script></body></html>"""

# ==============================================================================
# END SECTION: 1
# ==============================================================================

# ==============================================================================
# ========================= END OF FILE ========================================
# ==============================================================================
