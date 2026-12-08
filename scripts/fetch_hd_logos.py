"""Large team logos for card backgrounds, from ESPN's full-size logo files.

For every school logo in logos/ (not conferences): logos/hd/<name>.png (primary logo) and
logos/secondary/<name>.png (secondary logo), each fit inside 800x800. Re-run any time; existing files are kept
unless REDO=1. Prints the schools it couldn't match.
"""
import io, json, os, re, sys, unicodedata, urllib.request
from PIL import Image

SIZE = 800
CONFS = set('acc american america-east asun atlantic-10 big-12 big-east big-sky big-south big-ten big-west caa conference-usa '
            'fbs-independents fcs-independents horizon ivy-league maac mac meac missouri-valley mountain-west nec ovc pac-12 '
            'patriot-league pioneer sec socon southland summit-league sun-belt swac uac wac wcc'.split())
ALIAS = {'brigham-young': 'byu', 'central-florida': 'ucf', 'texas-christian': 'tcu', 'southern-methodist': 'smu',
         'southern-california': 'usc', 'louisiana-state': 'lsu', 'texas-am': 'texas-a-and-m', 'prairie-view': 'prairie-view-a-and-m',
         'mississippi': 'ole-miss', 'miami-fl': 'miami', 'miami-ohio': 'miami-oh', 'pitt': 'pittsburgh', 'sam-houston-state': 'sam-houston',
         'connecticut': 'uconn', 'massachusetts': 'umass', 'louisiana-monroe': 'ulm', 'ul-monroe': 'ulm', 'cal': 'california',
         'north-carolina-state': 'nc-state', 'app-state': 'appalachian-state', 'long-island-university': 'liu',
         'florida-international': 'fiu', 'hawaii': 'hawaii'}
REDO = os.environ.get('REDO') == '1'

def slug(n):
    n = unicodedata.normalize('NFD', str(n or '').lower().strip())
    n = ''.join(ch for ch in n if unicodedata.category(ch) != 'Mn')
    n = re.sub(r'&', ' and ', n); n = re.sub(r"['’.]", '', n); n = re.sub(r'\bst$', 'state', n)
    return re.sub(r'[^a-z0-9]+', '-', n).strip('-')

def get(url, raw=False):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'SicEm365'}), timeout=120) as r:
        b = r.read()
    return b if raw else json.loads(b)

want = sorted({f.rsplit('.', 1)[0] for f in os.listdir('logos') if f.endswith(('.png', '.svg'))} - CONFS - {'baylor-bu'})
teams = {}
for path in ('football/college-football', 'basketball/mens-college-basketball', 'basketball/womens-college-basketball',
             'baseball/college-baseball'):
    d = get(f'https://site.api.espn.com/apis/site/v2/sports/{path}/teams?limit=2000')
    for t in d['sports'][0]['leagues'][0]['teams']:
        t = t['team']
        for n in (t.get('location'), t.get('shortDisplayName'), t.get('abbreviation'), t.get('nickname')):
            k = ALIAS.get(slug(n), slug(n))
            if k in want and k not in teams and t.get('logos'):
                teams[k] = t['logos']; break

def pick(logos, rel):
    for l in logos:
        if rel in l.get('rel', []): return l['href']
    return None

os.makedirs('logos/hd', exist_ok=True); os.makedirs('logos/secondary', exist_ok=True)
done = {'hd': 0, 'secondary': 0}
for k in want:
    logos = teams.get(k)
    if not logos: continue
    for folder, rels in (('hd', ['primary_logo_on_white_color', 'default']), ('secondary', ['secondary_logo_on_white_color'])):
        out = f'logos/{folder}/{k}.png'
        if os.path.exists(out) and not REDO: continue
        url = next((pick(logos, r) for r in rels if pick(logos, r)), None)
        if not url: continue
        try:
            im = Image.open(io.BytesIO(get(url, raw=True))).convert('RGBA')
            bbox = im.getbbox()
            if bbox: im = im.crop(bbox)            # trim empty margins
            im.thumbnail((SIZE, SIZE), Image.LANCZOS)
            im.save(out, optimize=True)
            done[folder] += 1
        except Exception as e:
            print('failed', k, folder, e)
print('saved', done)
print('no ESPN match:', [k for k in want if k not in teams])
print('no secondary logo:', [k for k in want if k in teams and not os.path.exists(f'logos/secondary/{k}.png')])
