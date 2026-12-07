"""One-off: print what CollegeFootballData offers for Baylor (shapes only, no key printed)."""
import json, os, urllib.request
KEY = os.environ['CFBD_API_KEY']
def get(path):
    req = urllib.request.Request('https://api.collegefootballdata.com' + path, headers={'Authorization': 'Bearer ' + KEY, 'Accept': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read())
    except Exception as e: return {'error': str(e)}
def show(title, data, n=3):
    print('\n=== ' + title)
    if isinstance(data, list):
        print(f'{len(data)} rows'); [print(json.dumps(x)[:600]) for x in data[:n]]
    else: print(json.dumps(data)[:800])
show('play stat types', get('/plays/stats/types'), 60)
ps = get('/plays/stats?year=2026&team=Baylor&week=1')
show('plays/stats week 1 (sample)', ps, 4)
if isinstance(ps, list):
    from collections import Counter
    print('statType counts:', Counter(x.get('statType') for x in ps).most_common())
show('season player stats receiving', [x for x in (get('/stats/player/season?year=2026&team=Baylor&category=receiving') or []) if 'Brown' in str(x)], 10)
show('player usage', get('/player/usage?year=2026&team=Baylor'), 2)
show('player PPA season', get('/ppa/players/season?year=2026&team=Baylor'), 2)
show('coaches Traylor', get('/coaches?firstName=Jeff&lastName=Traylor'), 1)
show('portal', get('/player/portal?year=2027'), 2)
show('returning production', get('/player/returning?year=2026&team=Baylor'), 1)
show('advanced game stats categories', get('/stats/season/advanced?year=2026&team=Baylor'), 1)
