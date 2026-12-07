"""Counts pass targets for the receivers, tight ends and running backs on the
"Head to Head" tab, from CollegeFootballData play-by-play, and saves them to
targets/players.json for the head-to-head embed (ESPN's college targets are always 0).

Past seasons are counted once and kept; each player's latest season is recounted every run.
Each season counts regular season + bowls/playoffs, the same games as ESPN's season rows.
"""
import csv, io, json, os, re, sys, time, urllib.request, urllib.parse
from datetime import datetime, timezone

SHEET_CSV = ('https://docs.google.com/spreadsheets/d/e/2PACX-1vSLYutPLmXzuAGDxJrLFkQARiYvIVZgVShebS7htpENK4XRKxPNQ0cXOwM5nWqIYhcwBRCTsBiyHeOl'
             '/pub?single=true&output=csv&gid=3')
ESPN_STATS = 'https://site.web.api.espn.com/apis/common/v3/sports/football/college-football/athletes/{}/stats'
CFBD = 'https://api.collegefootballdata.com'
POSITIONS = {'WR', 'TE', 'RB', 'FB'}
OUT = 'targets/players.json'
KEY = os.environ.get('CFBD_API_KEY')
if not KEY:
    sys.exit('CFBD_API_KEY is not set')
EXTRA_IDS = [x for x in re.split(r'[\s,]+', os.environ.get('EXTRA_IDS', '')) if x.isdigit()]

def get(url, headers=None):
    req = urllib.request.Request(url, headers={'User-Agent': 'SicEm365-targets', 'Accept': 'application/json', **(headers or {})})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode('utf-8')
        except Exception as e:
            if attempt == 2: raise
            time.sleep(3)

def cfbd(path, **params):
    return json.loads(get(CFBD + path + '?' + urllib.parse.urlencode(params), {'Authorization': 'Bearer ' + KEY}))

def players_from_sheet():
    out = {}
    for row in csv.DictReader(io.StringIO(get(SHEET_CSV))):
        row = {k.strip(): (v or '').strip() for k, v in row.items() if k}
        pos = row.get('Title / Position', '').upper()
        m = re.search(r'/id/(\d+)', row.get('ESPN Link', '')) or re.fullmatch(r'(\d+)', row.get('ESPN Link', ''))
        if row.get('Type', '').lower().startswith('player') and pos in POSITIONS and m:
            out[m.group(1)] = row.get('Name', '')
    for i in EXTRA_IDS:
        out.setdefault(i, '')
    return out

def espn_seasons(pid):
    """Seasons ESPN lists for the player, from its stats table."""
    d = json.loads(get(ESPN_STATS.format(pid)))
    years = set()
    for c in d.get('categories') or []:
        for s in c.get('statistics') or []:
            y = str((s.get('season') or {}).get('displayName', ''))[:4]
            if y.isdigit(): years.add(y)
    rec = next((c for c in d.get('categories') or [] if c.get('name') == 'receiving'), None)
    espn_rec = {}
    if rec and 'REC' in rec.get('labels', []):
        i = rec['labels'].index('REC')
        for s in rec.get('statistics') or []:
            y = str((s.get('season') or {}).get('displayName', ''))[:4]
            espn_rec[y] = espn_rec.get(y, 0) + int(str(s['stats'][i]).replace(',', '') or 0)
    return sorted(years), espn_rec

def count_season(pid, year):
    t = r = 0
    for st in ('regular', 'postseason'):
        rows = cfbd('/plays/stats', year=year, athleteId=pid, seasonType=st)
        t += sum(1 for x in rows if x.get('statType') == 'Target')
        r += sum(1 for x in rows if x.get('statType') == 'Reception')
    return t, r

store = {}
if os.path.exists(OUT):
    store = json.load(open(OUT)).get('players', {})

calls = 0
for pid, name in players_from_sheet().items():
    years, espn_rec = espn_seasons(pid)
    p = store.setdefault(pid, {'name': name, 'seasons': {}})
    p['name'] = name or p.get('name', '')
    for y in years:
        if y in p['seasons'] and y != years[-1]:
            continue
        t, r = count_season(pid, y)
        calls += 2
        p['seasons'][y] = {'targets': t, 'receptions': r}
        check = '' if espn_rec.get(y) in (None, r) else f'  (ESPN has {espn_rec[y]} catches)'
        print(f'{p["name"] or pid} {y}: {t} targets, {r} catches{check}')

os.makedirs('targets', exist_ok=True)
new = {'players': dict(sorted(store.items()))}
old = json.load(open(OUT)) if os.path.exists(OUT) else {}
if {k: v for k, v in old.items() if k != 'updated'} != new:
    new['updated'] = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
    json.dump(new, open(OUT, 'w'), indent=1)
    print('Saved', OUT)
print(f'{calls} CollegeFootballData calls')
