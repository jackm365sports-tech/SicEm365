"""One-time: rows for the Head to Head tab (players + coaches) from CollegeFootballData. Writes library/rows.json."""
import json, os, re, sys, time, unicodedata, urllib.request, urllib.parse
from collections import defaultdict
KEY = os.environ['CFBD_API_KEY']; YEAR = 2026
def cfbd(path, **p):
    url = 'https://api.collegefootballdata.com' + path + '?' + urllib.parse.urlencode(p)
    for a in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'Authorization': 'Bearer ' + KEY, 'Accept': 'application/json'}), timeout=120) as r:
                return json.loads(r.read())
        except Exception as e:
            if a == 3: print('FAIL', path, p, e); return []
            time.sleep(4 * (a + 1))
def slug(n):
    n = unicodedata.normalize('NFD', str(n or '').lower().strip()); n = ''.join(c for c in n if unicodedata.category(c) != 'Mn')
    n = n.replace('&', ' and '); n = re.sub(r"['’.]", '', n); return re.sub(r'[^a-z0-9]+', '-', n).strip('-')

# ---------------- players ----------------
stats = cfbd('/stats/player/season', year=YEAR, seasonType='both')
P = defaultdict(lambda: defaultdict(float)); info = {}
for r in stats:
    try: v = float(r['stat'])
    except (TypeError, ValueError): continue
    k = (r['category'], r['statType']); pid = str(r['playerId'])
    P[pid][k] = max(P[pid][k], v) if k[1] == 'LONG' else P[pid][k] + v
    info[pid] = (r['player'], r['team'], r.get('conference'))
fbs = {t['school'] for t in cfbd('/teams/fbs', year=YEAR)}
def top(cat, st, n, filt=lambda pid: True, minimum=None):
    c = [pid for pid in P if (cat, st) in P[pid] and info[pid][1] in fbs and filt(pid) and (not minimum or minimum(pid))]
    return sorted(c, key=lambda pid: -P[pid][(cat, st)])[:n]
picked = {}   # pid -> reason
def add(pids, why):
    for pid in pids: picked.setdefault(pid, why)
bay = lambda pid: info[pid][1] == 'Baylor'
add([pid for pid in P if bay(pid) and any(k[0] in ('passing', 'rushing', 'receiving', 'defensive', 'interceptions', 'kicking', 'punting') for k in P[pid])], 'Baylor 2026')
b12 = lambda pid: info[pid][2] == 'Big 12'
for (cat, st, n, mn) in [('passing', 'YDS', 5, None), ('rushing', 'YDS', 5, None), ('receiving', 'YDS', 5, None), ('defensive', 'TOT', 5, None),
                         ('defensive', 'SACKS', 5, None), ('interceptions', 'INT', 3, None), ('kicking', 'FGM', 3, None),
                         ('punting', 'YPP', 3, lambda pid: P[pid][('punting', 'NO')] >= 25)]:
    add(top(cat, st, n, b12, mn), f'Big 12 leader ({cat} {st})')
for (cat, st, n) in [('passing', 'YDS', 10), ('rushing', 'YDS', 10), ('receiving', 'YDS', 10), ('defensive', 'TOT', 5), ('defensive', 'SACKS', 5)]:
    add(top(cat, st, n), f'FBS leader ({cat} {st})')
# positions from rosters
pos = {}
for team in sorted({info[pid][1] for pid in picked}):
    for a in cfbd('/roster', team=team, year=YEAR):
        pos[str(a.get('id'))] = a.get('position') or ''
players = []
for pid, why in picked.items():
    name, team, conf = info[pid]
    players.append({'name': name, 'team': team, 'pos': pos.get(pid, ''), 'espn': pid, 'why': why})
print(len(players), 'players')

# ---------------- coaches ----------------
SEMIS = {2014: 'rose|sugar', 2015: 'orange|cotton', 2016: 'peach|fiesta', 2017: 'rose|sugar', 2018: 'orange|cotton', 2019: 'peach|fiesta',
         2020: 'rose|sugar', 2021: 'orange|cotton', 2022: 'peach|fiesta', 2023: 'rose|sugar'}
PO = {2015: [{'Clemson', 'Oklahoma'}, {'Alabama', 'Michigan State'}], 2016: [{'Alabama', 'Washington'}, {'Clemson', 'Ohio State'}]}
def playoff(g, y):
    n = g.get('notes') or ''
    return bool(re.search(r'playoff|\bcfp\b', n, re.I)) or bool(SEMIS.get(y) and re.search(SEMIS[y], n, re.I)) or {g['homeTeam'], g['awayTeam']} in PO.get(y, [])
