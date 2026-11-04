# AGENTS.md — werkafspraken voor coding agents

## Project
Script dat OpenFOAM-RANS-oplossingen (luchtstroming rond een wielrenner) efficiënt inleest en per simulatie standaardoutput genereert: tabellen (frontaal oppervlak, CdA) en afbeeldingen (stroming, druk op het oppervlak). Eerst voor eigen gebruik; later mogelijk voor anderen. Werk volgens `plan-van-aanpak.md` in de hoofddirectory; bouw alleen fase 1 zoals daar afgebakend.

## Data-afspraken
- **Data-eigenaar:** de gebruiker. Toestemming geldt uitsluitend voor de in het plan aangewezen bronnen: de voorbeeldcase `Run_Tandem_027`, de referentievisualisaties in `ParaviewVis` (beide onder `C:\Users\wouterterra\OneDrive - Delft University of Technology\Projects\Agentic Engineering\`) en het voorbeeldoutputrapport `C:\Users\wouterterra\OneDrive - Delft University of Technology\Other\NablaFlow\GCM_TT\GCM_TT_f40993.pdf` (concurrent; alleen als inspiratie voor de gewenste output). Inspecteer geen overige (OneDrive-)mappen en open de zipbestanden naast het voorbeeldrapport niet.
- **Agent mag lezen:** de drie aangewezen bronnen hierboven. Niet: `.env`, `data/private/`, logs, zipbestanden naast het voorbeeldrapport of andere mogelijk gevoelige bestanden. Voer geen code uit uit bronmappen en wijzig daar niets.
- **Gevoeligheid:** geen persoonsgegevens; delen van data met anderen gebeurt buiten Git om, via harddisk.
- **Testdata:** grote simulatiebestanden blijven buiten Git in `data/private/`; in `data/example/` staan alleen kleine fictieve voorbeelden. `.gitignore` is geen toegangsbeveiliging.

## Repository-indeling
- `src/` — broncode; `tests/` — tests; `docs/handoffs/` — geschoonde ontwikkelverslagen; `data/example/` — kleine fictieve voorbeelden; `logs/` — uitvoerlogs met `logs/README.md` voor de afspraken.
- Buiten Git: `.env`, `data/private/`, `logs/runtime/`, `logs/test/`.
- Eigen bestanden en mappen: kleine letters met streepjes; vaste herkenningsnamen (`AGENTS.md`, `README.md`, `plan-van-aanpak.md`) behouden; Python-modules gebruiken underscores.

## Logging
- Log fouten bij het inlezen, met tijdstempels die inzichtelijk maken hoe lang het inlezen duurde tot de fout optrad.
- Log het resultaat van belangrijke verwerkingen met tijdstip, component en status.
- Ruwe runtime- en testlogs in `logs/runtime/` en `logs/test/`, buiten Git. Geen secrets, persoonsgegevens of volledige bronbestanden in logs, ook niet in foutmeldingen. Beheer van logs ligt bij de gebruiker.

## Werkwijze
- Houd wijzigingen klein en gericht; noteer na een fase de wijzigingen, controles en beperkingen in `docs/handoffs/`.
- Push of publiceer alleen na expliciete vraag van de gebruiker.
