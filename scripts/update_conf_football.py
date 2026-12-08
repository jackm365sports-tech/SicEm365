"""Football conference-vs-conference records, postseason/playoff records and appearances,
and each team's record vs. every conference, by season, from CollegeFootballData.

Writes conferences/football.json. Past seasons are fetched once; the current season is
refetched every run. Division I only (FBS + FCS). Conference = the one each team was in that season.
"""
import json, os, re, sys, time, urllib.request, urllib.parse
from datetime import datetime, timezone

KEY = os.environ.get('CFBD_API_KEY') or sys.exit('CFBD_API_KEY is not set')
OUT = 'conferences/football.json'
FIRST = int(os.environ.get('FIRST_SEASON', '1996'))   # the Big 12's first season
NOW = datetime.now(timezone.utc)
CURRENT = NOW.year if NOW.month >= 8 else NOW.year - 1
MAX_NEW = int(os.environ.get('MAX_NEW_SEASONS', '200'))
D1 = {'fbs', 'fcs'}
# Names that should match the logo files in logos/ (anything else is slugged as-is).
KEYS = {'american athletic': 'american', 'american': 'american', 'mid-american': 'mac', 'conference usa': 'conference-usa',
        'fbs independents': 'fbs-independents', 'fcs independents': 'fcs-independents', 'pac-12': 'pac-12', 'pac-10': 'pac-10',
        'big ten': 'big-ten', 'big 12': 'big-12', 'sec': 'sec', 'acc': 'acc', 'sun belt': 'sun-belt', 'mountain west': 'mountain-west',
        'big sky': 'big-sky', 'missouri valley': 'missouri-valley', 'southern': 'socon', 'southland': 'southland', 'swac': 'swac',
        'meac': 'meac', 'ohio valley': 'ovc', 'northeast': 'nec', 'big south': 'big-south', 'ivy': 'ivy-league', 'patriot': 'patriot-league',
        'pioneer': 'pioneer', 'caa': 'caa', 'colonial': 'caa', 'united athletic': 'uac', 'wac': 'wac', 'western athletic': 'wac',
        'big south-ovc': 'big-south-ovc', 'big east': 'big-east', 'atlantic 10': 'atlantic-10', 'maac': 'maac'}

# 4-team CFP era (2014-2023): the two semifinal bowls each season (their notes don't always say "Playoff").
SEMIS = {2014: 'rose|sugar', 2015: 'orange|cotton', 2016: 'peach|fiesta', 2017: 'rose|sugar', 2018: 'orange|cotton',
         2019: 'peach|fiesta', 2020: 'rose|sugar', 2021: 'orange|cotton', 2022: 'peach|fiesta', 2023: 'rose|sugar'}
# Semifinals whose notes are blank in the data.
PLAYOFF_GAMES = {2015: [{'Clemson', 'Oklahoma'}, {'Alabama', 'Michigan State'}],
                 2016: [{'Alabama', 'Washington'}, {'Clemson', 'Ohio State'}]}
if os.environ.get('REDO_SEASONS'):     # e.g. "2014-2023" to recount seasons already stored
    lo, _, hi = os.environ['REDO_SEASONS'].partition('-')
    REDO = set(range(int(lo), int(hi or lo) + 1))
else:
    REDO = set()

def key(name):
    n = (name or '').strip()
    if not n: return None
    return KEYS.get(n.lower()) or re.sub(r'[^a-z0-9]+', '-', n.lower()).strip('-')

def cfbd(path, **params):
    url = 'https://api.collegefootballdata.com' + path + '?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + KEY, 'Accept': 'application/json'})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=90) as r: return json.loads(r.read())
        except Exception as e:
            if attempt == 3: raise
            time.sleep(5 * (attempt + 1))

