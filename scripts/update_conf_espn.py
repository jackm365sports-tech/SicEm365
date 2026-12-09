"""Conference-vs-conference records, NCAA Tournament records/appearances and team-vs-conference
records by season for men's & women's basketball, women's soccer and baseball, from ESPN.

SPORT=mbb|wbb|soc|base. Writes conferences/<sport>.json in the same shape as football.json.
Coverage (what ESPN has complete): basketball 2002-, baseball 2022- (2021 is missing about a third of its games), soccer 2023-.
Past seasons are fetched once; the current season is refetched every run.
For the sports in HISTORY_SPORTS it also saves every game, for the program comparison embed:
history/<sport>/<season>.json  {"games": [[date, home, away, home conf, away conf, home score, away score, flags], ...]}
flags: c = conference game, s = postseason, p = NCAA Tournament. Seasons missing that file are refetched.
"""
import json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

SPORT = os.environ.get('SPORT', 'mbb')
CFG = {
    'mbb':  dict(path='basketball/mens-college-basketball', first=2002, start=(11, 1), end=(4, 12), mode='scoreboard'),
    'wbb':  dict(path='basketball/womens-college-basketball', first=2002, start=(11, 1), end=(4, 12), mode='scoreboard'),
    'base': dict(path='baseball/college-baseball', first=2022, mode='teams'),
    'soc':  dict(path='soccer/usa.ncaa.w.1', first=2023, mode='teams'),
}[SPORT]
SITE = 'https://site.api.espn.com/apis/site/v2/sports/' + CFG['path']
CORE = 'https://sports.core.api.espn.com/v2/sports/' + CFG['path'].replace('/', '/leagues/', 1)
OUT = f'conferences/{SPORT}.json'
NOW = datetime.now(timezone.utc)
# Season label = the year the season ends (2025 = 2024-25 basketball); soccer = fall year.
if SPORT in ('mbb', 'wbb'): CURRENT = NOW.year + 1 if NOW.month >= 10 else NOW.year
elif SPORT == 'base': CURRENT = NOW.year if NOW.month >= 2 else NOW.year - 1
else: CURRENT = NOW.year if NOW.month >= 8 else NOW.year - 1
MAX_NEW = int(os.environ.get('MAX_NEW_SEASONS', '30'))
HISTORY_SPORTS = {'base', 'soc'}       # add 'mbb', then 'wbb', when their program comparisons are turned on
HISTORY = SPORT in HISTORY_SPORTS
hist_path = lambda y: f'history/{SPORT}/{y}.json'
NOT_NCAA = re.compile(r'\bNIT\b|\bWNIT\b|\bCBI\b|\bCIT\b|\bWBI\b|invitational|crown|classic|vegas|\bTBC\b|conference|tournament -|' +
                      r'big 12|sec |acc |big ten|big east|pac-12|american|mountain west|atlantic 10|west coast|missouri valley', re.I)
IS_NCAA = re.compile(r"basketball championship|ncaa|region|final four|first four|opening round|national championship|"
                     r"^championship|college cup|college world series|super regional|regional", re.I)
KEYS = {'american athletic conference': 'american', 'american conference': 'american', 'mid-american conference': 'mac',
        'conference usa': 'conference-usa', 'atlantic coast conference': 'acc', 'southeastern conference': 'sec', 'big 12 conference': 'big-12',
        'big ten conference': 'big-ten', 'pac-12 conference': 'pac-12', 'pac-10 conference': 'pac-10', 'big east conference': 'big-east',
        'west coast conference': 'wcc', 'atlantic 10 conference': 'atlantic-10', 'missouri valley conference': 'missouri-valley',
        'mountain west conference': 'mountain-west', 'sun belt conference': 'sun-belt', 'southern conference': 'socon',
        'southland conference': 'southland', 'southwestern athletic conference': 'swac', 'mid-eastern athletic conference': 'meac',
        'ohio valley conference': 'ovc', 'northeast conference': 'nec', 'coastal athletic association': 'caa', 'colonial athletic association': 'caa',
        'ivy league': 'ivy-league', 'metro atlantic athletic conference': 'maac', 'atlantic sun conference': 'asun', 'asun conference': 'asun',
        'summit league': 'summit-league', 'patriot league': 'patriot-league', 'western athletic conference': 'wac', 'horizon league': 'horizon',
        'big sky conference': 'big-sky', 'big south conference': 'big-south', 'big west conference': 'big-west', 'america east conference': 'america-east',
        'united athletic conference': 'uac', 'division i independents': 'independents'}
