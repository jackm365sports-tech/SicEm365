#!/usr/bin/env python3
"""Collects national ranks for Big 12 teams into metrics/*.json for the SicEm365 standings pages.

  NCAA NET (men's and women's basketball) and RPI (soccer, baseball)  - ncaa.com rankings pages
  T-Rank (men's basketball)                                           - barttorvik.com season file
  BPI (men's basketball) and FPI (football)                           - ESPN
  FEI (football)                                                      - bcftoys.com
  SP+ (football)                                                      - collegefootballdata.com (needs CFBD_API_KEY)

Run by .github/workflows/update-metrics.yml a few times a day. Standard library only.
A source that fails keeps its last saved numbers, and a file is only rewritten when its numbers change,
so the workflow commits nothing when nothing is new.
"""
import csv, datetime, html, io, json, os, re, sys, urllib.request

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'metrics')
UA = 'Mozilla/5.0 (compatible; SicEm365-standings-metrics/1.0)'
BIG12 = ['Arizona', 'Arizona State', 'Baylor', 'BYU', 'Cincinnati', 'Colorado', 'Houston', 'Iowa State', 'Kansas',
         'Kansas State', 'Oklahoma State', 'TCU', 'Texas Tech', 'UCF', 'Utah', 'West Virginia']
ALIAS = {'brighamyoung': 'byu', 'centralflorida': 'ucf', 'texaschristian': 'tcu'}
MONTHS = {m: i + 1 for i, m in enumerate(['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'])}


def norm(name):
    s = html.unescape(name).lower().strip()
    s = re.sub(r'\bst\.?$', 'state', s)            # "Iowa St." -> "iowa state"
    s = re.sub(r'[^a-z0-9]', '', s.replace('&', 'and'))
    return ALIAS.get(s, s)


CANON = {norm(n): n for n in BIG12}
big12 = lambda name: CANON.get(norm(name))


def get(url, headers=None):
    req = urllib.request.Request(url, headers=dict({'User-Agent': UA, 'Accept-Encoding': 'identity'}, **(headers or {})))
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode('utf-8', 'replace')


def cells(row_html):
    return [html.unescape(re.sub(r'<[^>]+>', '', c)).strip() for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', row_html, re.S)]


def rows(page):
    return [cells(r) for r in re.findall(r'<tr[^>]*>(.*?)</tr>', page, re.S)]


def num(s):
    m = re.search(r'\d+', str(s or ''))
    return int(m.group()) if m else None


today = datetime.date.today()
BB_YEAR = today.year + 1 if today.month >= 7 else today.year   # basketball season, by the year it ends
FB_YEAR = today.year if today.month >= 2 else today.year - 1   # football season, by the year it starts


# ---- Sources: each returns {'teams': {name: {...}}, plus 'asof' or 'season'} -----------------------------
def ncaa(path):
    page = get('https://www.ncaa.com/rankings/' + path)
    teams = {}
    for c in rows(page):
        if len(c) >= 4 and c[3] == 'Big 12' and big12(c[1]) and num(c[0]):
            teams[big12(c[1])] = {'r': num(c[0])}
    m = re.search(r'Through Games\s+([A-Za-z]{3})[a-z]*\.?\s+(\d{1,2}),?\s+(\d{4})', page)
    asof = datetime.date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2))).isoformat() if m else None
    return {'asof': asof, 'teams': teams}


def torvik():
    data = list(csv.reader(io.StringIO(get(f'https://barttorvik.com/{BB_YEAR}_team_results.csv'))))
    h = data[0]
    i_off, i_def, i_bar = h.index('oe Rank'), h.index('de Rank'), h.index('barthag')
    teams = {}
    for r in data[1:]:
        if len(r) > i_bar and r[2] == 'B12' and big12(r[1]):
            teams[big12(r[1])] = {'r': num(r[0]), 'off': num(r[i_off]), 'def': num(r[i_def]), 'v': '%.3f' % float(r[i_bar])}
    return {'season': BB_YEAR, 'teams': teams}


def bpi():
    d = json.loads(get('https://site.web.api.espn.com/apis/fitt/v3/sports/basketball/mens-college-basketball/powerindex?region=us&lang=en&limit=500'))
    names = next(c['names'] for c in d['categories'] if c['name'] == 'bpi')
    i = {k: names.index(k) for k in ('bpi', 'bpirank', 'bpioffense', 'bpidefense')}
    teams = {}
    for t in d['teams']:
        name = big12(t['team'].get('location') or t['team'].get('shortDisplayName') or '')
        cat = next((c for c in t['categories'] if c['name'] == 'bpi'), None)
        if not name or not cat:
            continue
        teams[name] = {'r': num(cat['ranks'][i['bpirank']]) or num(cat['totals'][i['bpirank']]),
                       'off': num(cat['ranks'][i['bpioffense']]), 'def': num(cat['ranks'][i['bpidefense']]), 'v': cat['totals'][i['bpi']]}
    season = (d.get('currentSeason') or {}).get('year')
    return {'season': season, 'teams': teams}


