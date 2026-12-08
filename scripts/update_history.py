"""Stored history for the team head-to-head embed (programs and conferences), 1996 on.

Football games (CollegeFootballData): history/football/<season>.json
    {"games": [[date, home, away, home conf, away conf, home pts, away pts, flags], ...]}
    Every completed game with at least one FBS team. Conference = the one each team was in that season.
    flags: c = conference game, n = neutral site, g = conference championship game,
           b = bowl game, p = College Football Playoff game (FBS only), s = postseason.
Conferences, every sport: history/<sport>/conferences.json
    Copied from conferences/<sport>.json (the daily conference job) without the per-team detail:
    {"seasons": {season: {"pairs", "postseason", "playoff"}}, "names": {...}}
history/index.json lists what is stored and when it was updated.

Past football seasons are fetched once; the current season is refetched every run.
"""
import json, os, re, sys, time, urllib.request, urllib.parse
from datetime import datetime, timezone
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conf_keys import key

FIRST = 1996                      # the Big 12's first season; nothing older is kept
NOW = datetime.now(timezone.utc)
CURRENT = NOW.year if NOW.month >= 8 else NOW.year - 1
OUT = 'history'
SPORTS = ['football', 'mbb', 'wbb', 'base', 'soc']

# 4-team CFP era (2014-2023): the two semifinal bowls each season (their notes don't always say "Playoff").
SEMIS = {2014: 'rose|sugar', 2015: 'orange|cotton', 2016: 'peach|fiesta', 2017: 'rose|sugar', 2018: 'orange|cotton',
         2019: 'peach|fiesta', 2020: 'rose|sugar', 2021: 'orange|cotton', 2022: 'peach|fiesta', 2023: 'rose|sugar'}
PLAYOFF_GAMES = {2015: [{'Clemson', 'Oklahoma'}, {'Alabama', 'Michigan State'}],
                 2016: [{'Alabama', 'Washington'}, {'Clemson', 'Ohio State'}]}


def cfbd(path, **params):
    k = os.environ.get('CFBD_API_KEY') or sys.exit('CFBD_API_KEY is not set')
    url = 'https://api.collegefootballdata.com' + path + '?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + k, 'Accept': 'application/json'})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.loads(r.read())
        except Exception:
            if attempt == 4: raise
            time.sleep(6 * (attempt + 1))


def football():
    os.makedirs(f'{OUT}/football', exist_ok=True)
    for y in range(FIRST, CURRENT + 1):
        path = f'{OUT}/football/{y}.json'
        if os.path.exists(path) and y != CURRENT and not os.environ.get('REDO_ALL'):
            continue
        games, rows = cfbd('/games', year=y, seasonType='both'), []
        for g in games:
            hp, ap = g.get('homePoints'), g.get('awayPoints')
            if hp is None or ap is None: continue
            hcl, acl = g.get('homeClassification'), g.get('awayClassification')
            if 'fbs' not in (hcl, acl): continue
            notes, post = g.get('notes') or '', g.get('seasonType') == 'postseason'
            fbs2 = hcl == 'fbs' and acl == 'fbs'
            flags = ''
            if g.get('conferenceGame'): flags += 'c'
            if g.get('neutralSite'): flags += 'n'
            if g.get('conferenceGame') and re.search(r'championship', notes, re.I) and not post: flags += 'g'
            if post:
                flags += 's'
                playoff = fbs2 and (bool(re.search(r'playoff|\bcfp\b', notes, re.I))
                                    or bool(SEMIS.get(y) and re.search(SEMIS[y], notes, re.I))
                                    or {g['homeTeam'], g['awayTeam']} in PLAYOFF_GAMES.get(y, []))
                if playoff: flags += 'p'
                # Bowls: FBS postseason games, except playoff games that aren't bowls
                # (first-round campus games and the title game).
                if fbs2 and (not playoff or re.search(r'bowl', notes, re.I) or (SEMIS.get(y) and re.search(SEMIS[y], notes, re.I))):
                    flags += 'b'
            date = (g.get('startDate') or '')[:10]
            rows.append([date, g['homeTeam'], g['awayTeam'], key(g.get('homeConference')) or '', key(g.get('awayConference')) or '',
                         hp, ap, flags])
        rows.sort()
        json.dump({'season': y, 'games': rows}, open(path, 'w'), separators=(',', ':'))
        print('football', y, len(rows), 'games')
        time.sleep(0.5)


def conferences():
    for sport in SPORTS:
        src = f'conferences/{sport}.json'
        if not os.path.exists(src): continue
        d = json.load(open(src))
        seasons = {y: {k: v for k, v in s.items() if k != 'teams'} for y, s in d.get('seasons', {}).items() if int(y) >= FIRST}
        os.makedirs(f'{OUT}/{sport}', exist_ok=True)
        json.dump({'names': d.get('names', {}), 'coverage': d.get('coverage', f'{FIRST}-'), 'seasons': seasons},
                  open(f'{OUT}/{sport}/conferences.json', 'w'), separators=(',', ':'))
        print(sport, 'conferences:', len(seasons), 'seasons')


if __name__ == '__main__':
    if os.environ.get('CFBD_API_KEY'): football()
    conferences()
    def stored(sport):
        d = f'{OUT}/{sport}'
        return sorted(int(f[:-5]) for f in os.listdir(d) if f[:-5].isdigit()) if os.path.isdir(d) else []
    fb = stored('football')
    idx = {'updated': NOW.strftime('%Y-%m-%dT%H:%MZ'), 'first': FIRST,
           'football_games': [fb[0], fb[-1]] if fb else None,
           # seasons with every game saved, per sport (program comparisons)
           'games': {s: [g[0], g[-1]] for s in SPORTS if (g := stored(s))},
           'conferences': {s: sorted(json.load(open(f'{OUT}/{s}/conferences.json'))['seasons'])[::max(1, 999)][:1] +
                           sorted(json.load(open(f'{OUT}/{s}/conferences.json'))['seasons'])[-1:]
                           for s in SPORTS if os.path.exists(f'{OUT}/{s}/conferences.json')}}
    json.dump(idx, open(f'{OUT}/index.json', 'w'), indent=1)
    print(json.dumps(idx))