def is_post(stype):
    # ESPN season types: 2 regular season, 3 postseason; baseball also uses 4 (super regionals) and 5 (College World Series).
    # (Soccer uses other numbers for its regular season, so only baseball reads 4 and 5 as postseason.)
    t = str(stype)
    return t == '3' or (SPORT == 'base' and t in ('4', '5'))

def ckey(name):
    n = (name or '').strip()
    return KEYS.get(n.lower()) or re.sub(r'[^a-z0-9]+', '-', re.sub(r'\s+conference$', '', n.lower())).strip('-') if n else None

def get(url, tries=4):
    for a in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'SicEm365'})
            with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code in (400, 404): return None
            if a == tries - 1: raise
        except Exception:
            if a == tries - 1: raise
        time.sleep(2 * (a + 1))

group_names = {}
def group_name(ref):
    if ref not in group_names:
        g = get(ref.replace('http://', 'https://')) or {}
        group_names[ref] = (g.get('name') or g.get('shortName') or '') if g.get('isConference', True) else ''
    return group_names[ref]

def games_scoreboard(season):
    """All Division I games of one season, a week at a time."""
    d = date(season - 1, *CFG['start']); end = date(season, *CFG['end'])
    weeks = []
    while d <= end:
        weeks.append((d, min(d + timedelta(days=6), end))); d += timedelta(days=7)
    def week(w):
        r = get(f"{SITE}/scoreboard?dates={w[0]:%Y%m%d}-{w[1]:%Y%m%d}&groups=50&limit=1000")
        if r is not None: return r.get('events', [])
        evs = []                     # older seasons don't take date ranges: one day at a time
        for i in range((w[1] - w[0]).days + 1):
            r = get(f"{SITE}/scoreboard?dates={w[0] + timedelta(days=i):%Y%m%d}&groups=50&limit=1000") or {}
            evs += r.get('events', [])
        return evs
    with ThreadPoolExecutor(6) as ex: evs = [e for ws in ex.map(week, weeks) for e in ws]
    conf_ids = {}
    for e in evs:
        for c in (e.get('competitions') or [{}])[0].get('competitors', []):
            if c['team'].get('conferenceId'): conf_ids[c['team']['conferenceId']] = None
    for cid in conf_ids:
        g = get(f'{CORE}/seasons/{season}/types/2/groups/{cid}') or {}
        conf_ids[cid] = g.get('name') or g.get('shortName') or ''
    out = []
    for e in evs:
        if not e.get('competitions'): continue
        comp = e['competitions'][0]
        if not comp.get('status', {}).get('type', {}).get('completed'): continue
        teams = []
        for c in comp['competitors']:
            teams.append((c['team'].get('location') or c['team'].get('displayName'), conf_ids.get(c['team'].get('conferenceId'), ''), c.get('score'), c.get('homeAway')))
        notes = ' / '.join(n.get('headline', '') for n in comp.get('notes', []))
        out.append((e['id'], teams, e.get('season', {}).get('type'), notes, str(e.get('date', ''))[:10]))
    return out

