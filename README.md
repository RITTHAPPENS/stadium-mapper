# Stadium Mapper – Spielfeld-Daten

Monatlich aus OpenStreetMap (© OpenStreetMap-Mitwirkende, ODbL) erzeugte Sportplatz-Daten für den
Poster-Konfigurator auf stadium-mapper.de. Abgedeckt sind Deutschland, Österreich und die Schweiz
samt Umland (Rechteck 45–56° N, 5–18° O); außerhalb fragt der Konfigurator weiter live Overpass ab.

- `scripts/fetch_overpass.py` holt alle `leisure=pitch` in 1°-Kacheln von Overpass (mit Wiederholungen und
  Ausweich-Servern, da Overpass oft überlastet ist). Schlägt eine Kachel endgültig fehl, bricht der Lauf ab
  und die bisherigen Daten im Shop bleiben bestehen.

- `scripts/build_pitches.py` baut aus allen `leisure=pitch` je 0,25°-Feld eine JSON-Datei (`data/cells/`)
  und den Index `data/smkp_index.json`.
- `scripts/corrections.json`: eigene Korrekturen (Plätze entfernen, Sportart überschreiben).
- `scripts/upload_shopify.py` lädt geänderte Dateien in die Shopify-Dateien (CDN) hoch.
- `.github/workflows/spielfelder.yml` läuft am 2. jedes Monats, von Hand („Run workflow“) und bei Änderungen an den Skripten.

Für den Upload braucht das Repo die Secrets `SHOPIFY_CLIENT_ID` und `SHOPIFY_CLIENT_SECRET` einer Dev-Dashboard-App
(Bereiche `read_files,write_files`, im Shop installiert). Der Token wird bei jedem Lauf per Client-Credentials-Grant geholt.
