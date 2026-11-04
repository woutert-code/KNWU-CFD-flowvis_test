LEESMIJ / GEBRUIKERSHANDLEIDING VOOR KNWU-CFD-flowvis
=====================================================

Wat doet dit script?
--------------------
Het script leest de oplossing van een OpenFOAM-CFD-simulatie in (bijvoorbeeld
de luchtstroming rond een wielrenner) en genereert automatisch standaard
output, zonder dat je ParaView nodig hebt:

- een tabel met de belangrijkste getallen: frontaal oppervlak, luchtweerstand
  (druk- en viskeuze bijdrage apart), CdA en Cd;
- een afbeelding (slice) van de snelheid |U| rond de geometrie in het
  middenvlak van de case.

Wat heb je nodig?
-----------------
- Python 3 met de pakketten numpy en matplotlib.
- Een OpenFOAM-case op schijf: een map met daarin constant/polyMesh, system/
  en minimaal een tijdmap met de oplossingsvelden (bijvoorbeeld 1600/).
- Werkt op Windows en macOS/Linux; er is geen OpenFOAM-installatie nodig,
  alleen de case-bestanden.

De case op een USB-drive
------------------------
De gebruiker ontvangt een USB-drive waar de CFD-case op staat. Kopieer de
volledige map van de case vóór de analyse van de USB-drive naar de computer,
bijvoorbeeld naar C:\Users\jouwnaam\Projects\. Rechtstreeks vanaf de
USB-drive lezen kan, maar is veel langzamer; bovendien kan de drive tijdens
de analyse niet losgekoppeld worden. Analyseer daarna de gekopieerde map op
de computer, niet de map op de drive zelf.

Hoe start je een analyse van een nieuwe case?
---------------------------------------------
1. Open een terminal en ga naar de map van dit project:
   cd C:\Users\wouterterra\CodeLibrary\KNWU-CFD-flowvis

2. Start het script:
   python src/main.py

3. Het script vraagt dan om het pad naar de case. Typ of plak het pad naar
   de map van de OpenFOAM-case, bijvoorbeeld:
   C:\Users\naam\Projects\MijnSimulatie\Run_Tandem_031
   Spaties in het pad zijn geen probleem; aanhalingstekens eromheen mogen.
   Is het pad ongeldig, dan vraagt het script het opnieuw.

   Je kunt het pad ook meteen meegeven en de vraag overslaan:
   python src/main.py --case "C:\pad\naar\jouw\case"

4. Het script leest de mesh en de velden in, berekent de getallen en maakt
   de afbeeldingen. Je ziet onderweg welke stappen worden uitgevoerd.

Handige opties (alle optioneel)
-------------------------------
--patches naam1,naam2   De patches van de geometrie. Standaard: pilot,stoker.
                        Heten de patches in jouw case anders, geef ze dan mee.
                        Met een verkeerde naam stopt het script en toont het
                        de beschikbare patchnamen.
--uinf 16.0             De aanloopsnelheid [m/s]. Standaard leest het script
                        u_inlet uit system/Variables; ontbreekt die, gebruik
                        dan deze optie.
--slice-axis y          De as loodrecht op het slice-vlak: x, y of z
                        (standaard y).
--slice-pos 0.0         De positie van het slice-vlak langs die as
                        (standaard 0.0).
--slice-tol 0.01        De halve dikte van het slice-vlak [m] (standaard 0.01).
--rho 1.225             De luchtdichtheid [kg/m3] (standaard 1.225).
--output C:\pad\naar\   Een andere uitvoermap opgeven (standaard staat hier-
                        onder beschreven).
--area-res 0.002        De rasterresolutie voor het frontaal oppervlak [m]
                        (standaard 0.002).

Alle opties bekijk je ook met:
python src/main.py --help

Waar komt de output te staan?
-----------------------------
Alle output komt standaard in de map output-custom BINNEN de case zelf:

   <jouw case-map>\output-custom\

Daarin vind je:
- results.csv           de tabel met de getallen (per uitgevoerde case wordt
                        er een regel toegevoegd);
- <casenaam>_slice_y0.png   de slice-afbeelding van de snelheid rond de
                        geometrie.

Daarnaast schrijft het script een logbestand met tijdstempels naar
logs\runtime\ binnen dit project (niet binnen de case). Daarin staat per
stap hoe lang het inlezen duurde; als het inlezen faalt, staat er ook hoe
lang het duurde tot de fout optrad.

Hoe lang duurt het?
-------------------
Reken op ongeveer 15 tot 30 seconden voor een case met een meshgrootte als
de voorbeeldcase (ongeveer 8 miljoen cellen, 1,5 GB aan data). De duur schaalt
grofweg mee met de grootte van de mesh: een kleinere case gaat sneller, een
veel grotere case duurt langer. Let op: staat de case in OneDrive en zijn de
bestanden nog niet lokaal beschikbaar (cloud-only), dan komt daar eerst de
downloadtijd bij. Het geheugengebruik loopt op tot zo'n 1,5 tot 2 GB.

Wat kun je controleren als de getallen anders zijn dan verwacht?
---------------------------------------------------------------
- Kloppen de patchnamen van de geometrie? (Zie --patches hierboven.)
- Klopt de aanloopsnelheid? Vergelijk met de instelling van de simulatie.
- De berekende waarden zijn gebaseerd op de velden in de laatste tijdmap van
  de case; wil je een ander tijdstip, verwijder dan de nieuwere tijdmap of
  gebruik een kopie van de case.

Vragen of iets werkt niet?
--------------------------
Kijk eerst in het logbestand in logs\runtime\; daar staat bij welke stap het
misging en na hoeveel tijd. Het volledige projectplan staat in
plan-van-aanpak.md; de technische werkafspraken staan in AGENTS.md.
