import json, os, urllib.request
k = os.environ.get('CFBD_API_KEY', '')
out = []
for path in ['/info', '/teams/fbs?year=2026']:
    req = urllib.request.Request('https://api.collegefootballdata.com' + path, headers={'Authorization': 'Bearer ' + k, 'Accept': 'application/json'})
    try:
        r = urllib.request.urlopen(req, timeout=60)
        h = {x: r.headers.get(x) for x in r.headers.keys() if 'limit' in x.lower() or 'remaining' in x.lower()}
        body = r.read()[:300].decode('utf-8', 'replace')
        out.append(f'{path}: {r.status} {h} {body if path == "/info" else ""}')
    except urllib.error.HTTPError as e:
        out.append(f'{path}: HTTP {e.code} {dict(e.headers)} {e.read()[:300]!r}')
open('probe/out.txt', 'w').write('\n'.join(out))