def games_teams(season):
    """Every team's schedule (baseball/soccer scoreboards are incomplete), with each team's conference that season."""
    tl = get(f'{SITE}/teams?limit=1000') or {}
    ids = [t['team']['id'] for t in tl['sports'][0]['leagues'][0]['teams']]
    def team(tid):
        info = get(f'{CORE}/seasons/{season}/teams/{tid}') or {}
        conf = group_name(info['groups']['$ref']) if info.get('groups') else ''
        sched = get(f'{SITE}/teams/{tid}/schedule?season={season}') or {}
        evs = sched.get('events', [])
        if SPORT == 'base':   # baseball's default schedule leaves out most postseason games: ask for them too
            post = get(f'{SITE}/teams/{tid}/schedule?season={season}&seasontype=3') or {}
            have = {e['id'] for e in evs}
            evs += [e for e in post.get('events', []) if e['id'] not in have]
        return tid, conf, evs
    with ThreadPoolExecutor(8) as ex: res = list(ex.map(team, ids))
    conf_of = {tid: conf for tid, conf, _ in res}
    if SPORT == 'base':
        # Team schedules stop partway through the NCAA Tournament: add every scoreboard day from
        # conference-tournament week through the College World Series.
        days = [date(season, 5, 15) + timedelta(days=i) for i in range(50)]
        def day(d):
            evs = []
            for extra in ('', '&groups=26'):
                r = get(f'{SITE}/scoreboard?dates={d:%Y%m%d}&limit=1000{extra}') or {}
                evs += r.get('events', [])
            return evs
        with ThreadPoolExecutor(6) as ex: sb = [e for evs in ex.map(day, days) for e in evs]
        res.append(('_scoreboard', '', sb))
    # ESPN's soccer/baseball conference data is patchy: use each school's basketball conference that school year
    # (soccer -> women's basketball, baseball -> men's), keeping ESPN's own answer where it has one.
    src, yr = ('wbb', season + 1) if SPORT == 'soc' else ('mbb', season)
    bb = json.load(open(f'conferences/{src}.json')) if os.path.exists(f'conferences/{src}.json') else {'seasons': {}, 'names': {}}
    members = bb['seasons'].get(str(yr), bb['seasons'].get(str(yr - 1), {})).get('members', {})
    loc = {t['team']['id']: t['team'].get('location') for t in tl['sports'][0]['leagues'][0]['teams']}
    conf_of = {tid: conf_of.get(tid) or bb['names'].get(members.get(loc.get(tid)), '') for tid in ids}
    seen, out = set(), []
    for _, _, evs in res:
        for e in evs:
            if not e.get('id') or e['id'] in seen or not e.get('competitions'): continue
            comp = e['competitions'][0]
            if not comp.get('status', {}).get('type', {}).get('completed'): continue
            seen.add(e['id'])
            teams = []
            for c in comp['competitors']:
                sc = c.get('score'); sc = sc.get('value') if isinstance(sc, dict) else sc
                teams.append((c['team'].get('location') or c['team'].get('displayName'), conf_of.get(c['team']['id'], ''), sc, c.get('homeAway')))
            notes = ' / '.join(n.get('headline', '') for n in comp.get('notes', []))
            stype = (e.get('seasonType') or e.get('season') or {}).get('type')
            # ESPN doesn't mark the women's soccer NCAA Tournament. From November on, conference tournaments are
            # games inside one conference, so a game between two conferences after the first week of November is a tournament game (and anything
            # from Nov. 18 on is, since every conference tournament is over by then).
            day = str(e.get('date', ''))[:10]
            if SPORT == 'soc' and f'{season}-11-06' <= day <= f'{season}-12-31' and len(teams) == 2 and teams[0][1] and teams[1][1] \
                    and (teams[0][1] != teams[1][1] or day >= f'{season}-11-18'):
                stype, notes = 3, notes or 'NCAA Tournament'
            if SPORT == 'soc' and str(e.get('date', ''))[:4] > str(season): continue   # spring games
            out.append((e['id'], teams, stype, notes, day))
    return out

