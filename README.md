<!--
==============================================================================
FILENAME: README.md
VERSION: 1.12.00
AUTHOR: Claude (pre Petra)
DATE: 2026-11-14
LAST_MODIFIED: 2026-11-23
CHANGES: v1.12.00 - DOC: inštalácia a spúšťanie na Linuxe (spoločný venv z config.yaml)
CHANGES: v1.11.01 - DOC: pravidelný prepočet plánu, Uložiť všetky zmeny v katalógu
CHANGES: v1.11.00 - DOC: editor katalógu (varianty, časy), expedícia, inventúra počas výroby
CHANGES: v1.10.00 - DOC: optimalizátor (stratégia Optimalizované, cieľ, predikcia, /plan), zrušenie dielov navyše
CHANGES: v1.09.00 - DOC: sklad pri novej simulácii Auto/Manuál, inventúra pozície, API /api/stock/{pos}
CHANGES: v1.08.00 - DOC: log výroby, strážca "linka stojí", polotovary v potrebe dielov, sklad na velíne,
CHANGES:           nové API logu, nastavenia log_dir a stall_alarm_s
CHANGES: v1.07.00 - DOC: neskoré priradenie dielov, čistá potreba, priorita, stratégia, Auto/Manuál,
CHANGES:           Štart/Stop, núdzový stop
CHANGES: v1.06.00 - DOC: porucha ako prepínač, automatický rozbeh, nepodarok, stavy PLC 4 a 5
CHANGES: v1.05.02 - DOC: balík pre Windows (install/start/stop/report.bat), odkaz na NAVOD.md
CHANGES: v1.05.01 - DOC: zablokovanie stanice po timeoute štartu a jej uvoľnenie
CHANGES: v1.05.00 - DOC: velín linky (/linka)
CHANGES: v1.04.01 - DOC: prednosť podľa zákazky, dôvod čakania aj pred obsadenou stanicou
CHANGES: v1.04.00 - DOC: report behu, mriežka skladu, nová simulácia zo stránky
CHANGES: v1.03.02 - DOC: voliteľné diely sa môžu opakovať (D3-H2-T-T)
CHANGES: v1.03.01 - DOC: posuvník času operácie (% katalógu), stav "v rade"
CHANGES: v1.03.00 - DOC: katalóg, výroba podľa kódu výrobku, sklad, zásobníky, handshake v2
CHANGES: v1.02.00 - DOC: GUI simulátora (sim_gui.py) a zásahy inštruktora
CHANGES: v1.01.00 - DOC: robustnosť (timeouty, obnova po páde) a reset zákazky
CHANGES: v1.00.00 - DOC: prvá verzia návodu ku kostre mini-MES
DESCRIPTION:
  Inštalácia, spustenie a architektúra kostry mini-MES pre Festo iCIM 3000.
USAGE:
  Čítať pred prvým spustením.
==============================================================================
-->

# mini-MES — v1.12

