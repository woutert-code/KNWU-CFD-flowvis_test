# Afspraken voor logs

- Ruwe logs per run: `logs/runtime/`; logs van tests: `logs/test/`. Beide
  blijven buiten Git (staan in `.gitignore`).
- Elke logregel bevat een tijdstempel, component en status.
- Fouten bij het inlezen van een oplossing worden gelogd inclusief de tijd
  tussen start van het inlezen en het optreden van de fout, zodat
  inzichtelijk blijft hoe lang het inlezen duurde.
- Geen secrets, persoonsgegevens of volledige bronbestanden in logs, ook
  niet in foutmeldingen.
- Geschoonde, beknopte ontwikkelverslagen staan in `docs/handoffs/`.