store = json.load(open(OUT)) if os.path.exists(OUT) else {'names': {}, 'seasons': {}}
names, seasons = store['names'], store['seasons']
for y in [y for y in seasons if int(y) < CFG['first']]: del seasons[y]   # keep only CFG['first'] on
todo = [y for y in range(CFG['first'], CURRENT + 1) if str(y) not in seasons or (HISTORY and not os.path.exists(hist_path(y)))][:MAX_NEW]
if str(CURRENT) in seasons and CURRENT not in todo: todo.append(CURRENT)
for y in todo:
    games = (games_scoreboard if CFG['mode'] == 'scoreboard' else games_teams)(y)
    pairs, post, playoff, teams, members, hist = {}, {}, {}, {}, {}, []
    for gid, side, stype, notes, day in games:
        if len(side) != 2: continue
        (t1, c1, s1, _), (t2, c2, s2, _) = side
        try: s1, s2 = float(s1), float(s2)
        except (TypeError, ValueError): continue
        k1, k2 = ckey(c1), ckey(c2)
        if not k1 or not k2: continue     # a non-Division I opponent
        names.setdefault(k1, c1); names.setdefault(k2, c2)
        members[t1] = k1; members[t2] = k2
        res = 1 if s1 > s2 else -1 if s1 < s2 else 0
        if k1 != k2:
            a, b = sorted([k1, k2]); r = res if a == k1 else -res
            rec = pairs.setdefault(f'{a}|{b}', [0, 0, 0]); rec[0 if r > 0 else 1 if r < 0 else 2] += 1
        for team, oppc, r in ((t1, k2, res), (t2, k1, -res)):
            t = teams.setdefault(team, {}).setdefault(oppc, [0, 0, 0]); t[0 if r > 0 else 1 if r < 0 else 2] += 1
        ncaa = is_post(stype) and ((SPORT == 'soc') or (bool(notes) and bool(IS_NCAA.search(notes)) and not NOT_NCAA.search(notes)))
        if HISTORY:
            home, away = (side[1], side[0]) if side[0][3] == 'away' else (side[0], side[1])
            hs, as_ = (s2, s1) if side[0][3] == 'away' else (s1, s2)
            hk, ak = (k2, k1) if side[0][3] == 'away' else (k1, k2)
            fl = ('c' if k1 == k2 and k1 != 'independents' and not ncaa else '') + ('s' if is_post(stype) else '') + ('p' if ncaa else '')
            num = lambda v: int(v) if float(v).is_integer() else v
            hist.append([day, home[0], away[0], hk, ak, num(hs), num(as_), fl])
        if is_post(stype):
            for team, conf, r in ((t1, k1, res), (t2, k2, -res)):
                p = post.setdefault(conf, [0, 0, 0]); p[0 if r > 0 else 1 if r < 0 else 2] += 1
                if ncaa:
                    q = playoff.setdefault(conf, {'w': 0, 'l': 0, 't': 0, 'teams': []})
                    q['w' if r > 0 else 'l' if r < 0 else 't'] += 1
                    if team not in q['teams']: q['teams'].append(team)
    seasons[str(y)] = {'pairs': pairs, 'postseason': post, 'playoff': playoff, 'teams': teams, 'members': dict(sorted(members.items()))}
    print(SPORT, y, len(games), 'games,', len(pairs), 'pairs,', sum(len(v['teams']) for v in playoff.values()), 'NCAA tournament teams')
    if HISTORY:
        os.makedirs(f'history/{SPORT}', exist_ok=True)
        json.dump({'season': y, 'games': sorted(hist)}, open(hist_path(y), 'w'), separators=(',', ':'))
    sample = sorted({n for _, _, st, n, _ in games if is_post(st) and n})[:6]
    if sample: print('   postseason labels:', sample)

store['seasons'] = dict(sorted(seasons.items()))
store['updated'] = NOW.strftime('%Y-%m-%dT%H:%MZ')
store['coverage'] = f"{CFG['first']}-"
store['note'] = ('Season = year the season ends (soccer: fall year). pairs "a|b": [a wins, b wins, ties]. '
                 'postseason/teams: [wins, losses, ties]. playoff = NCAA Tournament games; appearances = len(teams).')
os.makedirs('conferences', exist_ok=True)
json.dump(store, open(OUT, 'w'), separators=(',', ':'))
