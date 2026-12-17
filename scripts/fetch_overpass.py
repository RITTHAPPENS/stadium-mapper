#!/usr/bin/env python3
"""Holt alle leisure=pitch-Flächen für ein Gebiet in 1°-Kacheln von Overpass und schreibt sie
als GeoJSON-Seq (wie osmium export), damit build_pitches.py sie verarbeiten kann.

Aufruf: fetch_overpass.py <ausgabe.geojsonseq> [S W N E]   (Standard: 45 5 56 18 = D/A/CH samt Umland)

Overpass ist zeitweise überlastet: jede Kachel wird mehrfach und auf mehreren Servern versucht.
Bricht eine Kachel endgültig ab, endet das Skript mit Fehler, damit keine lückenhaften Daten hochgeladen werden.
"""
import json
import sys
import time
import urllib.parse
import urllib.request

SERVERS = ['https://overpass-api.de/api/interpreter',
           'https://overpass.private.coffee/api/interpreter',
           'https://overpass.kumi.systems/api/interpreter']
UA = 'stadium-mapper-pitches/1.0 (https://www.stadium-mapper.de)'


def query(s, w, n, e):
    q = '[out:json][timeout:240][bbox:%s,%s,%s,%s];way[leisure=pitch];out tags geom;' % (s, w, n, e)
    body = urllib.parse.urlencode({'data': q}).encode()
    last = None
    for attempt in range(12):
        url = SERVERS[attempt % len(SERVERS)]
        try:
            req = urllib.request.Request(url, data=body, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=300) as r:
                txt = r.read().decode('utf-8')
            if not txt.startswith('{'):
                raise RuntimeError('keine JSON-Antwort')
            j = json.loads(txt)
            if 'remark' in j and 'runtime error' in j.get('remark', ''):
                raise RuntimeError(j['remark'][:120])
            return j.get('elements', [])
        except Exception as ex:
            last = ex
            time.sleep(min(120, 10 * (attempt + 1)))
    raise RuntimeError('Kachel %s,%s,%s,%s fehlgeschlagen: %s' % (s, w, n, e, last))


def main():
    out = sys.argv[1]
    s0, w0, n0, e0 = [int(x) for x in sys.argv[2:6]] if len(sys.argv) >= 6 else (45, 5, 56, 18)
    seen = set()
    count = 0
    t0 = time.time()
    tiles = [(a, b) for a in range(s0, n0) for b in range(w0, e0)]
    with open(out, 'w', encoding='utf-8') as fh:
        for i, (a, b) in enumerate(tiles):
            els = query(a, b, a + 1, b + 1)
            for e in els:
                if e.get('type') != 'way' or not e.get('geometry'):
                    continue
                oid = 'w%d' % e['id']
                if oid in seen:
                    continue
                seen.add(oid)
                coords = [[p['lon'], p['lat']] for p in e['geometry'] if p]
                closed = len(coords) >= 4 and coords[0] == coords[-1]
                geom = {'type': 'Polygon', 'coordinates': [coords]} if closed else {'type': 'LineString', 'coordinates': coords}
                fh.write('\x1e' + json.dumps({'type': 'Feature', 'id': oid, 'properties': e.get('tags', {}), 'geometry': geom}, separators=(',', ':')) + '\n')
                count += 1
            print('[%d/%d] %d,%d: %d Plätze (gesamt %d, %ds)' % (i + 1, len(tiles), a, b, len(els), count, time.time() - t0), flush=True)
            time.sleep(2)
    print('Fertig: %d Plätze' % count)


if __name__ == '__main__':
    main()
