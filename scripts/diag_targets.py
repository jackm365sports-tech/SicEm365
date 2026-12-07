import json, os, urllib.request, urllib.parse
from collections import defaultdict
KEY=os.environ['CFBD_API_KEY']
def cfbd(path, **p):
    r=urllib.request.Request('https://api.collegefootballdata.com'+path+'?'+urllib.parse.urlencode(p),headers={'Authorization':'Bearer '+KEY,'Accept':'application/json'})
    return json.loads(urllib.request.urlopen(r,timeout=60).read())
for pid,y in [('4896389','2026'),('4896389','2024'),('4896389','2023')]:
    rows=cfbd('/plays/stats',year=y,athleteId=pid)
    byplay=defaultdict(set); games=defaultdict(lambda: defaultdict(int))
    for x in rows:
        byplay[x['playId']].add(x['statType']); games[x['gameId']][x['statType']]+=1
    from collections import Counter
    print(pid,y,'combos:',Counter(tuple(sorted(v)) for v in byplay.values()).most_common())
    for g,c in games.items(): print('  game',g,dict(c))
    # team-level: does any Target exist in those games?
    gid=list(games)[0]
    allp=cfbd('/plays/stats',gameId=gid)
    print('  game',gid,'all statTypes:',Counter(x['statType'] for x in allp).most_common())