# Current jobs (CollegeFootballData's coach list stops at 2025, so these are set by hand; checked Dec. 2026).
CURRENT_JOBS = [('Brent Brennan', 'Arizona', 2024, ''), ('Kenny Dillingham', 'Arizona State', 2023, ''), ('Kalani Sitake', 'BYU', 2016, ''),
    ('Scott Satterfield', 'Cincinnati', 2023, ''), ('Deion Sanders', 'Colorado', 2023, ''), ('Willie Fritz', 'Houston', 2024, ''),
    ('Jimmy Rogers', 'Iowa State', 2026, ''), ('Lance Leipold', 'Kansas', 2021, ''), ('Collin Klein', 'Kansas State', 2026, ''),
    ('Eric Morris', 'Oklahoma State', 2026, ''), ('Sonny Dykes', 'TCU', 2022, ''), ('Joey McGuire', 'Texas Tech', 2022, ''),
    ('Scott Frost', 'UCF', 2025, ''), ('Morgan Scalley', 'Utah', 2025, '2025-12-31'), ('Rich Rodriguez', 'West Virginia', 2025, '')]
OPP_JOBS = [('Alex Golesh', 'Auburn', 2026, ''), ('Tremaine Jackson', 'Prairie View A&M', 2025, ''), ('Sonny Cumbie', 'Louisiana Tech', 2022, '')]
jobs = []   # (first, last, school, why, start, first_game)
for name, school, start, fg in CURRENT_JOBS: jobs.append((*name.split(' ', 1), school, 'Big 12 head coach', start, fg))
for name, school, start, fg in OPP_JOBS: jobs.append((*name.split(' ', 1), school, "Baylor 2026 opponent's coach", start, fg))
seen = set()
for c in cfbd('/coaches', team='Baylor', minYear=1972):
    if c['lastName'] in ('Aranda',): continue
    key = (c['firstName'], c['lastName'])
    if key not in seen: seen.add(key); jobs.append((c['firstName'], c['lastName'], 'Baylor', 'Former Baylor coach', None, ''))
coaches = []
for first, last, school, why, start, first_game in jobs:
    if start:   # current job: every season from start through YEAR, whole seasons (first_game trims the first)
        seasons = [(y, 99, '') for y in range(start, YEAR + 1)]
    else:
        rows = cfbd('/coaches', firstName=first, lastName=last)
        seasons = sorted({(int(s['year']), s.get('games') or 0, (c.get('hireDate') or '')[:10]) for c in rows for s in c.get('seasons', []) if s.get('school') == school})
        seasons = [s for s in seasons if s[1] > 0]
    if not seasons: continue
    W = L = T = CW = CL = BW = CFP = TEN = 0
    for y, n, hire in seasons:
        games = sorted((g for g in cfbd('/games', year=y, team=school, seasonType='both') if g.get('homePoints') is not None and g.get('awayPoints') is not None),
                       key=lambda g: g.get('startDate') or '')
        if n < len(games): games = games[-n:] if hire and hire > f'{y}-08-01' else games[:n]
        if first_game and y == seasons[0][0]: games = [g for g in games if (g.get('startDate') or '')[:10] >= first_game]
        w = 0; po = False
        for g in games:
            home = g['homeTeam'] == school
            us, them = (g['homePoints'], g['awayPoints']) if home else (g['awayPoints'], g['homePoints'])
            res = 1 if us > them else -1 if us < them else 0
            W += res > 0; L += res < 0; T += res == 0; w += res > 0
            if g.get('conferenceGame'): CW += res > 0; CL += res < 0
            if g.get('seasonType') == 'postseason':
                if res > 0: BW += 1
                if playoff(g, y): po = True
        CFP += po; TEN += w >= 10
    y0, y1 = seasons[0][0], seasons[-1][0]
    ongoing = bool(start)
    tenure = f"{school}, {y0}–" if ongoing else (f"{school}, {y0}" if y0 == y1 else f"{school}, {y0}–{str(y1)[-2:] if str(y0)[:2] == str(y1)[:2] else y1}")
    coaches.append({'name': f'{first} {last}', 'school': school, 'tenure': tenure, 'why': why, 'first_game': first_game, 'W': W, 'L': L, 'T': T, 'CW': CW, 'CL': CL,
                    'BW': BW, 'CFP': CFP, 'TEN': TEN, 'S': len(seasons)})
    print(first, last, school, tenure, f'{W}-{L}', f'conf {CW}-{CL}', 'bowl W', BW, 'CFP', CFP, '10-win', TEN)
json.dump({'players': players, 'coaches': coaches}, open('library/rows.json', 'w'), indent=1)
