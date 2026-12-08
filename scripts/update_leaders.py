"""FBS national leaders by season, for the head-to-head's bars in mixed-position rows.

From CollegeFootballData's season stats for every FBS player (regular season + bowls). Counting stats: the
highest total. Rates use NCAA-style minimums per team game (MIN below); per-game stats divide by the team's
games that season (from conferences/football.json). Keys match ESPN's stat names used by the embed.
Writes leaders/football.json. Past seasons are fetched once; the current season every run.
"""
import json, os, sys, time, urllib.request, urllib.parse
from collections import defaultdict
from datetime import datetime, timezone

KEY = os.environ.get('CFBD_API_KEY') or sys.exit('CFBD_API_KEY is not set')
OUT = 'leaders/football.json'
NOW = datetime.now(timezone.utc)
CURRENT = NOW.year if NOW.month >= 8 else NOW.year - 1
FIRST = 2008   # CollegeFootballData's player stats are thin before this

# (CFBD category, statType) -> our key
TOTALS = {
    ('passing', 'YDS'): 'passing.passingYards', ('passing', 'TD'): 'passing.passingTouchdowns',
    ('rushing', 'YDS'): 'rushing.rushingYards', ('rushing', 'TD'): 'rushing.rushingTouchdowns',
    ('receiving', 'REC'): 'receiving.receptions', ('receiving', 'YDS'): 'receiving.receivingYards', ('receiving', 'TD'): 'receiving.receivingTouchdowns',
    ('defensive', 'TOT'): 'defensive.totalTackles', ('defensive', 'SOLO'): 'defensive.soloTackles', ('defensive', 'TFL'): 'defensive.tacklesForLoss',
    ('defensive', 'SACKS'): 'defensive.sacks', ('defensive', 'PD'): 'defensive.passesDefended', ('interceptions', 'INT'): 'defensiveinterceptions.interceptions',
    ('fumbles', 'REC'): 'general.fumblesRecovered', ('kicking', 'FGM'): 'kicking.fieldGoalsMade', ('kicking', 'FGA'): 'kicking.fieldGoalAttempts',
    ('kicking', 'LONG'): 'kicking.longFieldGoalMade', ('kicking', 'XPM'): 'kicking.extraPointsMade', ('kicking', 'PTS'): 'scoring.totalPoints',
    ('punting', 'NO'): 'punting.punts', ('punting', 'YDS'): 'punting.puntYards', ('punting', 'LONG'): 'punting.longPunt',
    ('punting', 'In 20'): 'punting.puntsInside20',
}
# rate key -> (numerator, denominator, minimum denominator per team game, multiplier)
RATES = {
    'passing.completionPct': (('passing', 'COMPLETIONS'), ('passing', 'ATT'), 15, 100),
    'passing.yardsPerPassAttempt': (('passing', 'YDS'), ('passing', 'ATT'), 15, 1),
    'rushing.yardsPerRushAttempt': (('rushing', 'YDS'), ('rushing', 'CAR'), 10, 1),
    'receiving.yardsPerReception': (('receiving', 'YDS'), ('receiving', 'REC'), 2.5, 1),
    'kicking.fieldGoalPct': (('kicking', 'FGM'), ('kicking', 'FGA'), 1, 100),
    'punting.grossAvgPuntYards': (('punting', 'YDS'), ('punting', 'NO'), 3.6, 1),
}
PER_GAME = {'passing.passingYardsPerGame': ('passing', 'YDS'), 'rushing.rushingYardsPerGame': ('rushing', 'YDS'),
            'receiving.receivingYardsPerGame': ('receiving', 'YDS')}

def cfbd(path, **params):
    url = 'https://api.collegefootballdata.com' + path + '?' + urllib.parse.urlencode(params)
    for a in range(4):
        try:
            req = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + KEY, 'Accept': 'application/json'})
            with urllib.request.urlopen(req, timeout=120) as r: return json.loads(r.read())
        except Exception:
            if a == 3: raise
            time.sleep(5 * (a + 1))

fb = json.load(open('conferences/football.json')) if os.path.exists('conferences/football.json') else {'seasons': {}}
store = json.load(open(OUT)) if os.path.exists(OUT) else {'seasons': {}}
store.setdefault('seasons', {})
todo = [y for y in range(FIRST, CURRENT + 1) if str(y) not in store['seasons']] + ([CURRENT] if str(CURRENT) in store['seasons'] else [])
for y in todo:
    fbs = {t['school'] for t in cfbd('/teams/fbs', year=y)}
    rows = [r for r in cfbd('/stats/player/season', year=y, seasonType='both') if r.get('team') in fbs]
    players = defaultdict(dict)
    for r in rows:
        try: v = float(r['stat'])
        except (TypeError, ValueError): continue
        p = players[(r.get('playerId'), r.get('team'))]
        k = (r.get('category'), r.get('statType'))
        # Regular season and bowl rows come separately: add them up (longest = the bigger one).
        p[k] = max(p.get(k, 0), v) if k[1] == 'LONG' else p.get(k, 0) + v
        p['team'] = r.get('team')
    tg = {t: sum(sum(x) for x in recs.values()) for t, recs in fb['seasons'].get(str(y), {}).get('teams', {}).items()}
    best = {}
    def put(k, v):
        if v is not None and v > best.get(k, float('-inf')): best[k] = v
    for p in players.values():
        games = tg.get(p['team']) or 12
        for src, k in TOTALS.items():
            if src in p: put(k, p[src])
        for k, (num, den, per, mult) in RATES.items():
            if p.get(den, 0) >= per * games and p.get(den): put(k, mult * p.get(num, 0) / p[den])
        for k, src in PER_GAME.items():
            if src in p: put(k, p[src] / games)
    store['seasons'][str(y)] = {k: round(v, 2) for k, v in sorted(best.items())}
    print(y, len(players), 'players;', 'rush yds', best.get('rushing.rushingYards'), '| yds/carry', round(best.get('rushing.yardsPerRushAttempt', 0), 2),
          '| comp %', round(best.get('passing.completionPct', 0), 1), '| pass yds/g', round(best.get('passing.passingYardsPerGame', 0), 1),
          '| punt avg', round(best.get('punting.grossAvgPuntYards', 0), 1))
store['seasons'] = dict(sorted(store['seasons'].items()))
store['updated'] = NOW.strftime('%Y-%m-%dT%H:%MZ')
store['minimums'] = {k: f'{per} per team game ({den[1]})' for k, (num, den, per, mult) in RATES.items()}
store['note'] = 'Per-game stats use the team\'s games that season. Not available: YAC, net punt avg, 50+ FGs, forced fumbles, XP%.'
os.makedirs('leaders', exist_ok=True)
json.dump(store, open(OUT, 'w'), separators=(',', ':'))