def fpi():
    base = f'https://sports.core.api.espn.com/v2/sports/football/leagues/college-football/seasons/{FB_YEAR}'
    d = json.loads(get(base + '/powerindex?limit=300'))
    names = json.loads(get(f'https://site.api.espn.com/apis/site/v2/sports/football/college-football/teams?limit=1000&groups=80'))
    by_id = {}
    for sp in names.get('sports', []):
        for lg in sp.get('leagues', []):
            for t in lg.get('teams', []):
                tm = t.get('team', t)
                by_id[str(tm['id'])] = tm.get('location') or tm.get('shortDisplayName') or ''
    teams = {}
    for it in d.get('items', []):
        tid = re.search(r'/teams/(\d+)', it['team']['$ref']).group(1)
        name = big12(by_id.get(tid, ''))
        if not name:
            continue
        stat = {s['name']: s for s in it.get('predictives', []) + it.get('efficiencies', [])}
        val = lambda k: stat[k].get('value') if k in stat else None
        teams[name] = {'r': num(stat.get('fpirank', {}).get('displayValue')), 'off': num(val('offefficiencyrank')),
                       'def': num(val('defefficiencyrank')), 'v': stat.get('fpi', {}).get('displayValue')}
    return {'season': FB_YEAR, 'teams': teams}


def fei():
    page = get(f'https://bcftoys.com/{FB_YEAR}-fei/')
    teams = {}
    for c in rows(page):
        if len(c) >= 10 and num(c[0]) and big12(c[1]):
            teams[big12(c[1])] = {'r': num(c[0]), 'off': num(c[7]), 'def': num(c[9]), 'v': c[4]}
    return {'season': FB_YEAR, 'teams': teams}


def sp():
    key = os.environ.get('CFBD_API_KEY')
    if not key:
        raise RuntimeError('CFBD_API_KEY is not set')
    d = json.loads(get(f'https://api.collegefootballdata.com/ratings/sp?year={FB_YEAR}', {'Authorization': 'Bearer ' + key}))
    teams = {}
    for t in d:
        name = big12(t.get('team') or '')
        if name and t.get('conference') == 'Big 12' and t.get('ranking'):
            teams[name] = {'r': t['ranking'], 'off': (t.get('offense') or {}).get('ranking'),
                           'def': (t.get('defense') or {}).get('ranking'), 'v': t.get('rating')}
    return {'season': FB_YEAR, 'teams': teams}


FILES = {
    'football': {'sp': sp, 'fei': fei, 'fpi': fpi},
    'mbb': {'net': lambda: ncaa('basketball-men/d1/ncaa-mens-basketball-net-rankings'), 'torvik': torvik, 'bpi': bpi},
    'wbb': {'net': lambda: ncaa('basketball-women/d1/ncaa-womens-basketball-net-rankings')},
    'soccer': {'rpi': lambda: ncaa('soccer-women/d1/ncaa-womens-soccer-rpi')},
    'baseball': {'rpi': lambda: ncaa('baseball/d1/rpi')},
}


def main():
    os.makedirs(OUT, exist_ok=True)
    failed = 0
    for sport, sources in FILES.items():
        path = os.path.join(OUT, sport + '.json')
        try:
            old = json.load(open(path))
        except (OSError, ValueError):
            old = {}
        out = {'sources': {}}
        for key, fetch in sources.items():
            prev = (old.get('sources') or {}).get(key)
            try:
                new = fetch()
                if len(new['teams']) < 10:   # a page change or an empty off-season table: keep what we had
                    raise RuntimeError(f'only {len(new["teams"])} Big 12 teams found')
                same = prev and {k: v for k, v in prev.items() if k != 'updated'} == new
                new['updated'] = prev['updated'] if same else datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
                out['sources'][key] = new
                print(f'{sport}/{key}: {len(new["teams"])} teams' + (' (unchanged)' if same else ' (updated)'))
                missing = sorted(set(BIG12) - set(new['teams']))
                if missing and sport != 'baseball':
                    print(f'  not found: {", ".join(missing)}')
            except Exception as e:  # noqa: BLE001 - one bad source must not stop the rest
                failed += 1
                print(f'{sport}/{key}: FAILED ({e}); keeping the last saved numbers', file=sys.stderr)
                if prev:
                    out['sources'][key] = prev
        if out != old:
            with open(path, 'w') as f:
                json.dump(out, f, indent=1, sort_keys=True)
                f.write('\n')
    return 0 if failed < 9 else 1  # fail the run only if nearly everything broke


if __name__ == '__main__':
    sys.exit(main())
