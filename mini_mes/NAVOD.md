<!--
==============================================================================
FILENAME: NAVOD.md
VERSION: 1.07.00
AUTHOR: Claude (pre Petra)
DATE: 2026-11-14
LAST_MODIFIED: 2026-11-23
CHANGES: v1.07.00 - DOC: časť 9 – Linux (spoločný venv, install.sh, start.sh, stop.sh, report.sh)
CHANGES: v1.06.00 - DOC: katalóg (varianty a časy), expedícia, inventúra počas výroby
CHANGES: v1.05.00 - DOC: optimalizátor, panel Plán a predikcia, Gantt predikcie
CHANGES: v1.04.00 - DOC: nová simulácia so skladom Auto/Manuál, inventúra pozície klikom
CHANGES: v1.03.00 - DOC: log výroby, alarm "linka stojí", polotovary v potrebe dielov, sklad na velíne
CHANGES: v1.02.00 - DOC: riadenie výroby (Auto/Manuál, Štart/Stop, stratégia, priorita), potreba
CHANGES:           dielov, núdzový stop
CHANGES: v1.01.00 - DOC: poruchy ako prepínače, automatický rozbeh, nepodarok
CHANGES: v1.00.00 - DOC: návod na inštaláciu a použitie vo Windows
DESCRIPTION:
  Návod pre učiteľa: inštalácia na Windows, spustenie, priebeh hodiny,
  zásahy do simulácie, report, nastavenia a riešenie problémov.
USAGE:
  Čítať pred prvým spustením. Technické detaily sú v README.md.
==============================================================================
-->

# mini-MES – návod pre Windows

Mini-MES riadi výrobnú linku Festo iCIM 3000 cez Siemens S7. Kým nie je pripojená reálna
linka, beží so **simulátorom PLC**, takže výroba, sklad, poruchy aj report sa dajú
vyskúšať na ktoromkoľvek počítači.

## 1. Čo treba

- Windows 10 alebo 11
- **Python 3.11 alebo novší** (testované na 3.13)
- internet **len pri inštalácii**; potom funguje offline

## 2. Inštalácia (raz)

1. Stiahni Python z <https://www.python.org/downloads/> a nainštaluj ho.
   Na prvej obrazovke inštalátora **zaškrtni „Add python.exe to PATH“**.
2. Rozbaľ tento ZIP, napríklad do `C:\mini_mes`.
3. V priečinku `mini_mes` dvojklikni na **`install.bat`**.
   Vytvorí sa priečinok `.venv` a stiahnu sa balíky (asi 1–2 minúty).
   Na konci uvidíš „Kontrola balíčkov: OK“ a „Hotovo“.

## 3. Spustenie

Dvojklik na **`start.bat`**. Otvoria sa dve okná a tri karty v prehliadači:

| Okno / stránka | Na čo je |
|---|---|
| okno **mini-MES - simulator PLC** | simulované PLC piatich staníc – nechaj otvorené |
| okno **mini-MES - MES** | riadiaci systém – nechaj otvorené |
| <http://127.0.0.1:8000/> | **MES** – zákazky, úlohy, sklad, zásobníky |
| <http://127.0.0.1:8001/> | **simulátor** – tlačidlá porúch a nastavenie staníc |
| <http://127.0.0.1:8000/linka> | **velín** – na projektor (F11 = celá obrazovka) |

Pri prvom spustení sa môže objaviť okno **Windows Firewall** pre Python. Stačí
„Zrušiť“ – všetko beží len na tomto počítači. Ak sa má velín pozerať z iného PC,
povoľ prístup v súkromných sieťach (pozri časť 7).

**Ukončenie:** dvojklik na **`stop.bat`** (alebo zatvor obe okná). Zákazky a stav skladu
ostanú uložené v `mes.sqlite` a pri ďalšom štarte pokračujú.

## 4. Priebeh výroby

### Riadenie výroby (panel hore na stránke MES)

