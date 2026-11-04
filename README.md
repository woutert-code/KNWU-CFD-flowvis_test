# KNWU-CFD-flowvis

Script dat OpenFOAM-RANS-oplossingen van de luchtstroming rond een wielrenner
inleest en per simulatie standaardoutput genereert. Fase 1: één case inlezen,
frontaal oppervlak en CdA berekenen (tabel) en één slice-afbeelding van de
stroming rond de renner maken. Zie `plan-van-aanpak.md` voor de volledige
opdracht en `AGENTS.md` voor de werkafspraken.

## Gebruik

```bash
python src/main.py
```

Het script vraagt dan om het pad naar de OpenFOAM-case. Wil je dat rechtstreeks
opgeven: `python src/main.py --case "<pad naar OpenFOAM-case>"`.

De resultaten (tabel en afbeeldingen) komen standaard in de map `output-custom`
binnen de case; met `--output` kun je een andere map opgeven.

Vereist Python 3 met `numpy` en `matplotlib`. De case zelf staat buiten Git;
voer het script uit met het pad naar de invoercase.

## Indeling

- `src/` — broncode (OpenFOAM-lezer, berekeningen, visualisatie, logging)
- `tests/` — unittests, met een test op de leesblokkade voor verboden paden
- `docs/handoffs/` — geschoonde ontwikkelverslagen
- `data/example/` — kleine fictieve voorbeelden
- `logs/` — afspraken en uitvoerlogs (`logs/README.md`)

Buiten Git: `.env`, `data/private/`, `logs/runtime/`, `logs/test/`.

## Git-werkwijze voor beginners

```bash
git clone https://github.com/woutert-code/KNWU-CFD-flowvis.git
git add plan-van-aanpak.md
git commit -m "Korte beschrijving van de wijziging"
git push
```

Gebruik fictieve data in tests en voorbeelden; echte simulatiebestanden
blijven buiten Git.
