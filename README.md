# Stadium Mapper – Spielfeld-Daten

Monatlich aus OpenStreetMap (© OpenStreetMap-Mitwirkende, ODbL) erzeugte Sportplatz-Daten für den
Poster-Konfigurator auf stadium-mapper.de. Abgedeckt sind Deutschland, Österreich und die Schweiz
(Geofabrik-Extrakt „dach“); außerhalb fragt der Konfigurator weiter Overpass ab.

- `scripts/build_pitches.py` baut aus allen `leisure=pitch` je 0,25°-Feld eine JSON-Datei (`data/cells/`)
  und den Index `data/smkp_index.json`.
- `scripts/corrections.json`: eigene Korrekturen (Plätze entfernen, Sportart überschreiben).
- `scripts/upload_shopify.py` lädt geänderte Dateien in die Shopify-Dateien (CDN) hoch.
- `.github/workflows/spielfelder.yml` läuft am 2. jedes Monats, von Hand („Run workflow“) und bei Änderungen an den Skripten.

Für den Upload braucht das Repo das Secret `SHOPIFY_TOKEN` (Admin-API-Token mit `read_files`, `write_files`).
