"""Each coach on the "Head to Head" tab: record vs. every conference over the seasons the row covers.

Tenure "UTSA, 2020–26" -> UTSA, 2020 through 2026 ("2027–" runs to the current season).
Tenure "Career" -> every head-coaching season CollegeFootballData lists for that coach.
First Game / Last Game (optional dates) trim the first / last season of a stint to the coach's own games
(fired or hired mid-season).
Also: each pair of coaches' record against each other (games where both coached), in "h2h".
Team schedules are cached in conferences/team-games.json (past seasons never change).
Writes conferences/coaches-football.json.
"""
import csv, io, json, os, re, sys, time, urllib.request, urllib.error, urllib.parse
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
CT = ZoneInfo('America/Chicago')
def local_day(ts):
    """Game date in Central time (a night kickoff is the next day in UTC)."""
    try: return datetime.fromisoformat(str(ts).replace('Z', '+00:00')).astimezone(CT).strftime('%Y-%m-%d')
    except Exception: return str(ts or '')[:10]

SHEET_CSV = ('https://docs.google.com/spreadsheets/d/e/2PACX-1vSLYutPLmXzuAGDxJrLFkQARiYvIVZgVShebS7htpENK4XRKxPNQ0cXOwM5nWqIYhcwBRCTsBiyHeOl'
             '/pub?single=true&output=csv&gid=3')
KEY = os.environ.get('CFBD_API_KEY') or sys.exit('CFBD_API_KEY is not set')
NOW = datetime.now(timezone.utc)
CURRENT = NOW.year if NOW.month >= 8 else NOW.year - 1
fb = json.load(open('conferences/football.json'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('CFBD_API_KEY', KEY)
import importlib.util
_spec = importlib.util.spec_from_file_location('fbkeys', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'conf_keys.py'))
_m = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_m); key = _m.key

def get(url, headers=None):
    req = urllib.request.Request(url, headers={'User-Agent': 'SicEm365', **(headers or {})})
    with urllib.request.urlopen(req, timeout=60) as r: return r.read().decode('utf-8')

def cfbd(path, **params):
    url = 'https://api.collegefootballdata.com' + path + '?' + urllib.parse.urlencode(params)
    for attempt in range(8):
        try:
            time.sleep(0.4)   # stay under the per-minute limit
            return json.loads(get(url, {'Authorization': 'Bearer ' + KEY, 'Accept': 'application/json'}))
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 7: raise
            time.sleep(20 * (attempt + 1))

_coach = {}
def coach_rows(name):
    if name not in _coach:
        first, _, last = name.strip().partition(' ')
        _coach[name] = cfbd('/coaches', firstName=first, lastName=last)
    return _coach[name]

def career(name):
    return [(s['school'], int(s['year'])) for c in coach_rows(name) for s in c.get('seasons', []) if (s.get('games') or 0) > 0]

def iso(d):
    d = (d or '').strip()
    m = re.match(r'^(\d{1,2})/(\d{1,2})/(\d{4})$', d)
    return f'{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}' if m else d[:10]

def record(games, school):
    vs = {}
    for g in games:
        home = g['homeTeam'] == school
        opp = key(g['awayConference'] if home else g['homeConference'])
        us, them = (g['homePoints'], g['awayPoints']) if home else (g['awayPoints'], g['homePoints'])
        v = vs.setdefault(opp, [0, 0, 0]); v[0 if us > them else 1 if us < them else 2] += 1
    return vs

GAMES_FILE = 'conferences/team-games.json'
GAMES = json.load(open(GAMES_FILE)) if os.path.exists(GAMES_FILE) else {}
KEEP = ('startDate', 'homeTeam', 'awayTeam', 'homePoints', 'awayPoints', 'homeConference', 'awayConference')
def season_games(school, year):
    k = f'{school}|{year}'
    if k not in GAMES or year >= CURRENT:
        GAMES[k] = sorted(({f: g.get(f) for f in KEEP} for g in cfbd('/games', year=year, team=school, seasonType='both')
                           if g.get('homePoints') is not None and g.get('awayPoints') is not None), key=lambda g: g.get('startDate') or '')
        json.dump(GAMES, open(GAMES_FILE, 'w'), separators=(',', ':'))
    return GAMES[k]