store = json.load(open(OUT)) if os.path.exists(OUT) else {'names': {}, 'seasons': {}}
names, seasons = store['names'], store['seasons']
for y in [y for y in seasons if int(y) < FIRST]: del seasons[y]   # keep only FIRST_SEASON on
todo = sorted(REDO) + [y for y in range(FIRST, CURRENT + 1) if str(y) not in seasons and y not in REDO][:MAX_NEW]
if str(CURRENT) in seasons: todo.append(CURRENT)   # the current season is always refreshed
calls = 0
for y in todo:
    games = cfbd('/games', year=y, seasonType='both'); calls += 1
    pairs, post, playoff, teams = {}, {}, {}, {}
    for g in games:
        hp, ap = g.get('homePoints'), g.get('awayPoints')
        if hp is None or ap is None: continue
        if g.get('homeClassification') not in D1 or g.get('awayClassification') not in D1: continue
        hc, ac = key(g.get('homeConference')), key(g.get('awayConference'))
        if not hc or not ac: continue
        names.setdefault(hc, g['homeConference']); names.setdefault(ac, g['awayConference'])
        res = (1 if hp > ap else -1 if hp < ap else 0)   # from home team's side
        # conference vs conference (skip games inside one conference)
        if hc != ac:
            a, b = sorted([hc, ac]); r = res if a == hc else -res
            rec = pairs.setdefault(f'{a}|{b}', [0, 0, 0]); rec[0 if r > 0 else 1 if r < 0 else 2] += 1
        # each team vs each conference (for coach records)
        for team, oppc, r in ((g['homeTeam'], ac, res), (g['awayTeam'], hc, -res)):
            t = teams.setdefault(team, {}).setdefault(oppc, [0, 0, 0]); t[0 if r > 0 else 1 if r < 0 else 2] += 1
        if g.get('seasonType') == 'postseason':
            notes = g.get('notes') or ''
            # CFP only: FBS vs. FBS (FCS playoff games are left out so they don't mix into CFP numbers).
            is_fbs = g.get('homeClassification') == 'fbs' and g.get('awayClassification') == 'fbs'
            is_playoff = is_fbs and bool(re.search(r'playoff|\bcfp\b', notes, re.I)) or \
                is_fbs and bool(SEMIS.get(y) and re.search(SEMIS[y], notes, re.I)) or \
                {g['homeTeam'], g['awayTeam']} in PLAYOFF_GAMES.get(y, [])
            for team, conf, r in ((g['homeTeam'], hc, res), (g['awayTeam'], ac, -res)):
                p = post.setdefault(conf, [0, 0, 0]); p[0 if r > 0 else 1 if r < 0 else 2] += 1
                if is_playoff:
                    q = playoff.setdefault(conf, {'w': 0, 'l': 0, 'teams': []})
                    q['w' if r > 0 else 'l'] += 1
                    if team not in q['teams']: q['teams'].append(team)
    seasons[str(y)] = {'pairs': pairs, 'postseason': post, 'playoff': playoff, 'teams': teams}
    if y in REDO and os.environ.get('SHOW_NOTES'):
        print('   postseason notes:', sorted({(g.get('notes') or '-')[:60] + ' [' + (g.get('homeClassification') or '') + ']' for g in games if g.get('seasonType') == 'postseason'})[:40])
    print(y, len(games), 'games,', len(pairs), 'conference pairs,', sum(len(v['teams']) for v in playoff.values()), 'playoff teams')

store['seasons'] = dict(sorted(seasons.items()))
store['updated'] = NOW.strftime('%Y-%m-%dT%H:%MZ')
store['note'] = ('pairs "a|b": [a wins, b wins, ties]. postseason/teams: [wins, losses, ties]. '
                 'playoff = College Football Playoff games only (FBS); appearances = len(teams). Seasons start in 1996 (the Big 12).')
os.makedirs('conferences', exist_ok=True)
json.dump(store, open(OUT, 'w'), separators=(',', ':'))
print(f'{calls} CollegeFootballData calls; {len(seasons)} seasons stored')
