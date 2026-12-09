"""Counts pass targets for the receivers, tight ends and running backs on the
"Head to Head" tab, from CollegeFootballData play-by-play, and saves them to
targets/players.json for the head-to-head embed (ESPN's college targets are always 0).

Past seasons are counted once and kept; each player's latest season is recounted every run.
Each season counts regular season + bowls/playoffs, the same games as ESPN's season rows.

How targets are found: CollegeFootballData marks an incomplete pass thrown to a player as "Target"
and a catch as "Reception", so targets = incompletions aimed at him + his catches (ESPN's catch
count when it is higher). Older games were not charted with "Target" at all, so a game only
counts as charted when at least half of its incompletions have a target; a season gets a
target number only if every game he caught or was thrown to in was charted ("charted": false
otherwise, and the embed shows N/A). Interceptions are not counted as targets (no data).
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
    for attempt in range(8):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode('utf-8')
        except urllib.error.HTTPError as e:
            # 429 = too many calls this minute: wait longer each time and try again
            if attempt == 7 or (e.code != 429 and attempt >= 2): raise
            time.sleep(20 * (attempt + 1) if e.code == 429 else 3)
        except Exception:
            if attempt >= 2: raise
            time.sleep(3)

def cfbd(path, **params):
    time.sleep(0.5)   # stay under CollegeFootballData's per-minute limit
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

def game_charted(gid):
    if gid not in games:
        rows = cfbd('/plays/stats', gameId=gid)
        inc = sum(1 for x in rows if x.get('statType') == 'Incompletion')
        tgt = sum(1 for x in rows if x.get('statType') == 'Target')
        games[gid] = {'incompletions': inc, 'targets': tgt}
    g = games[gid]
    return g['incompletions'] == 0 or g['targets'] >= g['incompletions'] / 2

def count_season(pid, year):
    t = r = 0
    played = set()
    for st in ('regular', 'postseason'):
        rows = cfbd('/plays/stats', year=year, athleteId=pid, seasonType=st)
        for x in rows:
            if x.get('statType') in ('Target', 'Reception'):
                played.add(str(x.get('gameId')))
        t += sum(1 for x in rows if x.get('statType') == 'Target')
        r += sum(1 for x in rows if x.get('statType') == 'Reception')
    charted = all(game_charted(g) for g in sorted(played))
    return t, r, charted

store, games = {}, {}
if os.path.exists(OUT):
    saved = json.load(open(OUT))
    store, games = saved.get('players', {}), saved.get('games', {})

calls = 0
for pid, name in players_from_sheet().items():
    years, espn_rec = espn_seasons(pid)
    p = store.setdefault(pid, {'name': name, 'seasons': {}})
    p['name'] = name or p.get('name', '')
    for y in years:
        if y in p['seasons'] and y != years[-1]:
            continue
        # Current season: recount only when ESPN shows new catches (saves the monthly call allowance).
        if y in p['seasons'] and p['seasons'][y].get('catches') == espn_rec.get(y, 0) and not os.environ.get('RECOUNT'):
            continue
        n = len(games)
        incomplete, r, charted = count_season(pid, y)
        calls += 2 + len(games) - n
        catches = max(r, espn_rec.get(y, 0))
        p['seasons'][y] = {'targets': incomplete + catches if charted else None, 'catches': catches, 'charted': charted}
        print(f'{p["name"] or pid} {y}: ' + (f'{incomplete + catches} targets, {catches} catches' if charted else f'not charted ({catches} catches)'))

os.makedirs('targets', exist_ok=True)
new = {'players': dict(sorted(store.items())), 'games': dict(sorted(games.items()))}
old = json.load(open(OUT)) if os.path.exists(OUT) else {}
if {k: v for k, v in old.items() if k != 'updated'} != new:
    new['updated'] = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
    json.dump(new, open(OUT, 'w'), indent=1)
    print('Saved', OUT)
print(f'{calls} CollegeFootballData calls')
