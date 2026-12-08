"""FBS national leaders by season, for the head-to-head's bars in mixed-position rows.

From ESPN's season stats for every FBS player. Counting stats: the highest total. Rates and averages
use NCAA-style minimums (see MIN below) so a one-carry 60-yard average can't "lead the nation".
Writes leaders/football.json: {"seasons": {"2025": {"rushing.rushingYards": 1846, ...}}}.
Past seasons are fetched once; the current season every run.
"""
import json, os, time, urllib.request
from datetime import datetime, timezone

OUT = 'leaders/football.json'
NOW = datetime.now(timezone.utc)
CURRENT = NOW.year if NOW.month >= 8 else NOW.year - 1
FIRST = 2004
BASE = 'https://site.web.api.espn.com/apis/common/v3/sports/football/college-football/statistics/byathlete'

# stat -> (attempts stat, minimum per game played). Per-game stats need 75% of the season's most games played.
MIN = {
    'passing.completionPct': ('passing.passingAttempts', 15), 'passing.yardsPerPassAttempt': ('passing.passingAttempts', 15),
    'rushing.yardsPerRushAttempt': ('rushing.rushingAttempts', 10), 'receiving.yardsPerReception': ('receiving.receptions', 2.5),
    'kicking.fieldGoalPct': ('kicking.fieldGoalAttempts', 1), 'kicking.extraPointPct': ('kicking.extraPointAttempts', 2),
    'punting.grossAvgPuntYards': ('punting.punts', 3.6), 'punting.netAvgPuntYards': ('punting.punts', 3.6),
}
PER_GAME = {'passing.passingYardsPerGame', 'rushing.rushingYardsPerGame', 'receiving.receivingYardsPerGame', 'scoring.totalPointsPerGame'}

def get(url):
    for a in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'SicEm365'}), timeout=60) as r:
                return json.loads(r.read())
        except Exception:
            if a == 3: raise
            time.sleep(3 * (a + 1))

def season_players(y):
    players = {}
    for cat in ('offense', 'defense', 'specialTeams'):
        page = 1
        while True:
            d = get(f'{BASE}?season={y}&seasontype=2&limit=500&page={page}&category={cat}&qualified=false')
            names = {c['name']: c['names'] for c in d.get('categories', [])}
            for a in d.get('athletes', []):
                row = players.setdefault(a['athlete']['id'], {})
                for c in a.get('categories', []):
                    for n, v in zip(names.get(c['name'], []), c.get('values', [])):
                        if v not in (None, ''):
                            try: row[f"{c['name']}.{n}"] = float(v)
                            except (TypeError, ValueError): pass
            pages = (d.get('pagination') or {}).get('pages', 1)
            if page >= pages: break
            page += 1
    return players

store = json.load(open(OUT)) if os.path.exists(OUT) else {'seasons': {}}
todo = [y for y in range(FIRST, CURRENT + 1) if str(y) not in store['seasons']] + ([CURRENT] if str(CURRENT) in store['seasons'] else [])
for y in todo:
    players = season_players(y)
    gp_max = max((p.get('general.gamesPlayed', 0) for p in players.values()), default=0)
    best = {}
    for p in players.values():
        gp = p.get('general.gamesPlayed', 0) or 0
        for k, v in p.items():
            if k in MIN:
                att, per = MIN[k]
                if p.get(att, 0) < per * max(gp, 1): continue
            if k in PER_GAME and gp < 0.75 * gp_max: continue
            if v > best.get(k, float('-inf')): best[k] = v
    store['seasons'][str(y)] = {k: round(v, 2) for k, v in sorted(best.items())}
    print(y, len(players), 'players;', 'rush yds', best.get('rushing.rushingYards'), '| yds/carry', best.get('rushing.yardsPerRushAttempt'),
          '| comp %', best.get('passing.completionPct'), '| punt avg', best.get('punting.grossAvgPuntYards'))
store['seasons'] = dict(sorted(store['seasons'].items()))
store['updated'] = NOW.strftime('%Y-%m-%dT%H:%MZ')
store['minimums'] = {k: f'{per} {att.split(".")[1]} per game' for k, (att, per) in MIN.items()}
store['minimums']['per-game stats'] = 'played 75% of the most games anyone played that season'
os.makedirs('leaders', exist_ok=True)
json.dump(store, open(OUT, 'w'), separators=(',', ':'))