| Prvok | Význam |
|---|---|
| **Auto / Manuál** | Auto: výroba sa spustí sama po zadaní zákazky. Manuál: zákazky čakajú na Štart. |
| **ZASTAVENÁ – Štart / VÝROBA BEŽÍ – Stop** | Štart spustí výrobu. Stop je mäkký – rozbehnuté operácie dobehnú, nové sa nezačnú. |
| **Stratégia** | *Poradie zadania (FIFO)* – staršia zákazka má prednosť; *Priorita* – najprv priorita 1, potom 2 … 5; *Optimalizované (plán)* – poradie vypočíta optimalizátor. |
| **Cieľ plánu** | *najkratší celkový čas* alebo *priorita (vážený čas)* – čo má optimalizátor zlepšovať. |
| **Prepočítať plán** | nový výpočet poradia a predikcie (inak sa prepočíta sám pri každej zmene). |

**Plán a predikcia** (panel pod riadením): poradie zákaziek a predikovaný koniec každej
zákazky pri troch stratégiách vedľa seba – optimalizované, FIFO, priorita. Najlepšia
hodnota je zelená, aktívna stratégia má podfarbený stĺpec. Odkaz **Gantt predikcie**
ukáže, ako by vyzerala práca staníc pri každej stratégii. *„nedokončí“* = chýba materiál
(pozri Potrebu dielov).

Návrh hodiny: zadaj 4–5 zákaziek s rôznou prioritou, pozri predikciu troch stratégií,
nechaj študentov tipnúť, ktorá vyhrá, spusti ju a na konci porovnaj report so skutočnosťou.

Typická hodina: prepni na **Manuál**, zadaj niekoľko zákaziek s rôznou prioritou,
pozri si **Potrebu dielov**, potom **Štart**. Zopakuj s **Novou simuláciou** (rovnaký seed)
a druhou stratégiou a porovnaj reporty.

### Zadanie zákazky

V druhom paneli vyber **dosku** (variant 1–3), **držiak** (1–5), počet kusov
**Thermo / Hydro / Pero** (môžu sa opakovať), **počet výrobkov** a **prioritu**
(1 = najvyššia). Vpravo vidíš kód výrobku, napr. `D2-H4-T-P`. Klikni **Nová zákazka**.
Prioritu môžeš neskôr zmeniť v tabuľke zákaziek.

MES diely nepriraďuje vopred – sú spoločné podľa variantu. Tabuľka **Potreba dielov**
ukazuje pre každý variant: koľko *treba*, koľko je *na sklade*, koľko *vo výrobe* a čo
*chýba*. Chýbajúce diely sa začnú vyrábať hneď a medzitým sa montuje z toho, čo je na
sklade. Diel zo skladu dostane montáž, ktorá je podľa stratégie na rade.

- doska: sklad → frézovačka → kontrola → sklad
- držiak: sklad → sústruh → sklad
- montáž: sklad (doska) → sklad (držiak) → montáž → sklad (výrobok)

Pri čakajúcej úlohe MES ukáže dôvod
(*čaká na diely*, *chýba materiál*, *prázdny zásobník*, *čaká na paletu*, *v rade*).
V tabuľke úloh je pri výrobe dielu v stĺpci Kus „sklad“ a v stĺpci Zák. zákazka,
ktorej potrebu práve kryje.

### Sledovanie (velín)

Semafor pri stanici: 🔴 pracuje · 🟢 voľná · 🔴 **bliká** = porucha alebo stanica
nereaguje · ⚪ sivá = bez spojenia s PLC. Pri stanici vidíš, čo sa robí, *uplynulo / zostáva*,
prácu spolu, vyťaženie a počet paliet v rade. Dole sú stavové pruhy zákaziek a kusov,
hore celkový priebeh s odhadom konca.

V sklade má každá pozícia číslo, obsah (P-D / P-H polotovar, D2, H3, výrobok) a pri
rezervácii zákazku (Z3). **Ťukni na pozíciu** a pod skladom sa ukáže detail.

### Keď linka stojí

Ak výroba beží, ale minútu (sim.) sa nič nehýbe, na stránke MES aj na velíne sa objaví
červený pruh **LINKA STOJÍ** s príčinami a radou, napr.:

