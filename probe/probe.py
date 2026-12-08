import json, urllib.request
def get(u):
    try:
        return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent':'x'}), timeout=60).read())
    except Exception as e: return {'err': repr(e)}
S='https://site.api.espn.com/apis/site/v2/sports/baseball/college-baseball'
out=[]
for d in ['20230617','20230610','20230623']:
    for extra in ['', '&groups=26']:
        r=get(f'{S}/scoreboard?dates={d}&limit=1000{extra}')
        evs=r.get('events',[])
        out.append(f'{d}{extra}: {len(evs)} events; keys {list(r.keys())[:6]} {r.get("err","")}')
        for e in evs[:6]:
            c=(e.get('competitions') or [{}])[0]
            out.append('   id=%s type=%s notes=%s teams=%s status=%s' % (e.get('id'), (e.get('season') or {}).get('type'),
               [n.get('headline') for n in c.get('notes',[])], [(t['team'].get('id'), t['team'].get('location'), t.get('score')) for t in c.get('competitors',[])],
               c.get('status',{}).get('type',{}).get('completed')))
# TCU team id and schedule types
r=get(f'{S}/teams?limit=1000'); tcu=[t['team'] for t in r['sports'][0]['leagues'][0]['teams'] if t['team'].get('location')=='TCU']
out.append('TCU team: %s' % [(t['id'],t.get('displayName')) for t in tcu])
if tcu:
    for st in ['', '&seasontype=3']:
        s=get(f'{S}/teams/{tcu[0]["id"]}/schedule?season=2023{st}')
        ev=s.get('events',[]); out.append(f'sched{st}: {len(ev)} events, last dates {[e.get("date","")[:10] for e in ev[-4:]]}')
open('probe/out.txt','w').write('\n'.join(out))
