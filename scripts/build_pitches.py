#!/usr/bin/env python3
"""Baut aus einem osmium-GeoJSON-Seq-Export (leisure=pitch) die Spielfeld-Kacheln
für den Stadium-Mapper-Konfigurator.

Aufruf: build_pitches.py <pitches.geojsonseq> <ausgabeordner> <version> [corrections.json]

Ausgabe:
  <out>/cells/smkp_<LAT>_<LON>.json   eine Datei pro 0,25°-Feld (LAT/LON = Untergrenze / 0,25,
                                      negative Werte mit "m"), Inhalt:
                                      {"v": version, "p": [[osm_id, sport, [lat, lon, lat, lon, ...]], ...]}
  <out>/smkp_index.json                  {"v": version, "cell": 0.25, "cells": ["202_48", ...], "count": n}
"""
import collections
import json
import math
import os
import sys

CELL = 0.25         # Kantenlänge eines Feldes in Grad (ca. 28 × 18 km)
MAX_POINTS = 32     # Spielfelder sind fast immer Rechtecke; sehr feine Umrisse werden ausgedünnt


def key_part(v):
    n = int(math.floor(v / CELL))
    return ('m%d' % -n) if n < 0 else str(n)


def norm_id(oid):
    """osmium exportiert geschlossene Wege doppelt: als Fläche (a<2*id>) und als Linie (w<id>).
    Flächen-IDs auf die OSM-ID zurückführen, damit beim Bauen nur eine Fassung übrig bleibt."""
    if oid.startswith('a') and oid[1:].isdigit():
        n = int(oid[1:])
        return ('w%d' % (n // 2)) if n % 2 == 0 else ('r%d' % (n // 2))
    return oid


def outer_ring(geom):
    t, c = geom.get('type'), geom.get('coordinates')
    if t == 'Polygon':
        return c[0]
    if t == 'MultiPolygon':
        return max((p[0] for p in c), key=lambda r: abs(ring_area(r)))
    if t == 'LineString' and len(c) >= 4 and c[0] == c[-1]:
        return c
    return None


def ring_area(r):
    return sum(r[i][0] * r[i + 1][1] - r[i + 1][0] * r[i][1] for i in range(len(r) - 1)) / 2


def main():
    src, out, version = sys.argv[1], sys.argv[2], sys.argv[3]
    corr = {'remove': [], 'sport': {}}
    if len(sys.argv) > 4 and os.path.exists(sys.argv[4]):
        with open(sys.argv[4], encoding='utf-8') as fh:
            corr.update(json.load(fh))
    remove = set(corr.get('remove', []))
    sport_fix = corr.get('sport', {})

    cells = collections.defaultdict(list)
    seen = skipped = 0
    done = set()
    with open(src, encoding='utf-8') as fh:
        for line in fh:
            line = line.strip().lstrip('\x1e')
            if not line:
                continue
            f = json.loads(line)
            seen += 1
            oid = norm_id(str(f.get('id', '')))
            if oid in done:
                continue
            done.add(oid)
            if oid in remove:
                skipped += 1
                continue
            ring = outer_ring(f.get('geometry') or {})
            if not ring or len(ring) < 4:
                skipped += 1
                continue
            if ring[0] == ring[-1]:
                ring = ring[:-1]
            if len(ring) > MAX_POINTS:
                step = len(ring) / MAX_POINTS
                ring = [ring[int(i * step)] for i in range(MAX_POINTS)]
            props = f.get('properties') or {}
            if props.get('leisure') != 'pitch':
                skipped += 1
                continue
            sport = sport_fix.get(oid, props.get('sport') or '')[:60]
            lat = sum(p[1] for p in ring) / len(ring)
            lon = sum(p[0] for p in ring) / len(ring)
            flat = []
            for x, y in ring:
                flat += [round(y, 5), round(x, 5)]
            cells[(key_part(lat), key_part(lon))].append([oid, sport, flat])

    os.makedirs(os.path.join(out, 'cells'), exist_ok=True)
    for old in os.listdir(os.path.join(out, 'cells')):
        os.remove(os.path.join(out, 'cells', old))
    names = []
    total = 0
    for (a, b), items in sorted(cells.items()):
        items.sort(key=lambda it: it[0])
        name = '%s_%s' % (a, b)
        names.append(name)
        total += len(items)
        with open(os.path.join(out, 'cells', 'smkp_%s.json' % name), 'w', encoding='utf-8') as fh:
            json.dump({'v': version, 'p': items}, fh, ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(out, 'smkp_index.json'), 'w', encoding='utf-8') as fh:
        json.dump({'v': version, 'cell': CELL, 'count': total, 'cells': names}, fh, separators=(',', ':'))
    print('Objekte gelesen: %d, übersprungen: %d, Plätze: %d, Felder: %d' % (seen, skipped, total, len(names)))


if __name__ == '__main__':
    main()