[![DOI](https://zenodo.org/badge/github/1480405754.svg)](https://doi.org/10.5281/zenodo.24747191)

> **Windows:** inštalácia a použitie krok za krokom sú v **[NAVOD.md](NAVOD.md)**
> (`install.bat` raz, potom `start.bat`). Tento súbor je technický popis.

Prototyp MES pre výrobnú linku so Siemens S7. Kostra beží **celá na stole**:
`sim_plc.py` simuluje PLC všetkých staníc, takže reálnu linku netreba.

## Inštalácia a spustenie na Linuxe

Jeden **spoločný venv pre všetky projekty**; cesta je v `config.yaml`:

```yaml
python:
  venv: ~/venv        # ~ = domovský priečinok; relatívna cesta = od priečinka mini-MES
```

```bash
unzip mini_mes_v1.12.00_*.zip && cd mini_mes
./install.sh          # vytvorí venv (ak na ceste nie je) + nainštaluje/aktualizuje balíky
./start.sh            # simulátor PLC + MES na pozadí, otvorí prehliadač
./stop.sh             # ukončenie
./report.sh           # report.html z mes.sqlite
```

- Ak venv na zadanej ceste **neexistuje, vytvorí sa** (`install.sh` aj `start.sh`, `report.sh`);
  ak existuje, ale chýbajú balíky mini-MES, doinštalujú sa. Cudzie balíky v spoločnom venv sa
  nemažú; `install.sh` len nainštaluje/aktualizuje `requirements.txt` (rozsahy verzií, nie pevné).
- Cesta, ktorá existuje a nie je venv (chýba `bin/python`), sa odmietne – nič sa neprepíše.
- Python na vytvorenie venv: `python3` (min. 3.10), iný: `PYTHON=python3.12 ./install.sh`.
  Debian/Ubuntu potrebuje `sudo apt install python3-venv`.
- `start.sh --no-sim` = len MES (reálne PLC), `--no-browser` = bez prehliadača (server, SSH).
  Procesy bežia na pozadí: PID v `run/`, výstup v `logs/sim_plc.out` a `logs/web.out`.
- Prístup z iného PC: `web.host` (a `sim_gui.host`) v `config.yaml` na `0.0.0.0`.
- Skripty sa dajú spustiť aj cez `bash install.sh` (ak by sa pri rozbalení stratili práva).

Windows: `install.bat` / `start.bat` – venv `.venv` v priečinku mini-MES (pozri `NAVOD.md`).
Ručne (ľubovoľný OS): `python -m venv <venv>` a `<venv>/bin/pip install -r requirements.txt`.
Python 3.10+ (testované na 3.13, python-snap7 3.5–3.6).

## Spustenie

Ručne (bez skriptov), dva terminály v adresári projektu s aktivovaným venv:

```bash
python sim_plc.py      # 1. simulované PLC (porty 10201–10205) + GUI simulátora
python web.py          # 2. MES engine + web
```

- **http://127.0.0.1:8000** — MES: nakonfiguruj výrobok, zadaj kusy a klikni na *Nová zákazka*
- **http://127.0.0.1:8001** — simulátor linky (strana PLC)

Simulátor bez GUI: `python sim_plc.py --no-gui`.

**Nová simulácia od nuly:** tlačidlo *Nová simulácia…* (zmaže zákazky, úlohy a históriu).
Sklad **Auto** = náhodne podľa seed (rovnaký seed = rovnaký stav), **Manuál** = počty
polotovarov, dosiek D1–D3, držiakov H1–H5 a výrobkov (`D2-H1:2, D3-H2-T:1`); položky sa
uložia od pozície 1. Formulár sa predvyplní aktuálnym skladom.
Pri prvom štarte (bez `mes.sqlite`) sa použije `mes.seed` z `config.yaml`.

## Velín linky (projektor)

**http://127.0.0.1:8000/linka** – schéma linky s dopravníkom, sklad v strede, stanice okolo.

| Semafor | Význam |
|---|---|
| 🔴 svieti | stanica pracuje |
| 🟢 svieti | stanica je voľná |
| 🔴 bliká | stanica stojí kvôli poruche (úloha čaká na reset na hlavnej stránke MES) |
| ⚪ sivá | bez spojenia s PLC |

Sklad v strede ukazuje v každej pozícii jej číslo, obsah (P-D/P-H = polotovar, D2, H3,
výrobok skrátene, napr. `D3H2+` = s voliteľnými dielmi) a pri rezervácii zákazku (Z#).
Ťuknutím na pozíciu sa pod skladom ukáže detail (obsah, pôvod, rezervácia, prebiehajúca
operácia). Pri zastavení linky je pod hlavičkou červený pruh **LINKA STOJÍ** s príčinami.

Pri každej stanici: čo sa práve robí (diel, program, zákazka, kus), priebeh operácie
s časom *uplynulo / zostáva* (podľa katalógu; pri prekročení *meškanie +m:ss*),
**práca spolu**, **vyťaženie** a **počet paliet v rade**. Ak pracuje a má úlohu s chybou,
ukáže ju červeným riadkom.

Stavové pruhy: **všetky zákazky** (hore, s odhadom konca), každá **zákazka** a pod ňou jej
**kusy**. Priebeh je vážený plánovaným časom operácií (frézovanie 5:38 váži viac ako
vyskladnenie 0:30); vyradená doska po nepodarku sa nezapočítava. Odhad konca = čas výroby +
zostávajúca plánovaná práca najviac zaťaženej stanice (dolná hranica).

Na Linuxe stačí prehliadač na celú obrazovku (F11). Stránka je bez externých fontov
a knižníc, funguje offline.

## Report behu

- **http://127.0.0.1:8000/report** – živý report (obnov stránku), alebo
- `python report.py [--config config.yaml] [-o report.html]` – súbor, funguje offline.

Obsah: súhrn (celkový čas, hotové kusy, výkon ks/h, úzke hrdlo), **Ganttov diagram staníc**
(farba = zákazka, šrafovaný červený pruh = chyba/nepodarok, detail po prejdení myšou),
vyťaženie staníc, dôvody a dĺžka čakania úloh, protokol zákaziek a pôvod dielov,
spotreba materiálu, sklad na konci a **log výroby** (varovania a alarmy + celý log).
Časy sú simulované, od prvej zákazky.

## Log výroby a strážca

Každá udalosť výroby sa zapisuje **priebežne** do databázy (tabuľka `prodlog`) a do
textového súboru **`logs/vyroba_RRRRMMDD.log`** (jeden na deň, ostáva aj po novej simulácii
a reštarte). Riadok: reálny čas | sim. čas | úroveň | zdroj | správa.

Čo sa zapisuje: štart MES a nová simulácia (počiatočný sklad), Štart/Stop, režim, stratégia,
nová zákazka a zmena priority, **prepočet potreby** (čo sa rozhodlo vyrobiť), štart a koniec
každej operácie (program, pozícia skladu, položka), porucha a jej odstránenie, nepodarok,
PLC nereaguje, opakované odoslanie, strata a obnova spojenia, **zmena dôvodu čakania** úlohy
(ten istý dôvod sa neopakuje), chyba, koniec úlohy a zákazky, zásahy obsluhy (reset,
doplnenie zásobníka, naskladnenie polotovarov).

Úrovne: `INFO`, `VAROVANIE` (porucha, nepodarok, chyba, nereaguje, spojenie), `ALARM`.

**Strážca „linka stojí“:** keď výroba beží, sú otvorené úlohy, žiadna stanica nepracuje a nič
nie je na ceste dlhšie ako `mes.stall_alarm_s` (predvolene 60 s sim.), MES vyhlási ALARM:
červený pruh na stránke MES aj na velíne so zhrnutím príčin a radou (napr. *11× chýba
materiál (polotovar – doska) → naskladni polotovary*). Zapíše sa raz do logu; keď sa linka
pohne, zapíše sa, ako dlho stála.

Prehliadač logu je na konci stránky MES (posledných 200 záznamov, filter, stiahnutie súboru);
report má sekciu varovaní a alarmov a celý log v rozbaľovacom zozname.

## Sklad v MES

Mriežka 48 pozícií: polotovar (P-D / P-H), doska, držiak, výrobok, prázdne;
čiarkovaný rámik = rezervované pre kus, oranžový rámik = prebieha operácia skladu.

**Inventúra:** klik na pozíciu → pod mriežkou sa dá zmeniť jej obsah (prázdne, polotovar,
doska, držiak, výrobok s kódom), aj počas výroby; rezervovanú pozíciu a pozíciu
s prebiehajúcou operáciou zmeniť nejde. Zmena sa zapíše do logu a potreba dielov
sa prepočíta. Na reálnej linke tak zosúladíš MES s fyzickým skladom.

**Expedícia:** *Expedovať hotové výrobky (N)* pod skladom odoberie všetky výrobky hotových
zákaziek (aj výrobky zadané ručne), *Expedovať (n)* pri hotovej zákazke len jej výrobky.
Pozície sa uvoľnia, zápis do logu. Výrobok otvorenej zákazky sa expedovať nedá.
Zásobníky pri montáži sú pruhy (červený pod 20 %).

## Katalóg – varianty a časy (`/katalog`)

Odkaz **Katalóg** na stránke MES. Pre dosku (frézovačka) a držiak (sústruh):

- **pridať variant** – dostane ďalšie číslo a NC program (doska 100 + číslo, držiak 200 + číslo,
  najviac 99), názov a čas; **na reálnej linke musí program existovať na stroji**,
- **upraviť** názov a čas, **vyradiť z ponuky** (nové zákazky ho nepoužijú; sklad a rozbehnuté
  zákazky áno) a znovu zapnúť,
- **zmazať** len variant, ktorý sa v tejto simulácii nepoužíva (zákazky, sklad, úlohy);
  aspoň jeden variant musí ostať aktívny,
- **spoločné časy**: vyskladnenie, naskladnenie, kontrola, montáž (1 operácia), doprava.

Upravené riadky sú žlté; **Uložiť všetky zmeny** uloží naraz všetky upravené varianty aj
spoločné časy (pri odchode zo stránky s neuloženými zmenami sa prehliadač opýta).

Úpravy sa ukladajú do **`katalog_upravy.yaml`** vedľa `katalog.yaml` (pôvodný súbor
s komentármi ostane): jeho varianty a časy nahradia tie z `katalog.yaml`. Platia hneď pre MES,
optimalizátor a report; simulátor si súbor znovu načíta do 1 s. Rozbehnutá operácia dobehne
v starom čase. Každá zmena je v logu. **Obnoviť pôvodný katalóg** súbor úprav odloží
(`.bak`) – ide to len vtedy, keď pôvodný katalóg pokryje všetky používané varianty.

## Výroba

Dielce, výrobky, časy a NC programy sú v `katalog.yaml` (kópia je v projekte
„HW kluč“ ako `mini-mes/katalog.yaml`).

**Kód výrobku:** `D<1–3>-H<1–5>[-T…][-Y…][-P…]` – doska, držiak, voliteľne Thermo, Hydro, Pero.
Voliteľné diely sa môžu opakovať (písmeno = 1 ks): `D3-H2-T-T` = 2× Thermo.
Montáží je počet dielov − 1 (po 0:48).

**Ako MES plánuje (neskoré priradenie dielov):**
1. Každý kus výrobku dostane **montážnu úlohu**: sklad (doska) → sklad (držiak) → montáž →
   sklad (výrobok). Diely sa mu **vopred nepriraďujú** – sú spoločné podľa variantu.
2. **Čistá potreba** pre každý variant dosky/držiaka: *treba* (montáže, ktoré diel ešte
   nevybrali) − *na sklade* − *vo výrobe*. Chýbajúce kusy = nové výrobné úlohy
   – doska: sklad → frézovačka → kontrola → sklad, držiak: sklad → sústruh → sklad.
   Výroba začne hneď; medzitým sa montuje z naskladnených dielov.
3. Vyrobený diel ide na sklad bez priradenia. Montáž si diely vezme až **pri štarte** –
   dostane ich tá, ktorá je podľa stratégie na rade (doska sa vyberie, držiak sa zároveň
   zarezervuje). Montáž začne, keď sú oba diely na sklade, zásobníky nie sú prázdne
   a sú 2 voľné palety.
4. Potreba sa prepočíta pri novej zákazke, nepodarku, zmene priority a stratégie; výrobné
   úlohy sa pritom „preradia“ (re-pegging) tej zákazke, ktorej potrebu práve kryjú.
5. Medzi stanicami doprava 0:20; v obehu najviac 8 paliet. Nepodarok → potreba sa
   prepočíta a vyrobí sa náhrada; pri montáži vznikne nová montáž kusu.

**Diely navyše:** keď potreba klesne (inventúrou pribudne diel na sklad), nezačaté výrobné
úlohy navyše sa zrušia (stav *cancelled*, zapíše sa do logu); rozbehnuté dobehnú na sklad.

**Riadenie výroby (panel v MES):**

- **Auto / Manuál** – Auto: výroba sa spustí sama po zadaní zákazky; Manuál: zákazky
  čakajú na **Štart** (dá sa medzitým meniť priorita).
- **Štart / Stop** – mäkký stop: rozbehnuté operácie dobehnú, nové sa nezačnú.
- **Stratégia** – *Poradie zadania (FIFO)*: prednosť má staršia zákazka;
  *Priorita*: najprv priorita 1 (najvyššia) … 5, potom poradie. Platí pre poradie na
  každej stanici (výroba dielov aj montáž) aj pre to, kto dostane diely zo skladu.
- **Priorita zákazky** 1–5 – pri zadaní aj neskôr v tabuľke zákaziek.
- **Optimalizované (plán)** – poradie zákaziek určí optimalizátor (nižšie).

## Optimalizátor a predikcia (`optimizer.py`)

Rýchly **model linky** (diskrétna simulácia) prehrá zvyšok výroby s rovnakými pravidlami
ako dispečing MES: stanica berie prvú pripravenú operáciu podľa poradia zákaziek; čaká sa
na diely, polotovary, zásobníky, palety, voľnú pozíciu skladu a dopravu; diely sa priraďujú
neskoro. Časy z katalógu + réžia handshake (3 × `poll_interval_s` × `time_scale`). Jeden
prepočet trvá milisekundy, takže optimalizátor vyskúša desiatky až stovky poradí:
začne z FIFO a Priority a potom presúva zákazky v poradí, kým sa cieľ zlepšuje
(limit `mes.opt_budget_s`).

**Cieľ plánu:** *najkratší celkový čas* (makespan) alebo *priorita* = vážený súčet časov
dokončenia (priorita 1 = 16×, 2 = 8×, 3 = 4×, 4 = 2×, 5 = 1×). Nedokončiteľné zákazky
(chýba materiál) sú vždy najhoršie.

**Kedy sa prepočíta:** automaticky pri novej zákazke, zmene priority, stratégie a cieľa,
inventúre, naskladnení polotovarov, nepodarku, expedícii a zmene katalógu; počas výroby aj
pravidelne každých `mes.opt_refresh_s` sim. s (predvolene 600 = 10 min, 0 = vypnuté);
ručne tlačidlom **Prepočítať plán**.
Pri stratégii *Optimalizované* sa poradie zapíše do zákaziek (`orders.seq`) a dispečing ho
použije; pri iných stratégiách je výsledok len porovnanie.

**Panel Plán a predikcia** (MES) ukazuje poradie a predikovaný koniec každej zákazky pre
optimalizované poradie, FIFO a Prioritu, koniec všetkého a vážený čas (najlepšie zelené).
**/plan** = Ganttove diagramy všetkých troch predikcií na spoločnej časovej osi.

Overenie (seed 42, 5 zákaziek, 10 kusov, zrýchlenie 60×): predikcia vs. skutočnosť do
±0,5 % celkového času. Optimalizované poradie skrátilo celkový čas o 1,5 % oproti FIFO
a o 3,5 % oproti Priorite – úzke hrdlo je frézovačka, poradie preto mení hlavne to, *kto*
skončí skôr (vážený čas FIFO 4690 s → optimalizované 3435 s). Predikcia je ideálny priebeh
bez porúch a nepodarkov.
- **Núdzový stop** je na linke (GUI simulátora): všetky stanice stoja ako pri poruche,
  po uvoľnení dokončia operácie.

Pri čakajúcej úlohe MES ukáže dôvod: *čaká na diely*, *chýba materiál*,
*prázdny zásobník*, *čaká na paletu*, *sklad plný*; paleta pred obsadenou stanicou je *v rade*.

**Zrýchlenie času:** `sim.time_scale` (predvolene 20×). Presnosť ≈ `poll_interval_s` × `time_scale`
na prechod stavu (0,6 s sim.). Na reálnej linke `time_scale: 1`.

## GUI simulátora

Stanice v rade, farba podľa stavu PLC, priebeh práce a živý obsah DB handshake vrátane
surových bajtov. **Prepínače** (vypnutý = sivý, zapnutý = červený; karta dostane alarmový pruh):

| Prepínač | Zapnutý | Vypnutý (MES pokračuje sám) |
|---|---|---|
| **Porucha** | stroj stojí (`status 4`), bežiaca operácia sa pozastaví | podľa voľby *Po odstránení poruchy* |
| **Zaseknutie** | stanica ignoruje štart; MES ju označí *nereaguje* (príkaz ostáva) | štart sa vykoná, operácia beží |
| **Odpojenie** | S7 server sa zastaví, stanica *offline* | MES sa znovu pripojí |

**Po odstránení poruchy:** *Dokončiť* (dorobí zvyšok), *Znova* (operácia celá odznova),
*Nepodarok* (diel vyradený, `status 5` → MES naplánuje náhradu; sklad túto voľbu nemá).

**Jednorazovo:** *Reštart PLC* (DB sa vynuluje → MES po `step_lost_timeout_s` pošle operáciu
znova od začiatku), na kontrole *Nepodarok* (bežiaca/ďalšia kontrola vyradí dosku).

Posuvníky menia za behu **čas operácie v % katalógu** (25–300 %, napr. pomalší stroj
posunie úzke hrdlo) a pravdepodobnosť chyby.

## Súbory

| Súbor | Úloha |
|---|---|
| `config.yaml` | stanice, IP/port, layout handshake, seed, zrýchlenie — **jediné, čo sa mení pri prechode na reálnu linku** |
| `katalog.yaml` | dielce, výrobky, časy, NC programy, pravidlá linky |
| `katalog.py` | načítanie katalógu, časy programov, rozbor kódu výrobku |
| `plc_adapter.py` | čítanie a zápis handshake cez S7 (snap7), jediné miesto, ktoré vie o PLC |
| `mes_core.py` | zákazky, úlohy, sklad, zásobníky (SQLite), plánovanie, stavový automat staníc |
| `optimizer.py` | model linky a hľadanie poradia zákaziek (predikcia, porovnanie stratégií) |
| `plan.py` | stránka /plan – Gantt predikcie |
| `katalog_page.py` | stránka /katalog – editor variantov a časov |
| `katalog_upravy.yaml` | úpravy katalógu z editora (vzniká pri prvej zmene) |
| `web.py` | webové UI + REST API (FastAPI), mriežka skladu, /report |
| `linka.py` | velín linky (HTML stránka pre /linka) |
| `report.py` | report behu z databázy (HTML: Gantt, vyťaženie, protokol, čakanie, materiál) |
| `sim_plc.py` | simulátor PLC (strana stanice) + zásahy inštruktora |
| `sim_gui.py` | webové GUI simulátora |
| `install.bat`, `start.bat`, `stop.bat`, `report.bat` | Windows: inštalácia, spustenie, ukončenie, report do súboru |
| `install.sh`, `start.sh`, `stop.sh`, `report.sh` | Linux: to isté, spoločný venv z `config.yaml` (`python.venv`) |
| `venv_lib.sh` | Linux: nájdenie / vytvorenie spoločného venv (používajú ho ostatné `.sh`) |
| `NAVOD.md` | návod na inštaláciu a použitie vo Windows |
| `logs/vyroba_RRRRMMDD.log` | log výroby (vzniká pri behu) |

## Handshake (dočasný)

DB100 v každej stanici:

| Offset | Typ | Kto píše | Význam |
|---|---|---|---|
| 0 | BYTE | MES | `cmd` 0 = nič, 1 = štart |
| 2 | INT | MES | `order_id` |
| 4 | BYTE | PLC | `status` 0 idle, 1 busy, 2 done, 3 error, 4 porucha (stojí), 5 nepodarok |
| 6 | BYTE | MES (nuluje PLC) | `ack` 1 = výsledok prevzatý |
| 8 | INT | MES | `program` – číslo NC programu / operácie |
| 10 | INT | MES | `param` – pozícia skladu / počet montáží |

`order_id` nesie číslo úlohy. Programy: 1 vyskladnenie, 2 naskladnenie, 101–103 frézovanie
dosky, 201–205 sústruženie držiaka, 301 kontrola, 401 montáž.

Priebeh: MES zapíše `order_id`, `program`, `param` a `cmd=1`, PLC nastaví `busy`, po práci
`done` / `error` / `nepodarok`, MES zapíše `ack=1` a `cmd=0`, PLC vráti `idle` a vynuluje `ack`.
Pri poruche PLC hlási `porucha` (4) a neprijíma príkazy; MES čaká bez timeoutu.

Stavový automat MES pre stanicu: `IDLE → STARTING → BUSY → FINISHING → IDLE` (+ `OFFLINE`).

## Robustnosť a chyby

| Situácia | Reakcia MES | Nastavenie |
|---|---|---|
| Porucha stroja (`status 4`) | čaká bez timeoutu; po odstránení PLC pokračuje | — |
| PLC nereaguje na štart (zaseknutý stroj) | stanica *nereaguje*, príkaz ostáva; keď PLC ožije, operácia sa rozbehne; ak sa príkaz v PLC stratí, pošle sa znova | `mes.start_timeout_s` |
| PLC počas práce hlási idle (napr. reštart PLC) | operácia sa pošle **znova od začiatku** | `mes.step_lost_timeout_s` |
| Stanica nahlási `nepodarok` (`status 5`) | diel vyradený, náhradná úloha; pri montáži nová doska + držiak + montáž | — |
| Stanica nahlási `error` | úloha = error → **Reset** v MES | — |
| MES spadol počas práce | pri štarte: rozpracované úlohy = error → Reset | — |

Chybnú úlohu vráti do výroby tlačidlo **Reset** v zozname úloh
(alebo API nižšie). Úloha pokračuje od chybnej operácie, hotové sa neopakujú.

## Prechod na reálnu linku

1. Zo zálohy pôvodného MES PC zistiť reálne tagy (DB, offsety, význam bitov).
2. Prepísať `handshake` v `config.yaml`. Ak sa reálny handshake líši štruktúrou
   (napr. bity namiesto bajtov), upraviť `plc_adapter.py`, sekciu 2 a 3.
3. Pri staniciach nastaviť `ip`, `port: 102`, `rack`, `slot` reálnych PLC.
4. `sim_plc.py` nespúšťať.

## API

- `GET /api/state` — stanice, zákazky, úlohy, sklad, zásobníky, sim. čas (JSON)
- `POST /api/orders` s telom `{"code": "D2-H4-T-P", "qty": 3, "priority": 1}` — nová zákazka
- `POST /api/orders/{id}/priority` s telom `{"priority": 1}` — zmena priority (1–5)
- `POST /api/control` s telom `{"mode": "manual", "running": true, "strategy": "priority"}`
  — režim, Štart/Stop, stratégia (každé pole voliteľné)
- `POST /api/jobs/{id}/reset` — chybnú úlohu vráti do výroby
- `POST /api/magazines/{part}/refill` — doplní zásobník (`part2` Thermo, `part3` Hydro, `part4` Pero)
- `POST /api/stock/blanks` s telom `{"part": "part0", "count": 5}` — naskladní polotovary
- `POST /api/reset` s telom `{"seed": 42}` — nová simulácia
- `GET /report` — report behu (HTML)
- `GET /linka` — velín linky, `GET /api/linka` — jeho dáta (JSON)
- `POST /api/reset` s telom `{"seed": 42, "stock": {"blank0": 10, "part0:D2": 3, "product:D2-H1": 1}}`
  — nová simulácia s ručným skladom (bez `stock` = náhodný)
- `POST /api/stock/{pos}` s telom `{"item": "part1:H3"}` alebo `{"item": null}` — inventúra pozície
- `GET /katalog`, `GET /api/katalog`; `POST /api/katalog/variant` s telom
  `{"part": "part0", "v": null, "nazov": "doska s drážkou", "cas": "3:00", "aktivny": true}`
  (v = null → nový), `DELETE /api/katalog/variant/{part}/{v}`, `POST /api/katalog/times`
  s telom `{"montaz": "0:48", "doprava": "0:20"}`, `POST /api/katalog/reset`
- `POST /api/ship` s telom `{"order_id": 3}` alebo `{"order_id": null}` — expedícia
- `GET /api/plan[?bars=true]` — výsledok optimalizátora, `POST /api/plan` — prepočítať teraz,
  `GET /plan` — Gantt predikcie; `POST /api/control` prijíma aj `"strategy": "opt"` a
  `"objective": "makespan" | "priority"`
- `GET /api/log?limit=200&level=INFO|VAROVANIE|ALARM` — log výroby (najnovšie prvé)
- `GET /api/log/files` — denné súbory logu, `GET /log/vyroba_RRRRMMDD.log` — stiahnutie
- `GET /api/state` obsahuje aj `alarm` (strážca) a `net` (potreba dielov vrátane polotovarov)
- simulátor: `POST /api/sim/estop` — núdzový stop celej linky (prepínač)

## Licencia

Copyright © 2025-2026 Peter Košťál.

Tento program je slobodný softvér: môžete ho šíriť a upravovať podľa podmienok
GNU Affero General Public License, ktorú vydala Free Software Foundation, verzie 3
alebo (podľa vašej voľby) ktorejkoľvek neskoršej verzie (SPDX: `AGPL-3.0-or-later`).
Plné znenie licencie je v súbore [LICENSE](LICENSE).

## Ako citovať

Košťál, P. (2026). *miniMES* (verzia 1.12.0) [Softvér]. Zenodo. https://doi.org/10.5281/zenodo.24747192

- DOI tejto verzie (1.12.0): [10.5281/zenodo.24747192](https://doi.org/10.5281/zenodo.24747192), používajte pri citovaní v publikáciách.
- DOI všetkých verzií (vždy najnovšia): [10.5281/zenodo.24747191](https://doi.org/10.5281/zenodo.24747191).
- Archív zdrojového kódu v Software Heritage: [swh:1:snp:64e713b247265f74bcb53eb70bcbce8f5929fa1e;origin=https://github.com/pkpetko/mimiMES](https://archive.softwareheritage.org/swh:1:snp:64e713b247265f74bcb53eb70bcbce8f5929fa1e;origin=https://github.com/pkpetko/mimiMES)

Strojovo čitateľné údaje na citovanie sú v súbore [CITATION.cff](CITATION.cff)
(na GitHube tlačidlo *Cite this repository*).

## Poznámka k vývoju

Pri vývoji softvéru boli použité nástroje umelej inteligencie (Claude od Anthropic).

<!--
==============================================================================
========================= END OF FILE ========================================
==============================================================================
-->