> 11× chýba materiál (polotovar – doska) → naskladni polotovary

Najčastejšie dôjdu **polotovary**. Dá sa to vidieť vopred: v tabuľke **Potreba dielov**
sú dole riadky *polotovar dosky / držiaka* – ak je v stĺpci *chýba* červené číslo, klikni
**naskladniť** a doplní sa presne chýbajúci počet.

### Log výroby

Všetko, čo sa vo výrobe deje, sa priebežne zapisuje do **`logs\vyroba_RRRRMMDD.log`**
v priečinku mini-MES (jeden súbor na deň, nezmaže sa ani novou simuláciou). Na konci
stránky MES je **Log výroby**: posledných 200 záznamov, filter *všetko / varovania a alarmy /
len alarmy* a odkaz na stiahnutie súboru. Keď sa niečo pokazí, pošli tento súbor –
dá sa z neho spätne zistiť, čo sa dialo a kedy.

Čas je **zrýchlený 20×** (1 s = 20 s výroby). Mení sa v `config.yaml` → `sim.time_scale`.

## 5. Zásahy počas výroby (stránka simulátora)

**NÚDZOVÝ STOP** (červené tlačidlo hore) zastaví naraz všetky stanice; druhým stlačením
sa uvoľní a stanice dokončia rozpracované operácie.

**Prepínače** majú dva stavy: vypnutý je sivý, **zapnutý je celý červený** s nápisom
ZAPNUTÁ / ZAPNUTÉ a karta stanice dostane červený alarmový pruh. Po vypnutí sa linka
**rozbehne sama** – v MES netreba nič robiť.

| Prepínač | Zapnutý | Po vypnutí |
|---|---|---|
| **Porucha** | stroj zastaví, rozpracovaná operácia sa pozastaví; na velíne bliká | podľa voľby *Po odstránení poruchy* |
| **Zaseknutie** | stanica ignoruje príkazy; po ~10 s ju MES a velín označia *nereaguje* | operácia sa hneď rozbehne |
| **Odpojenie** | PLC nekomunikuje, stanica je *offline* (sivá) | MES sa znovu pripojí |

**Po odstránení poruchy** (voľba pri každej stanici, platí pri vypnutí prepínača):

- **Dokončiť** – stroj dorobí zvyšok operácie,
- **Znova** – operácia beží celá odznova (diel je v poriadku, len sa prerába),
- **Nepodarok** – diel sa vyradí a MES sám naplánuje nový; pri montáži sa vyradí celý
  výrobok a vyrobia sa nové diely aj nová montáž (zo zásobníkov sa spotrebuje znova).
  Sklad túto voľbu nemá.

**Jednorazovo:**

| Tlačidlo | Čo sa stane |
|---|---|
| **Reštart PLC** | PLC stratí rozpracovanú operáciu; MES ju po ~5 s pošle znova od začiatku |
| **Nepodarok** (len kontrola) | bežiaca kontrola vyradí dosku (ak kontrola nebeží, platí pre ďalšiu); vyrobí sa nová |

**Posuvníky:** *Čas operácie* (25–300 % katalógu – pomalší stroj, presun úzkeho hrdla) a
*Pravdepodobnosť chyby* (náhodné chyby; na kontrole = nepodarok, inde chybná úloha →
v MES **Reset**).

Na stránke MES ešte: **Doplniť** zásobník pri montáži, **+5 polotovar** dosky/držiaka.

## 6. Report a nová simulácia

- **Report behu:** odkaz *Report behu* v MES alebo dvojklik na **`report.bat`**
  (uloží `report.html`, dá sa poslať a otvoriť offline). Obsahuje Ganttov diagram staníc,
  vyťaženie, dôvody čakania, protokol zákaziek a spotrebu materiálu.
