<!--
==============================================================================
FILENAME: mini_mes_popis_systemu.md
VERSION: 1.12.00
AUTHOR: Claude (pre Petra)
DATE: 2026-11-23
LAST_MODIFIED: 2026-11-23
CHANGES: v1.12.00 - DOC: podrobný popis systému mini-MES (architektúra, funkcie, vlastnosti)
DESCRIPTION:
  Technický a funkčný popis mini-MES v1.12 – náhrady MES CIROS pre linku Festo iCIM 3000.
==============================================================================
-->

# mini-MES – popis systému

**Verzia systému:** 1.12.00 (balík `mini_mes_v1.12.00_20261123.zip`)
**Platforma:** Windows 10/11, Linux · Python 3.10+ · FastAPI · SQLite · python-snap7

---

## Obsah

1. [Účel a kontext](#1-účel-a-kontext)
2. [Prehľad architektúry](#2-prehľad-architektúry)
3. [Model výroby](#3-model-výroby)
4. [Komunikácia s PLC](#4-komunikácia-s-plc)
5. [Plánovanie a dispečing](#5-plánovanie-a-dispečing)
6. [Riadenie výroby](#6-riadenie-výroby)
7. [Optimalizátor a predikcia](#7-optimalizátor-a-predikcia)
8. [Sklad, zásobníky a materiál](#8-sklad-zásobníky-a-materiál)
9. [Simulátor PLC a poruchy](#9-simulátor-plc-a-poruchy)
10. [Monitorovanie: MES, velín, log, report](#10-monitorovanie-mes-velín-log-report)
11. [Katalóg a jeho editor](#11-katalóg-a-jeho-editor)
12. [Dáta a perzistencia](#12-dáta-a-perzistencia)
13. [Konfigurácia](#13-konfigurácia)
14. [Inštalácia a spúšťanie](#14-inštalácia-a-spúšťanie)
15. [REST API](#15-rest-api)
16. [Robustnosť a správanie pri chybách](#16-robustnosť-a-správanie-pri-chybách)
17. [Overené vlastnosti](#17-overené-vlastnosti)
18. [Obmedzenia a známe body](#18-obmedzenia-a-známe-body)
19. [Prechod na reálnu linku](#19-prechod-na-reálnu-linku)
20. [História verzií](#20-história-verzií)

---

## 1. Účel a kontext

Školská výrobná linka **Festo iCIM 3000** (2010) je riadená PLC Siemens S7 v jednotlivých
staniciach. Pôvodný výrobný informačný systém **CIROS** je bez licencie (USB licenčný kľúč
sa stratil). Nový komerčný systém je pre školu finančne nedostupný.

**mini-MES** je vlastný, jednoduchý a otvorený MES, ktorý:

- prijíma **zákazky** na výrobky a rozkladá ich na výrobné úlohy a operácie na staniciach,
- rozhoduje, **čo sa vezme zo skladu a čo sa vyrobí**, a v akom poradí,
- **riadi stanice** cez jednoduchý handshake v dátovom bloku PLC (posiela číslo programu,
  číta stav),
- **ukazuje stav linky** (MES stránka, velín na projektor), píše **log** a robí **report**,
- obsahuje **simulátor PLC**, takže sa dá vyvíjať, testovať a učiť bez reálnej linky,
- obsahuje **optimalizátor poradia** zákaziek s predikciou ako didaktický nástroj.

Primárny účel je **výučba automatizovaných výrobných systémov**: zákazky, plánovanie,
úzke hrdlo, priority, poruchy, nepodarky, sklad, rozpracovanosť a ich vplyv na priebeh výroby.

Systém **nerieši** bezpečnosť strojov (tá ostáva v PLC a hardvérových núdzových stopoch),
používateľov a prihlasovanie, ani ERP funkcie (nákup, ceny, termíny dodania).

---

## 2. Prehľad architektúry

```mermaid
flowchart LR
    subgraph PC["PC s mini-MES"]
        WEB["web.py<br/>FastAPI :8000"] --- CORE["mes_core.py<br/>MesEngine"]
        CORE --- DB[("mes.sqlite")]
        CORE --- OPT["optimizer.py<br/>model linky"]
        CORE --- KAT["katalog.py<br/>katalog.yaml + _upravy"]
        CORE --- ADP["plc_adapter.py<br/>snap7 klient"]
        CORE --- LOG["logs/vyroba_*.log"]
    end
    ADP -- "S7 / ISO-on-TCP<br/>DB100 handshake" --> PLC1["PLC Sklad"]
    ADP --> PLC2["PLC Sústruh"]
    ADP --> PLC3["PLC Frézovačka"]
    ADP --> PLC4["PLC Montáž"]
    ADP --> PLC5["PLC Kontrola"]
    subgraph SIM["Simulátor (namiesto reálnych PLC)"]
        SPLC["sim_plc.py<br/>snap7 servery :10201–10205"] --- SGUI["sim_gui.py :8001"]
    end
    BROWSER["Prehliadač: MES, velín,<br/>report, plán, katalóg"] --> WEB
    INSTR["Inštruktor: poruchy"] --> SGUI
```

### Komponenty

| Súbor | Úloha |
|---|---|
| `mes_core.py` | **jadro**: databáza a migrácia schémy, stavový automat staníc, plánovanie (neskoré priradenie dielov, čistá potreba), dispečing, stratégie, riadenie Štart/Stop, log výroby, strážca „linka stojí“, expedícia, editor katalógu, vlákno optimalizátora |
| `plc_adapter.py` | jediné miesto, ktoré „vie“ o PLC: čítanie a zápis handshake cez S7 (python-snap7) |
| `optimizer.py` | snímka stavu, rýchly diskrétny model linky, hľadanie poradia zákaziek |
| `katalog.py` | načítanie katalógu, časy programov, rozbor kódu výrobku, varianty, súbor úprav |
| `web.py` | webové UI MES a REST API |
| `linka.py` | velín linky (`/linka`) |
| `report.py` | report behu (`/report`, `report.html`) |
| `plan.py` | Gantt predikcie (`/plan`) |
| `katalog_page.py` | editor katalógu (`/katalog`) |
| `sim_plc.py` | simulátor PLC staníc (snap7 servery), zásahy inštruktora |
| `sim_gui.py` | webové GUI simulátora |
| `config.yaml` | fyzický svet: stanice, adresy, handshake, zrýchlenie, nastavenia MES, venv |
| `katalog.yaml` | dielce, výrobky, časy, NC programy, pravidlá linky |
| `*.bat` / `*.sh` | inštalácia, spustenie, ukončenie, report (Windows / Linux) |

### Procesy a vlákna

- **Proces MES** (`web.py`): HTTP server + `MesEngine` s dvoma vláknami:
  - **vlákno `mes`** – cyklus s periódou `poll_interval_s` (0,03 s): obslúži každú stanicu
    (stavový automat), každý 5. cyklus obnoví dôvody čakania a skontroluje strážcu; commit DB,
  - **vlákno `opt`** – prepočet plánu na požiadanie (zmena) alebo pravidelne.
- **Proces simulátora** (`sim_plc.py`): päť snap7 serverov (jeden na stanicu), simulačný
  cyklus 0,02 s, GUI simulátora na porte 8001; sleduje zmeny katalógu a znovu ho načíta.

Všetok stav je v SQLite pod jedným zámkom (`RLock`) – MES je jednoprocesový a konzistentný.

### Čas

- **Simulovaný čas** = reálny čas od začiatku simulácie × `time_scale` (predvolene 20×).
  Všetky časy v UI, logu, reporte a predikcii sú simulované.
- Reálna linka: `time_scale: 1`.

---

## 3. Model výroby

### Dielce

| Diel | Typ | Kde | Čas | Varianty |
|---|---|---|---|---|
| **part0 – Doska** | vyrábaný | frézovačka, potom kontrola rozmeru | 5:38 + kontrola 1:28 | D1–D3 (editovateľné) |
| **part1 – Držiak** | vyrábaný | sústruh | 2:50 | H1–H5 (editovateľné) |
| **part2 – Thermo** | nakupovaný | zásobník pri montáži (20 ks) | – | – |
| **part3 – Hydro** | nakupovaný | zásobník pri montáži (20 ks) | – | – |
| **part4 – Pero** | nakupovaný | zásobník pri montáži (20 ks) | – | – |

Vyrábané diely vznikajú z **polotovarov** (`blank0` pre dosku, `blank1` pre držiak), ktoré
sú na sklade. Varianty sa líšia číslom NC programu, prípadne názvom a časom.

### Výrobok a jeho kód

Výrobok = vždy **doska + držiak** + voliteľné nakupované diely, ktoré sa **môžu opakovať**:

```
D<variant dosky>-H<variant držiaka>[-T...][-Y...][-P...]
T = Thermo, Y = Hydro, P = Pero, písmeno = 1 kus
```

Príklady: `D1-H1`, `D2-H4-T-P`, `D3-H2-T-T` (2× Thermo), `D3-H5-T-Y-P`.

**Montáž:** počet montážnych operácií = počet dielov − 1, každá 0:48.
`D1-H1` = 1 operácia (0:48), `D3-H2-T-T` = 3 operácie (2:24).

### Postupy (routing)

| Úloha | Operácie |
|---|---|
| **doska** (part0) | sklad: vyskladniť polotovar → frézovačka: program 10v → kontrola: 301 → sklad: naskladniť dosku |
| **držiak** (part1) | sklad: vyskladniť polotovar → sústruh: program 20v → sklad: naskladniť držiak |
| **montáž** (kus výrobku) | sklad: vyskladniť dosku → sklad: vyskladniť držiak → montáž: 401 (param = počet operácií) → sklad: naskladniť výrobok |

- **Doprava** medzi rôznymi stanicami 0:20; dve operácie za sebou na tej istej stanici
  (sklad → sklad) sú bez dopravy.
- **Palety:** 8 v obehu. Výroba dielu drží 1 paletu, montáž 2 (doska a držiak každý na svojej),
  po montáži 1 (výrobok). Paleta sa uvoľní koncom úlohy. Počet paliet obmedzuje rozpracovanosť.
- **Sklad:** 48 pozícií, 1 pozícia = 1 paleta = 1 kus. Vyskladnenie aj naskladnenie 0:30.

### NC programy (čísla, ktoré MES posiela do PLC)

| Program | Stanica | Význam | Param |
|---|---|---|---|
| 1 | sklad | vyskladnenie | pozícia skladu |
| 2 | sklad | naskladnenie | pozícia skladu |
| 100 + v | frézovačka | doska variant v (101–199) | – |
| 200 + v | sústruh | držiak variant v (201–299) | – |
| 301 | kontrola | kontrola rozmeru dosky | – |
| 401 | montáž | montáž | počet montážnych operácií |

### Hierarchia objektov

```
Zákazka (orders)       napr. Z3: 2× D2-H4-T, priorita 1
 └─ Kus (units)         jeden výrobok zákazky
     └─ Úloha montáže (jobs, kind=assembly)
 Úlohy výroby dielov (jobs, kind=part0/part1, unit_id = 0)
     – vyrábajú „na sklad“, potrebu ktorej zákazky kryjú, určuje for_order
 └─ Operácie (ops)      jedna operácia na jednej stanici (program, param)
```

### Odvodené vlastnosti linky

- **Úzke hrdlo:** frézovačka (5:38 na dosku). Teoretický strop ≈ 3600 / 338 ≈ **10,6 výrobku/h**,
  ak sa vyrábajú všetky dosky.
- Poradie zákaziek preto mení celkový čas málo (jednotky %), ale výrazne mení, **ktorá
  zákazka skončí kedy** (pozri kap. 7).

---

## 4. Komunikácia s PLC

### Handshake v dátovom bloku (DB100, 12 bajtov, dočasný návrh)

| Offset | Pole | Typ | Píše | Význam |
|---|---|---|---|---|
| 0 | `cmd` | BYTE | MES | 0 = nič, 1 = štart |
| 2 | `order_id` | INT | MES | číslo úlohy (big-endian) |
| 4 | `status` | BYTE | PLC | 0 idle, 1 busy, 2 done, 3 error, 4 porucha, 5 nepodarok |
| 6 | `ack` | BYTE | MES | 1 = MES prevzal výsledok (PLC nuluje) |
| 8 | `program` | INT | MES | číslo NC programu / operácie |
| 10 | `param` | INT | MES | pozícia skladu / počet montážnych operácií |

Číslo DB, veľkosť a offsety sú v `config.yaml` (`handshake`). Ide o **dočasný** návrh, kým
nie je známe rozhranie pôvodného systému (kap. 19).

### Priebeh jednej operácie

```
MES: program, param, order_id → cmd = 1
PLC: status = 1 (busy) ............ práca stroja
PLC: status = 2 (done) | 3 (error) | 5 (nepodarok)
MES: zaznamená výsledok → ack = 1, cmd = 0
PLC: status = 0 (idle), ack = 0
```

`status = 4` (porucha) môže prísť kedykoľvek počas práce; operácia stojí, kým porucha trvá.

### Stavový automat stanice v MES

```
OFFLINE ──pripojenie──► IDLE ──štart──► STARTING ──busy──► BUSY ──done/error/scrap──► FINISHING ──idle──► IDLE
   ▲                                                                                      │
   └──────────────── chyba spojenia / čítania / zápisu (z ktoréhokoľvek stavu) ─────────────┘
```

- **IDLE**: MES si vyžiada od plánovača ďalšiu operáciu pre stanicu (`next_op`).
- **STARTING**: čaká na busy. Ak PLC nereaguje do `start_timeout_s` (10 s), stanica sa označí
  *nereaguje* (zaseknutá) a MES čaká ďalej. Ak PLC medzitým vynulovalo príkaz, MES ho pošle
  znova. Porucha počas štartu sa toleruje.
- **BUSY**: ak PLC počas práce hlási idle dlhšie ako `step_lost_timeout_s` (5 s, napríklad
  reštart PLC), MES operáciu pošle znova.
- **FINISHING**: potvrdenie (ack) a čakanie na idle.
- **OFFLINE**: po obnove spojenia MES pokračuje rozbehnutou operáciou.

Zmeny stavu (porucha a jej koniec, nereaguje, opakované odoslanie, strata a obnova spojenia,
štart a koniec operácie) sa zapisujú do logu výroby.

---

## 5. Plánovanie a dispečing

### Neskoré priradenie dielov a čistá potreba

Diely sa kusom výrobku **nepriraďujú vopred** – sú spoločné podľa variantu. Pre každý variant
dosky a držiaka MES počíta:

```
čistá potreba = treba (montáže, ktoré diel ešte nevybrali zo skladu)
                − na sklade − vo výrobe
```

- Chýbajúce kusy sa hneď stanú **výrobnými úlohami** (diel sa vyrába „na sklad“). Medzitým sa
  montuje z dielov, ktoré už na sklade sú.
- Výrobná úloha si pamätá, **potrebu ktorej zákazky kryje** (`for_order`), čím sa riadi jej
  priorita na staniciach. Pri každom prepočte sa úlohy **preradia** (re-pegging) podľa aktuálneho
  poradia zákaziek.
- **Diely navyše:** keď potreba klesne (inventúrou pribudne diel), nezačaté výrobné úlohy navyše
  sa **zrušia** (stav `cancelled`). Rozbehnuté úlohy dobehnú a diel ostane na sklade.
- Potreba sa prepočíta pri novej zákazke, zmene priority, stratégie, inventúre a nepodarku.

### Kto dostane diel zo skladu

Montáž si dosku vyskladní **až pri štarte** a zároveň si **rezervuje držiak** (pozícia
`unit_id`). Diel dostane tá montáž, ktorá je podľa stratégie na rade a môže začať.

### Podmienky štartu operácie (blokátory)

Operácia na voľnej stanici začne, len ak nie je blokovaná. Dôvod sa zobrazí pri úlohe a zapíše
do logu, ale len keď sa zmení:

| Dôvod | Kedy |
|---|---|
| *čaká na diely (doska / držiak)* | montáž: chýba doska alebo držiak správneho variantu |
| *chýba materiál (polotovar – …)* | výroba dielu: na sklade nie je polotovar |
| *prázdny zásobník (…)* | montáž: v zásobníku nie je dosť Thermo / Hydro / Pero |
| *čaká na paletu* | nie sú voľné palety (montáž potrebuje 2) |
| *sklad plný* | naskladnenie: nie je voľná pozícia |
| *v rade* | nič neblokuje, stanica je obsadená |

### Dispečing

Keď je stanica voľná, MES vyberie **prvú pripravenú, neblokovanú operáciu** pre túto stanicu
v poradí podľa stratégie. Blokovaná operácia sa preskočí (work-conserving dispečing), takže
stanice súbežne pracujú na rôznych zákazkách.

### Stratégie poradia

| Stratégia | Poradie |
|---|---|
| **FIFO** (poradie zadania) | zákazka, potom kus, potom úloha |
| **Priorita** | priorita 1 (najvyššia) … 5, pri rovnakej priorite poradie zadania |
| **Optimalizované** | poradie zákaziek z optimalizátora (`orders.seq`) |

Stratégia platí rovnako pre poradie na staniciach (výroba dielov aj montáž) aj pre to, kto
dostane diely zo skladu.

### Nepodarok

- **Kontrola dosky** hlási nepodarok: doska sa vyradí, potreba sa prepočíta a vyrobí sa náhrada.
- **Montáž** hlási nepodarok: kus sa vráti do čakania, rezervácie sa uvoľnia, vznikne nová
  montáž a podľa potreby sa vyrobia nové diely.

---

## 6. Riadenie výroby

Ovládací panel na stránke MES:

| Prvok | Funkcia |
|---|---|
| **Auto / Manuál** | Auto: výroba sa spustí sama po zadaní zákazky. Manuál: zákazky čakajú na Štart. |
| **Štart / Stop** | Štart spustí dispečing. **Stop je mäkký**: rozbehnuté operácie dobehnú, nové sa nezačnú. |
| **Stratégia** | FIFO / Priorita / Optimalizované |
| **Cieľ plánu** | najkratší celkový čas / priorita (vážený čas) |
| **Prepočítať plán** | okamžitý prepočet optimalizátora |
| **Priorita zákazky** | 1–5 pri zadaní, zmeniteľná kedykoľvek v tabuľke zákaziek |

**Núdzový stop** je v GUI simulátora: všetky stanice naraz prejdú do poruchy a po uvoľnení
dokončia rozpracované operácie. Na reálnej linke je núdzový stop vždy hardvérový.

Nastavenie (režim, stratégia, cieľ, Štart/Stop) sa ukladá do DB a platí aj po reštarte MES.

---

## 7. Optimalizátor a predikcia

### Princíp

1. **Snímka stavu** (`capture`): otvorené zákazky a úlohy so zvyšnými operáciami, bežiace
   operácie a ich uplynulý čas, sklad (voľné, dostupné, rezervované), zásobníky, palety.
2. **Model linky** (`simulate`): diskrétna simulácia zvyšku výroby s **rovnakými pravidlami ako
   dispečing MES** (blokátory, palety, sklad, doprava, neskoré priradenie dielov a ich
   preradenie podľa skúšaného poradia). Časy z katalógu + **réžia handshake**
   3 × `poll_interval_s` × `time_scale` na operáciu. Jeden beh trvá milisekundy.
3. **Hľadanie** (`optimize`): štart z lepšieho z poradí FIFO a Priorita, potom lokálne hľadanie
   **presunom zákazky na iné miesto v poradí** (prvé zlepšenie sa prijme), až kým sa cieľ
   zlepšuje. Limit je `opt_budget_s` (1,5 s) alebo 3000 vyhodnotení. Pri 5 zákazkách
   ≈ 46 poradí za 0,1 s.

### Ciele

| Cieľ | Minimalizuje |
|---|---|
| **makespan** (najkratší celkový čas) | koniec poslednej zákazky; pri zhode vážený čas |
| **priority** (vážený čas) | Σ váha × čas dokončenia; váha priorita 1 = 16, 2 = 8, 3 = 4, 4 = 2, 5 = 1 |

Nedokončiteľné zákazky (napríklad chýba materiál) sú vždy horšie ako dokončené.

### Prepočet plánu

- **automaticky** pri novej zákazke, zmene priority, stratégie a cieľa, inventúre, naskladnení
  polotovarov, nepodarku, expedícii a zmene katalógu (viac zmien naraz = jeden prepočet),
- **pravidelne** počas výroby každých `opt_refresh_s` simulovaných sekúnd (600 s; 0 = vypnuté).
  Pri stratégii Optimalizované to funguje ako plánovanie s posuvným horizontom,
- **ručne** tlačidlom Prepočítať plán.

Pri stratégii **Optimalizované** sa poradie zapíše do zákaziek a dispečing ho použije. Pri
ostatných stratégiách je výsledok len porovnanie.

### Zobrazenie

- **Panel Plán a predikcia** (MES): poradie zákaziek, predikovaný koniec každej zákazky pre
  tri stratégie vedľa seba (optimalizované, FIFO, priorita), koniec všetkého a vážený čas.
  Najlepšia hodnota je zelená, aktívna stratégia podfarbená, „nedokončí“ znamená chýbajúci
  materiál.
- **`/plan`**: Ganttove diagramy všetkých troch predikcií na spoločnej časovej osi.

### Presnosť (overené)

Seed 42, 5 zákaziek, 10 kusov, zrýchlenie 60×:

| Stratégia | Predikcia | Skutočnosť | Odchýlka |
|---|---|---|---|
| FIFO | 59:22 | 59:31 | +0,3 % |
| Priorita | 1:00:33 | 1:00:47 | +0,4 % |
| Optimalizované (makespan) | 58:34 | 58:38 | +0,1 % |

Optimalizované poradie skrátilo celkový čas o 1,5 % oproti FIFO a o 3,5 % oproti Priorite.
Vážený čas pri FIFO 4690 s, pri optimalizovanom poradí 3435 s. Predikcia je ideálny priebeh
bez porúch a nepodarkov.

---

## 8. Sklad, zásobníky a materiál

### Počiatočný stav (Nová simulácia)

- **Auto:** náhodne podľa `seed` (6–12 polotovarov dosky, 6–12 polotovarov držiaka, 1–4 dosky
  a 1–5 držiakov náhodných aktívnych variantov, náhodné pozície). Rovnaký seed = rovnaký stav,
  takže behy sa dajú porovnávať.
- **Manuál:** počty polotovarov, dosiek, držiakov a výrobkov (`D2-H1:2, D3-H2-T:1`). Položky
  sa uložia od pozície 1. Formulár sa predvyplní aktuálnym skladom a kontroluje súčet voči 48.

Nová simulácia zmaže zákazky, úlohy, históriu a log v DB (súbor logu ostáva) a výroba po nej
stojí.

### Počas výroby

- **Inventúra:** klik na pozíciu → zmena obsahu (prázdne, polotovar, doska, držiak, výrobok
  s kódom). Ide **aj počas výroby**. Rezervovaná pozícia a pozícia s prebiehajúcou operáciou
  sa meniť nedajú. Zápis do logu a prepočet potreby.
- **Polotovary:** +5 polotovar dosky / držiaka. V tabuľke Potreba dielov tlačidlo
  **naskladniť** doplní presne chýbajúci počet.
- **Zásobníky** Thermo / Hydro / Pero: tlačidlo Doplniť (na plnú kapacitu 20).
- **Expedícia:** *Expedovať hotové výrobky (N)* odoberie všetky výrobky hotových zákaziek (aj
  ručne zadané výrobky bez zákazky), *Expedovať (n)* pri hotovej zákazke len jej výrobky.
  Výrobok otvorenej zákazky expedovať nejde.

### Potreba dielov (tabuľka v MES)

Pre každý variant dosky a držiaka a pre oba polotovary: **treba / na sklade / vo výrobe /
chýba**. Nedostatok polotovarov je vidieť hneď po zadaní zákaziek, ešte predtým, než linka
zastane.

---

## 9. Simulátor PLC a poruchy

`sim_plc.py` spustí pre každú stanicu **snap7 server** s rovnakým DB100 ako reálne PLC.
Simulovaná stanica vykonáva handshake a operáciu trvá podľa katalógu (÷ `time_scale`).
MES nevie, či hovorí so simulátorom, alebo s reálnym PLC.

### GUI simulátora (http://127.0.0.1:8001)

| Zásah | Typ | Účinok |
|---|---|---|
| **Porucha** | prepínač (sivý = vypnutá, červený „ZAPNUTÁ“) | stanica hlási poruchu (status 4), operácia stojí |
| **Po odstránení poruchy** | voľba | *Dokončiť* – operácia pokračuje; *Znova* – začne od začiatku; *Nepodarok* – operácia skončí nepodarkom (nie na sklade) |
| **Zaseknutie** | prepínač | PLC nereaguje na štart |
| **Offline** | prepínač | PLC nedostupné (server zastavený) |
| **Reštart PLC** | jednorazovo | PLC stratí rozbehnutý krok, MES ho pošle znova |
| **Nepodarok** | jednorazovo (kontrola) | najbližší výsledok kontroly = nepodarok |
| **NÚDZOVÝ STOP** | prepínač pre celú linku | všetky stanice v poruche; po uvoľnení dokončia operácie |
| Parametre | čísla | násobok času, náhodná chybovosť |

Po odstránení poruchy sa linka **rozbehne sama**, netreba nič potvrdzovať v MES.
Ak sa pokazí úzke hrdlo (frézovačka), ostatné stanice dorobia rozpracované a čakajú. Je to
očakávané správanie a dobrá téma na výučbu.

---

## 10. Monitorovanie: MES, velín, log, report

### Stránka MES (http://127.0.0.1:8000)

Ovládací panel, panel **Plán a predikcia**, alarm **LINKA STOJÍ**, konfigurátor výrobku
a zadanie zákazky, tabuľka **zákaziek** (priorita, priebeh, pôvod dielov, priebežný čas,
expedícia), **Potreba dielov**, tabuľka **úloh** (krok, stanica, stav, dôvod čakania, zákazka,
reset chybnej úlohy), **mriežka skladu** s inventúrou, **zásobníky**, **log výroby**, panel
**Nová simulácia** a odkazy na velín, report, plán a katalóg.

### Velín (`/linka`, na projektor)

- **semafor pri stanici:** červená = pracuje, zelená = voľná, bliká = porucha alebo nereaguje,
  sivá = bez spojenia,
- čo sa robí (zákazka, kus, operácia), **uplynulo / zostáva**, práca spolu, vyťaženie, počet
  paliet v rade,
- **stavové pruhy** zákaziek a kusov a celkový priebeh s odhadom konca,
- stav výroby (beží / zastavená, režim, stratégia) a priorita zákaziek,
- **sklad** s číslom pozície, obsahom (P-D / P-H polotovar, D2, H3, výrobok skrátene)
  a zákazkou pri rezervácii; ťuknutím na pozíciu sa zobrazí detail,
- červený pruh **LINKA STOJÍ** s príčinami.

### Log výroby

Každá udalosť sa zapisuje **priebežne** do tabuľky `prodlog` a do denného súboru
**`logs/vyroba_RRRRMMDD.log`**, ktorý ostáva aj po novej simulácii a reštarte.

```
2026-11-14 12:44:03 | sim  0:47:15 | ALARM     | strazca    | LINKA STOJÍ: ...
reálny čas          | sim. čas     | úroveň    | zdroj      | správa
```

- **Úrovne:** INFO, VAROVANIE (porucha, nepodarok, chyba, nereaguje, spojenie), ALARM.
- **Zdroje:** stanice, `mes`, `riadenie`, `zakazka`, `potreba`, `uloha`, `obsluha`,
  `strazca`, `plan`, `katalog`.
- **Čo sa zapisuje:** štart MES a nová simulácia (počiatočný sklad), Štart/Stop, režim,
  stratégia, cieľ, zákazky, priority, rozhodnutia o potrebe, štart a koniec každej operácie
  (program, pozícia, položka), poruchy, nepodarky, nereaguje, opakované odoslanie, spojenie,
  zmeny dôvodu čakania, chyby, koniec úloh a zákaziek (s priebežným časom), zásahy obsluhy,
  plány optimalizátora, zmeny katalógu.
- **Prehliadač logu** na stránke MES: posledných 200 záznamov, filter (všetko / varovania /
  alarmy), stiahnutie súborov.

### Strážca „linka stojí“

Keď **výroba beží**, sú **otvorené úlohy**, **žiadna stanica nepracuje** a nič nie je na ceste
dlhšie ako `stall_alarm_s` (60 s simulovaných), MES vyhlási **ALARM** so zhrnutím príčin
a radou, napríklad:

> 11× chýba materiál (polotovar – doska) → naskladni polotovary

Alarm sa zapíše do logu raz. Keď sa linka pohne, zapíše sa, ako dlho stála.

### Report (`/report`, `report.sh` / `report.bat`)

Gantt staníc, vyťaženie, protokol zákaziek (priorita, priebežný čas, pôvod dielov: sklad /
výroba), čakanie podľa dôvodov, spotreba materiálu, sklad na konci, **log** (varovania a alarmy
+ celý log v rozbaľovacom zozname). Report sa dá vytvoriť aj vtedy, keď MES nebeží.

---

## 11. Katalóg a jeho editor

`katalog.yaml` je pôvodný, ručne písaný katalóg s komentármi. Editor **`/katalog`** umožňuje:

- **pridať variant** dosky alebo držiaka: ďalšie číslo a NC program (100 + v / 200 + v,
  najviac 99), názov, čas,
- **upraviť** názov a čas, **vyradiť z ponuky** a znova zapnúť (vyradený variant nové zákazky
  nepoužijú, sklad a otvorené zákazky áno),
- **zmazať** variant, ktorý sa v tejto simulácii nepoužíva (zákazky, sklad, úlohy); aspoň jeden
  variant musí ostať aktívny,
- **spoločné časy:** vyskladnenie, naskladnenie, kontrola, montáž (1 operácia), doprava,
- **Uložiť všetky zmeny** naraz (upravené riadky sú žlté, prehliadač upozorní pri odchode
  s neuloženými zmenami),
- **Obnoviť pôvodný katalóg** (súbor úprav sa odloží ako `.bak`), len ak pôvodný katalóg
  pokrýva všetky používané varianty.

Úpravy sa ukladajú atomicky do **`katalog_upravy.yaml`**. Jeho varianty a časy nahradia tie
z `katalog.yaml`. Zmena platí **hneď**: MES, optimalizátor a report si katalóg načítajú znova,
simulátor sleduje zmenu súboru (do 1 s). Rozbehnutá operácia dobehne v starom čase. Každá zmena
je v logu. Na reálnej linke musí nový NC program existovať na stroji – MES posiela len jeho
číslo.

---

## 12. Dáta a perzistencia

Databáza **SQLite** (`mes.sqlite`). Schéma sa pri štarte **automaticky migruje**: chýbajúce
stĺpce sa doplnia, staršie databázy sa dajú otvoriť.

| Tabuľka | Obsah |
|---|---|
| `meta` | seed, t0, time_scale, režim, stratégia, cieľ, Štart/Stop, spôsob naplnenia skladu |
| `orders` | zákazky: kód, množstvo, stav, priorita, `seq` (poradie z plánu), časy |
| `units` | kusy výrobkov: stav, pôvod dosky a držiaka (sklad / výroba) |
| `jobs` | úlohy: druh (part0 / part1 / assembly), variant, stav, krok, palety, `t_ready`, poznámka (dôvod), `for_order` |
| `ops` | operácie úloh: stanica, program, arg (položka), param, stav, časy |
| `stock` | 48 pozícií: položka, rezervácia (`unit_id`), zámok operácie (`job_id`), pôvod |
| `magazines` | zásobníky Thermo / Hydro / Pero: množstvo, kapacita |
| `events` | história zmien stavu úloh (pre report, Gantt, čakanie) |
| `prodlog` | log výroby |

**Stavy úlohy:** `waiting`, `transport`, `running`, `done`, `error` (čaká na reset obsluhy),
`scrapped`, `cancelled`.

**Obnova po reštarte MES:** zákazky, sklad aj nastavenia pokračujú. Operácie, ktoré boli
rozbehnuté, sa označia ako chybné a čakajú na **Reset** obsluhy, pretože MES nevie, či ich
stroj dokončil.

Súbory, ktoré vznikajú pri behu: `mes.sqlite`, `logs/`, `katalog_upravy.yaml`, `report.html`,
na Linuxe aj `run/`. ZIP balíky ich neobsahujú, takže rozbalenie novej verzie cez starú ich
zachová.

---

## 13. Konfigurácia

`config.yaml` je jediné miesto, ktoré popisuje fyzický svet:

| Sekcia / kľúč | Predvolené | Význam |
|---|---|---|
| `python.venv` | `~/venv` | Linux: spoločný venv pre všetky projekty; ak neexistuje, vytvorí sa |
| `mes.db_path` | `mes.sqlite` | databáza |
| `mes.katalog` | `katalog.yaml` | katalóg |
| `mes.seed` | 42 | seed pre prvý štart |
| `mes.mode` | auto | predvolený režim |
| `mes.strategy` | fifo | fifo / priority / opt |
| `mes.objective` | makespan | makespan / priority |
| `mes.opt_budget_s` | 1,5 | limit hľadania poradia (reálne s) |
| `mes.opt_refresh_s` | 600 | pravidelný prepočet plánu (sim. s, 0 = vypnuté) |
| `mes.poll_interval_s` | 0,03 | perióda cyklu MES |
| `mes.start_timeout_s` | 10 | čakanie na busy po štarte (reálne s) |
| `mes.step_lost_timeout_s` | 5 | idle počas práce → opakované odoslanie (reálne s) |
| `mes.log_dir` | `logs` | priečinok logu výroby |
| `mes.stall_alarm_s` | 60 | strážca „linka stojí“ (sim. s) |
| `sim.time_scale` | 20 | zrýchlenie (reálna linka: 1) |
| `web.host` / `web.port` | 127.0.0.1 / 8000 | MES; prístup z iných PC: `0.0.0.0` |
| `sim_gui.host` / `.port` | 127.0.0.1 / 8001 | GUI simulátora |
| `handshake` | DB 100, 12 B, offsety | layout handshake |
| `stations[]` | id, name, ip, port, rack, slot | stanice; simulátor porty 10201–10205, reálne S7-300 port 102, rack 0, slot 2 |

Zmena `config.yaml` sa prejaví po reštarte. Katalóg sa mení za behu cez editor.

---

## 14. Inštalácia a spúšťanie

### Windows

| Skript | Činnosť |
|---|---|
| `install.bat` | nájde Python 3.10+, vytvorí `.venv` v priečinku, nainštaluje balíky |
| `start.bat` | dve okná (simulátor, MES) + otvorí MES, simulátor a velín |
| `stop.bat` | zatvorí okná mini-MES |
| `report.bat` | `report.html` a jeho otvorenie |

Návod pre používateľa je v `NAVOD.md`.

### Linux

| Skript | Činnosť |
|---|---|
| `install.sh` | spoločný venv z `config.yaml`: ak neexistuje, vytvorí ho; nainštaluje/aktualizuje `requirements.txt` |
| `start.sh` | overí venv (ak treba, vytvorí ho), spustí simulátor + MES na pozadí, počká na MES, otvorí prehliadač; `--no-sim`, `--no-browser` |
| `stop.sh` | SIGTERM → po 5 s SIGKILL podľa `run/*.pid` |
| `report.sh` | `report.html` (otvorí ho, ak beží grafické prostredie) |
| `venv_lib.sh` | spoločné funkcie: cesta k venv, vytvorenie, kontrola balíkov |

- Cesta k venv: `~` = domov, relatívna cesta = od priečinka mini-MES. Cesta, ktorá existuje
  a nie je venv, sa odmietne.
- Python na vytvorenie venv: `python3` (min. 3.10), iný: `PYTHON=python3.12 ./install.sh`.
  Debian/Ubuntu: `sudo apt install python3-venv`.
- Výstup programov je v `logs/web.out` a `logs/sim_plc.out`.

### Závislosti

`python-snap7 >=3.5,<4` (čistý Python, bez natívnej knižnice), `fastapi`, `uvicorn`, `pyyaml`.
Internet treba len pri inštalácii.

### Adresy

| Stránka | URL |
|---|---|
| MES | http://127.0.0.1:8000/ |
| Velín | http://127.0.0.1:8000/linka |
| Report | http://127.0.0.1:8000/report |
| Predikcia plánu | http://127.0.0.1:8000/plan |
| Katalóg | http://127.0.0.1:8000/katalog |
| Simulátor | http://127.0.0.1:8001/ |

---

## 15. REST API

### MES (port 8000)

| Metóda a cesta | Telo / parametre | Účel |
|---|---|---|
| `GET /api/state` | – | stanice, zákazky, úlohy, sklad, zásobníky, potreba, riadenie, alarm |
| `POST /api/orders` | `{"code": "D2-H4-T-P", "qty": 3, "priority": 1}` | nová zákazka |
| `POST /api/orders/{id}/priority` | `{"priority": 1}` | zmena priority |
| `POST /api/control` | `{"mode", "running", "strategy", "objective"}` (každé voliteľné) | riadenie výroby |
| `POST /api/jobs/{id}/reset` | – | chybnú úlohu vráti do výroby |
| `POST /api/magazines/{part}/refill` | – | doplní zásobník |
| `POST /api/stock/blanks` | `{"part": "part0", "count": 5}` | polotovary |
| `POST /api/stock/{pos}` | `{"item": "part1:H3"}` / `{"item": null}` | inventúra pozície |
| `POST /api/reset` | `{"seed": 42}` alebo `{"seed": 42, "stock": {"blank0": 10, …}}` | nová simulácia (náhodný / ručný sklad) |
| `POST /api/ship` | `{"order_id": 3}` / `{"order_id": null}` | expedícia |
| `GET /api/plan[?bars=true]` / `POST /api/plan` | – | výsledok / prepočet optimalizátora |
| `GET /api/katalog` | – | varianty a časy |
| `POST /api/katalog/variant` | `{"part", "v": null\|n, "nazov", "cas", "aktivny"}` | nový / upravený variant |
| `DELETE /api/katalog/variant/{part}/{v}` | – | zmazanie nepoužitého variantu |
| `POST /api/katalog/times` | `{"montaz": "0:48", "doprava": "0:20", …}` | spoločné časy |
| `POST /api/katalog/reset` | – | pôvodný katalóg |
| `GET /api/log?limit=200&level=` | INFO / VAROVANIE / ALARM | log výroby |
| `GET /api/log/files`, `GET /log/{súbor}` | – | denné súbory logu |
| `GET /api/linka` | – | dáta velína |
| `GET /`, `/linka`, `/report`, `/plan`, `/katalog` | – | HTML stránky |

Chyby vstupu vracajú HTTP 400 s textom v `detail` (slovensky, zobrazuje sa v UI).

### Simulátor (port 8001)

`GET /api/sim` (stav), `POST /api/sim/estop` (núdzový stop, prepínač),
`POST /api/sim/{stanica}/{fault|jam|offline|reboot|scrap}`,
`POST /api/sim/{stanica}/fault_mode` (finish / restart / scrap),
`POST /api/sim/{stanica}/params` (násobok času, chybovosť).

---

## 16. Robustnosť a správanie pri chybách

| Situácia | Správanie |
|---|---|
| PLC nedostupné | stanica OFFLINE, MES skúša pripojenie znova; po obnove pokračuje |
| PLC nereaguje na štart | príznak *nereaguje*, MES čaká; ak PLC vynuluje príkaz, pošle ho znova |
| PLC stratí krok (reštart) | idle počas práce > 5 s → operácia sa pošle znova |
| porucha stroja | operácia stojí, po odstránení pokračuje podľa voľby Dokončiť / Znova / Nepodarok |
| chyba stanice (status 3) | úloha `error`, čaká na **Reset** obsluhy |
| nepodarok | automatická náhrada cez prepočet potreby |
| reštart MES | stav pokračuje z DB, rozbehnuté operácie → `error` (Reset) |
| chýba materiál / zásobník / paleta / miesto | úloha čaká s dôvodom, po doplnení sa sama rozbehne; dlhé státie → ALARM |
| chyba zápisu logu | výroba pokračuje (log je best-effort) |
| chyba optimalizátora | zapíše sa do logu, výroba pokračuje s posledným poradím |
| neplatný vstup (kód, čas, variant, počet) | odmietnutie s hláškou, nič sa nezmení |

---

## 17. Overené vlastnosti

- **Regresný test porúch** (Dokončiť, Znova, Nepodarok, zaseknutie, reštart PLC, nepodarok
  montáže): prechádza bez chýb.
- **Neskoré priradenie a priority:** zákazka s prioritou 1 skrátila priebežný čas z 1199 s na
  244 s, pretože dostala dosku zo skladu.
- **Riadenie:** Manuál bez Štartu nič nespustí; mäkký Stop nechá dobehnúť operácie; núdzový
  stop bez chybných úloh.
- **Výpadok materiálu:** Potreba dielov ukázala nedostatok pred štartom, strážca vyhlásil
  alarm, po naskladnení sa linka sama rozbehla a dokončila výrobu.
- **Optimalizátor:** predikcia ±0,5 % (kap. 7).
- **Editor katalógu:** nový variant D4 s časom 3:00 sa naozaj frézoval 3 minúty; zmena času
  držiaka a montáže sa prejavila v simulátore; vyradený variant MES nedovolí objednať.
- **Linux:** čistá inštalácia z balíka vytvorí venv na ceste z konfigurácie a spustí systém.
- **Kód:** jednotný kánon súborov (hlavička, sekcie, verzia, pätička), kontrola canon_check:
  20 súborov, 0 chýb.

---

## 18. Obmedzenia a známe body

- **Handshake je dočasný** – skutočné rozhranie PLC linky iCIM 3000 zatiaľ nie je známe.
- **Predikcia** je ideálny priebeh bez porúch a nepodarkov.
- **Optimalizuje sa poradie zákaziek**, nie poradie jednotlivých operácií mimo neho.
- **Zásobníky pri montáži:** dve montáže si môžu vyskladniť diely, aj keď zásobník stačí len na
  jednu. Druhá potom čaká a drží 2 palety, kým sa zásobník nedoplní.
- **Plný sklad a obsadené palety** môžu linku zablokovať. Strážca to ohlási, automatické
  riešenie zatiaľ nie je (odložené).
- **Spoločný venv (Linux)** zdieľa verzie balíkov s inými projektmi; pri konflikte treba pevné
  verzie.
- Windows používa vlastný `.venv` v priečinku; cestu z `config.yaml` nečíta.
- **Bez prihlasovania a používateľov.** MES je určený do uzavretej siete učebne.
- „Po doplnení materiálu treba stlačiť Štart“ – hlásené pri používaní, pri testoch sa
  nepotvrdilo. Vedené ako **vlastnosť**; ak sa objaví, diagnostika je z logu výroby.

---

## 19. Prechod na reálnu linku

Architektúra je na to pripravená: o PLC vie len `plc_adapter.py`, mení sa `config.yaml`
(IP, port 102, rack/slot, DB, offsety, `time_scale: 1`). Simulované a reálne stanice sa dajú
**kombinovať** (napríklad reálny sklad, ostatné simulované) a `start.sh --no-sim` spustí len MES.

**Dve cesty:**

- **A – emulovať rozhranie pôvodného CIROS:** PLC programy sa nemenia. Mapa rozhrania je
  v konfigurácii OPC servera a v zálohe PLC programov.
- **B – doplniť do PLC blok s handshake DB100:** preloží príkaz MES na existujúcu sekvenciu
  stanice. Vyžaduje úpravu PLC programov v TIA Portáli.

**Postup:**
1. Inventúra: typy PLC (pri S7-1200/1500 povoliť PUT/GET a DB bez optimalizovaného prístupu),
   IP adresy, **záloha PLC programov pred akoukoľvek zmenou**, konfigurácia OPC a CIROS zo
   starého PC, NC programy strojov a kto ich spúšťa.
2. Nový PC do siete linky (Windows 10/11 alebo Linux; na WinXP súčasný Python nepobeží).
3. Test **len na čítanie** (pripravený návrh skriptu `plc_probe.py`).
4. Jedna reálna stanica + ostatné simulované, stroj v ručnom režime, pri núdzovom stope.
5. Postupne celá linka s `time_scale: 1`.

MES nikdy neobchádza bezpečnostné funkcie: posiela len „vykonaj program X“ a číta stav.

---

## 20. História verzií

| Verzia | Obsah |
|---|---|
| 1.00–1.02 | kostra: jadro, adaptér S7, simulátor PLC, handshake, web MES |
| 1.03 | katalóg linky, náhodný sklad (seed), report a Gantt |
| 1.04–1.05 | GUI simulátora, velín, Windows balík a návod |
| 1.06 | poruchy ako prepínače s automatickým rozbehom, Dokončiť / Znova / Nepodarok, núdzový stop |
| 1.07 | neskoré priradenie dielov, čistá potreba, priorita, Auto/Manuál, Štart/Stop, FIFO/Priorita |
| 1.08 | log výroby, strážca „linka stojí“, polotovary v potrebe, sklad na velíne |
| 1.09 | sklad Auto/Manuál pri novej simulácii, inventúra |
| 1.10 | optimalizátor, predikcia, `/plan`, zrušenie dielov navyše |
| 1.10.01 | oprava výberu stratégie v UI |
| 1.11 | editor katalógu, expedícia, inventúra počas výroby |
| 1.11.01 | Uložiť všetky zmeny v katalógu, pravidelný prepočet plánu |
| 1.12 | inštalácia a spúšťanie na Linuxe so spoločným venv z konfigurácie |

<!--
==============================================================================
========================= END OF FILE ========================================
==============================================================================
-->
