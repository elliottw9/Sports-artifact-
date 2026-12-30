"""The light refresh. It re-reads every injury source and the scoreboards, works the injury math again, and writes one small file, live.json, which the page
lays over the season files. Season statistics are not touched and keep showing their own age.
python3 live.py state   after a full build: saves what the light refresh needs (roles, one solved stat per league, rosters)
python3 live.py         the refresh itself; needs only this folder, state.pkl.gz and the network"""
import json,sys,gzip,pickle,os,re,datetime
import injuries
from providers import fetch,event,ProviderError,now
def save():
    import availjoin as A,join_codes as C
    G=json.load(open('games.json')); K=C.codes(G); need={'nba':'ort','nfl':'epa','epl':'xg'}; R={k:{q:pickle.load(open(f'm_{k}.pkl','rb'))[q]} for k,q in need.items()}
    for k in('nba','mbb','nfl','nhl','epl'): A.obj(k,C.eplids(G) if k=='epl' else None)
    S=dict(G=[{q:g[q] for q in('id','p','hi','ai','h','a','d','t','lg')} for g in G if g['deep']],K=K,R=R,O=A.OBJ,ros=json.load(open('roster.json')),PR=A.PR,at=now()); b=gzip.compress(pickle.dumps(S,protocol=5),6); open('state.pkl.gz','wb').write(b); print('state',round(len(b)/1e6,2),'MB',len(S['G']),'games')
def scores(G):
    o={}
    for p,d in sorted({(g['p'],g['d']) for g in G if g['d']<=(datetime.date.today()+datetime.timedelta(2)).isoformat()}):
        if p.startswith('lacrosse') or p.endswith('pwhl'): continue
        gr={'football/college-football':'&groups=90','basketball/mens-college-basketball':'&groups=50','basketball/womens-college-basketball':'&groups=50'}.get(p,'')
        try: b=fetch(f"https://site.api.espn.com/apis/site/v2/sports/{p}/scoreboard?dates={d.replace('-','')}&limit=500{gr}",'ESPN public feed',f'{p} {d}',max_age=240)
        except ProviderError as e: event('WARN','scoreboard missing',sport=p,day=d,error=str(e)); continue
        for x in b.get('events',[]):
            c=x['competitions'][0]; s=c['status']['type']; q={t['homeAway']:t for t in c['competitors']}; od=(c.get('odds') or [None])[0] or {}; r=dict(s=s['state'],x=s.get('shortDetail') or ''); 
            if s['state']!='pre': r['sc']=[q['away'].get('score'),q['home'].get('score')]
            if p.endswith('nhl'): r['gk']=[(lambda z:[z['athlete']['displayName'],(z.get('status') or {}).get('name')] if z else None)((q[w].get('probables') or [None])[0]) for w in('away','home')]
            if od.get('details'): r['l']=f"{od['details']}"+(f", total {od['overUnder']}" if od.get('overUnder') else '')
            o[x['id']]=r
    return o
def run():
    S=pickle.loads(gzip.decompress(open('state.pkl.gz','rb').read())); json.dump(S['PR'],open('playrate.json','w')); A=injuries.run(S['G'],S['ros']); ok=[s for s in A['sources'] if s['ok']]
    if not ok: raise SystemExit('every injury source failed; the last file is left as it is, and the page will show its age')
    json.dump(A,open('avail.json','w'),ensure_ascii=False); import availjoin as J; J.OBJ.update(S['O']); B=scores(S['G']); out={}
    for g in S['G']:
        k,a,h=S['K'][g['id']]; av=J.build(g,k,a,h,S['R'].get(k,{})); J.net(k,(a,h),av,(B.get(g['id']) or {}).get('gk'))
        out[g['id']]=dict(av=av,**({'g':B[g['id']]} if g['id'] in B else {}))
    from join_codes import clean
    s=json.dumps(clean(dict(at=A['at'],built=now(),stats=S['at'],sources=[{q:x.get(q) for q in('sport','source','ok','records','teams','newest','error')} for x in A['sources']],conflicts=A['conflicts'],games=out)),ensure_ascii=False,separators=(',',':'),allow_nan=False); open('live.json','w').write(s); print('live',round(len(s)/1e6,2),'MB',len(out),'games',sum('adj' in v['av'] for v in out.values()),'with injury math',A['conflicts'],'conflicts, failed sources',[f"{x['sport']} {x['source']}" for x in A['sources'] if not x['ok']])
if __name__=='__main__': save() if 'state' in sys.argv else run()