- **Nová simulácia:** v MES klikni **Nová simulácia…** a vyber sklad:
  - **Auto** – sklad sa náhodne naplní podľa **seed**. Rovnaký seed = rovnaký počiatočný
    sklad, takže sa dajú porovnávať behy (napr. s poruchou a bez nej).
  - **Manuál** – zadaj počty: polotovar dosky / držiaka, dosky D1–D3, držiaky H1–H5 a výrobky
    (napr. `D2-H1:2, D3-H2-T:1`). Formulár sa predvyplní tým, čo je teraz na sklade.
  Potom **Spustiť od nuly** – zmažú sa zákazky a história.
- **Inventúra (úprava skladu):** klikni na pozíciu v mriežke skladu, pod mriežkou vyber nový
  obsah a **Uložiť** – ide to aj počas výroby. Rezervovanú pozíciu a pozíciu, s ktorou práve
  pracuje sklad, zmeniť nejde. Zmena sa zapíše do logu.
- **Expedícia:** tlačidlo **Expedovať hotové výrobky** pod skladom odoberie zo skladu všetky
  hotové výrobky; tlačidlo **Expedovať** pri hotovej zákazke len jej výrobky.

## 7. Nastavenia

- `config.yaml` – zrýchlenie (`sim.time_scale`), seed, časové limity, porty,
  adresy staníc. Po zmene reštartuj (`stop.bat`, `start.bat`).
- **Katalóg** (odkaz na stránke MES): pridanie a úprava variantov dosky a držiaka (názov,
  čas, v ponuke áno/nie), zmazanie nepoužitého variantu a spoločné časy (sklad, kontrola,
  montáž, doprava). Platí hneď, bez reštartu; uloží sa do `katalog_upravy.yaml`.
  Nový variant = nový NC program (doska 100 + číslo, držiak 200 + číslo) – na reálnej
  linke ho treba mať na stroji.
- `katalog.yaml` – pôvodný katalóg: dielce, varianty, časy operácií, NC programy, kapacity.
- Velín z iného PC v sieti: v `config.yaml` nastav `web.host: 0.0.0.0`, povoľ Python
  vo firewalle a otvor `http://<IP tohto PC>:8000/linka`.

## 8. Keď niečo nejde

| Problém | Riešenie |
|---|---|
| install.bat: „Python nie je nainštalovaný“ | nainštaluj Python so zaškrtnutým *Add python.exe to PATH*, potom znova install.bat |
| install.bat: otvorí sa Microsoft Store | to je len odkaz Windows – nainštaluj Python z python.org |
| stránka sa nenačíta | pozri okno *mini-MES - MES*, či v ňom nie je chyba; počkaj pár sekúnd a obnov (F5) |
| v okne chyba „address already in use“ / „10048“ | predchádzajúci beh ešte beží – spusti `stop.bat` a potom `start.bat` |
| stanice v MES sú OFFLINE | beží okno *mini-MES - simulator PLC*? |
| chcem úplne čistý stav | `stop.bat`, zmaž `mes.sqlite`, `start.bat` |
| výroba beží, ale nič nepracuje | pozri červený pruh **LINKA STOJÍ** a *Potrebu dielov*; podrobnosti v *Logu výroby* |
| inštalácia sa pokazila | zmaž priečinok `.venv` a spusti `install.bat` znova |

Technický popis (handshake s PLC, API, prechod na reálnu linku) je v `README.md`.

## 9. Linux

1. V `config.yaml` nastav cestu k spoločnému venv (jeden pre všetky projekty):
   `python:` → `venv: ~/venv`. Ak tam venv ešte nie je, vytvorí sa sám.
2. V priečinku `mini_mes`: **`./install.sh`** (vytvorí venv a nainštaluje balíky).
   Na Debian/Ubuntu treba raz `sudo apt install python3-venv`.
3. **`./start.sh`** spustí simulátor aj MES na pozadí a otvorí prehliadač
   (`--no-browser` na serveri bez grafiky, `--no-sim` len MES).
   **`./stop.sh`** ukončí, **`./report.sh`** vytvorí report.
4. Keď niečo nejde: `logs/web.out` a `logs/sim_plc.out` (výstup programov),
   `logs/vyroba_*.log` (log výroby).

<!--
==============================================================================
========================= END OF FILE ========================================
==============================================================================
-->
