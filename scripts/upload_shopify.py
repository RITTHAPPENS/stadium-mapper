#!/usr/bin/env python3
"""Lädt Spielfeld-Dateien in die Shopify-Dateien (CDN) hoch.

Neue Dateien werden mit fileCreate angelegt, vorhandene mit fileUpdate ersetzt
(gleicher Dateiname, gleiche URL). Braucht SHOPIFY_SHOP (z. B. create-your-map-de.myshopify.com)
sowie SHOPIFY_CLIENT_ID und SHOPIFY_CLIENT_SECRET einer Dev-Dashboard-App mit read_files/write_files,
die im Shop installiert ist. Der Zugriffstoken (24 h gültig) wird per Client-Credentials-Grant geholt.

Aufruf: upload_shopify.py <datei> [<datei> ...]
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

SHOP = os.environ['SHOPIFY_SHOP']
API = 'https://%s/admin/api/2025-10/graphql.json' % SHOP


def get_token():
    body = urllib.parse.urlencode({'grant_type': 'client_credentials',
                                   'client_id': os.environ['SHOPIFY_CLIENT_ID'],
                                   'client_secret': os.environ['SHOPIFY_CLIENT_SECRET']}).encode()
    req = urllib.request.Request('https://%s/admin/oauth/access_token' % SHOP, data=body,
                                 headers={'Content-Type': 'application/x-www-form-urlencoded'})
    with urllib.request.urlopen(req, timeout=60) as r:
        res = json.load(r)
    print('Token erhalten, Rechte: %s' % res.get('scope'))
    return res['access_token']


TOKEN = get_token()
BATCH = 25


def gql(query, variables=None, tries=5):
    body = json.dumps({'query': query, 'variables': variables or {}}).encode()
    for i in range(tries):
        req = urllib.request.Request(API, data=body, headers={'Content-Type': 'application/json', 'X-Shopify-Access-Token': TOKEN})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                res = json.load(r)
        except Exception as e:
            if i == tries - 1:
                raise
            time.sleep(3 * (i + 1))
            continue
        if res.get('errors'):
            if any('THROTTLED' in json.dumps(e) for e in res['errors']) and i < tries - 1:
                time.sleep(5 * (i + 1))
                continue
            raise RuntimeError(json.dumps(res['errors']))
        return res['data']


def existing_files():
    found, after = {}, None
    while True:
        d = gql('''query($after: String) { files(first: 250, after: $after, query: "filename:smkp_*") {
                     nodes { id ... on GenericFile { url } } pageInfo { hasNextPage endCursor } } }''', {'after': after})
        for n in d['files']['nodes']:
            url = n.get('url') or ''
            name = url.split('/files/')[-1].split('?')[0]
            if name.startswith('smkp_'):
                found[name] = n['id']
        if not d['files']['pageInfo']['hasNextPage']:
            return found
        after = d['files']['pageInfo']['endCursor']


def put(url, data):
    req = urllib.request.Request(url, data=data, method='PUT', headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=120) as r:
        if r.status >= 300:
            raise RuntimeError('Upload %s: HTTP %s' % (url.split('?')[0], r.status))


def main(paths):
    have = existing_files()
    print('Vorhandene Dateien im Shop: %d' % len(have))
    created = updated = 0
    for i in range(0, len(paths), BATCH):
        chunk = paths[i:i + BATCH]
        names = [os.path.basename(p) for p in chunk]
        d = gql('''mutation($input: [StagedUploadInput!]!) { stagedUploadsCreate(input: $input) {
                     stagedTargets { url resourceUrl } userErrors { field message } } }''',
                {'input': [{'resource': 'FILE', 'filename': n, 'mimeType': 'application/json', 'httpMethod': 'PUT'} for n in names]})
        r = d['stagedUploadsCreate']
        if r['userErrors']:
            raise RuntimeError(json.dumps(r['userErrors']))
        new, upd = [], []
        for p, n, t in zip(chunk, names, r['stagedTargets']):
            with open(p, 'rb') as fh:
                put(t['url'], fh.read())
            if n in have:
                upd.append({'id': have[n], 'originalSource': t['resourceUrl']})
            else:
                new.append({'originalSource': t['resourceUrl'], 'contentType': 'FILE', 'filename': n})
        if new:
            d = gql('mutation($f: [FileCreateInput!]!) { fileCreate(files: $f) { files { id } userErrors { field message } } }', {'f': new})
            if d['fileCreate']['userErrors']:
                raise RuntimeError(json.dumps(d['fileCreate']['userErrors']))
            created += len(new)
        if upd:
            d = gql('mutation($f: [FileUpdateInput!]!) { fileUpdate(files: $f) { files { id } userErrors { field message } } }', {'f': upd})
            if d['fileUpdate']['userErrors']:
                raise RuntimeError(json.dumps(d['fileUpdate']['userErrors']))
            updated += len(upd)
        print('… %d/%d' % (min(i + BATCH, len(paths)), len(paths)))
    print('Neu angelegt: %d, ersetzt: %d' % (created, updated))


if __name__ == '__main__':
    main(sys.argv[1:])
