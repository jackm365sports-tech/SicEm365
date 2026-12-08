"""Each coach on the "Head to Head" tab: record vs. every conference over the seasons the row covers.

Tenure "UTSA, 2020–26" -> UTSA, 2020 through 2026 ("2027–" runs to the current season).
Tenure "Career" -> every head-coaching season CollegeFootballData lists for that coach.
Uses conferences/football.json (team records by season). Writes conferences/coaches-football.json.
"""
import csv, io, json, os, re, sys, urllib.request, urllib.parse
from datetime import datetime, timezone

SHEET_CSV = ('https://docs.google.com/spreadsheets/d/e/2PACX-1vSLYutPLmXzuAGDxJrLFkQARiYvIVZgVShebS7htpENK4XRKxPNQ0cXOwM5nWqIYhcwBRCTsBiyHeOl'
             '/pub?single=true&output=csv&gid=3')
KEY = os.environ.get('CFBD_API_KEY') or sys.exit('CFBD_API_KEY is not set')
NOW = datetime.now(timezone.utc)
CURRENT = NOW.year if NOW.month >= 8 else NOW.year - 1
fb = json.load(open('conferences/football.json'))

def get(url, headers=None):
    req = urllib.request.Request(url, headers={'User-Agent': 'SicEm365', **(headers or {})})
    with urllib.request.urlopen(req, timeout=60) as r: return r.read().decode('utf-8')

def career(name):
    first, _, last = name.strip().partition(' ')
    rows = json.loads(get('https://api.collegefootballdata.com/coaches?' + urllib.parse.urlencode({'firstName': first, 'lastName': last}),
                          {'Authorization': 'Bearer ' + KEY, 'Accept': 'application/json'}))
    return [(s['school'], int(s['year'])) for c in rows for s in c.get('seasons', []) if (s.get('games') or 0) > 0]

def tenure_seasons(tenure):
    m = re.match(r'^(.*?),\s*(\d{4})\s*[–-]\s*(\d{2,4})?\s*$', tenure)
    if not m: return None
    start = int(m.group(2)); end = m.group(3)
    end = CURRENT if not end else int(end) if len(end) == 4 else int(str(start)[:2] + end)
    return [(m.group(1).strip(), y) for y in range(start, end + 1)]

rows = [{k.strip(): (v or '').strip() for k, v in r.items() if k} for r in csv.DictReader(io.StringIO(get(SHEET_CSV)))]
out = {}
for row in rows:
    if not row.get('Type', '').lower().startswith('coach'): continue
    tenure = row.get('Tenure', '')
    if tenure.lower() == 'career':
        # CollegeFootballData's list, plus any seasons from this coach's per-job rows (it can lag a season behind).
        seasons = set(career(row['Name']))
        for other in rows:
            if other is not row and other.get('Name') == row['Name'] and other.get('Type', '').lower().startswith('coach'):
                seasons |= set(tenure_seasons(other.get('Tenure', '')) or [])
        seasons = sorted(seasons, key=lambda s: (s[1], s[0]))
    elif tenure_seasons(tenure) is not None:
        seasons = tenure_seasons(tenure)
    else:
        print('skip (tenure not understood):', row.get('ID'), tenure); continue
    vs = {}
    for school, y in seasons:
        rec = fb['seasons'].get(str(y), {}).get('teams', {}).get(school, {})
        for conf, (w, l, t) in rec.items():
            v = vs.setdefault(conf, [0, 0, 0]); v[0] += w; v[1] += l; v[2] += t
    out[row['ID']] = {'name': row['Name'], 'seasons': [[s, y] for s, y in seasons],
                      'vs': dict(sorted(vs.items(), key=lambda kv: -(kv[1][0] + kv[1][1] + kv[1][2])))}
    tot = [sum(v[i] for v in vs.values()) for i in range(3)]
    print(row['ID'], f'{len(seasons)} seasons', 'total %d-%d-%d' % tuple(tot))
json.dump({'updated': NOW.strftime('%Y-%m-%dT%H:%MZ'), 'names': fb['names'], 'coaches': out},
          open('conferences/coaches-football.json', 'w'), indent=1)