def coach_games(name, school, year, cut):
    """The games this coach coached in one season: trimmed by the sheet's First/Last Game dates, or by
    CollegeFootballData's games-coached count (first n, or last n if hired mid-season); otherwise all."""
    games = season_games(school, year)
    if cut:
        first, last = cut
        return [g for g in games if (not first or local_day(g['startDate']) >= first) and (not last or local_day(g['startDate']) <= last)]
    for c in coach_rows(name):
        for s in c.get('seasons', []):
            if s.get('school') != school or int(s.get('year', 0)) != year: continue
            n = s.get('games') or 0
            if n and n < len(games):
                hire = (c.get('hireDate') or '')[:10]
                return games[-n:] if hire and hire > f'{year}-08-01' else games[:n]
    return games

def tenure_seasons(tenure):
    m = re.match(r'^(.*?),\s*(\d{4})\s*[–-]\s*(\d{2,4})?\s*$', tenure)
    if not m: return None
    start = int(m.group(2)); end = m.group(3)
    end = CURRENT if not end else int(end) if len(end) == 4 else int(str(start)[:2] + end)
    return [(m.group(1).strip(), y) for y in range(start, end + 1)]

rows = [{k.strip(): (v or '').strip() for k, v in r.items() if k} for r in csv.DictReader(io.StringIO(get(SHEET_CSV)))]
out = {}; coached = {}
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
    # First Game / Last Game on this row (or on the same coach's per-job rows, for a Career row).
    cuts = {}
    for r in [row] + [o for o in rows if o is not row and o.get('Name') == row['Name'] and tenure.lower() == 'career']:
        ss = tenure_seasons(r.get('Tenure', '')) or (seasons if r is row else [])
        if ss and (r.get('First Game') or r.get('Last Game')):
            if r.get('First Game'): cuts.setdefault(ss[0], [None, None])[0] = iso(r['First Game'])
            if r.get('Last Game'): cuts.setdefault(ss[-1], [None, None])[1] = iso(r['Last Game'])
    vs = {}; mine = {}
    for school, y in seasons:
        games = coach_games(row['Name'], school, y, cuts.get((school, y)))
        for conf, (w, l, t) in record(games, school).items():
            v = vs.setdefault(conf, [0, 0, 0]); v[0] += w; v[1] += l; v[2] += t
        for g in games:
            home = g['homeTeam'] == school
            us, them = (g['homePoints'], g['awayPoints']) if home else (g['awayPoints'], g['homePoints'])
            mine[(local_day(g['startDate']), g['homeTeam'], g['awayTeam'])] = (school, 1 if us > them else -1 if us < them else 0)
    coached[row['ID']] = mine
    out[row['ID']] = {'name': row['Name'], 'seasons': [[s, y] for s, y in seasons],
                      'vs': dict(sorted(vs.items(), key=lambda kv: -(kv[1][0] + kv[1][1] + kv[1][2])))}
    tot = [sum(v[i] for v in vs.values()) for i in range(3)]
    trim = ', '.join(f'{s} {y}: {a or "start"} to {b or "end"}' for (s, y), (a, b) in cuts.items())
    print(row['ID'], f'{len(seasons)} seasons', 'total %d-%d-%d' % tuple(tot), f'(trimmed {trim})' if trim else '')
# Head-to-head: games both coaches coached, on opposite sidelines.
h2h = {}
for a, ga in coached.items():
    for b, gb in coached.items():
        if a == b or out[a]['name'] == out[b]['name']: continue   # same coach (Career row vs. job row)
        rec = [0, 0, 0]
        for k, (school, r) in ga.items():
            if k in gb and gb[k][0] != school: rec[0 if r > 0 else 1 if r < 0 else 2] += 1
        if sum(rec): h2h.setdefault(a, {})[b] = rec
for a in h2h:
    for b, r in h2h[a].items(): print('   h2h', a, 'vs', b, '%d-%d-%d' % tuple(r))
json.dump({'updated': NOW.strftime('%Y-%m-%dT%H:%MZ'), 'names': fb['names'], 'coaches': out, 'h2h': h2h},
          open('conferences/coaches-football.json', 'w'), indent=1)
json.dump(dict(sorted(GAMES.items())), open(GAMES_FILE, 'w'), separators=(',', ':'))
