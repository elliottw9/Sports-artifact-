"""The unattended refresh. Reads injury reports and scoreboards and writes one overlay file that the page lays over its data.
    python3 pipeline/live/refresh.py <folder of the live branch>
It uses only public data feeds: the ESPN public feed, the NBA's official injury report file and the Premier League fantasy feed. The web pages that the full build also reads are left out,
so leagues that only those pages cover keep the listing from the last full build, with its own age. Season statistics are never touched here."""
import sys,os,json,gzip,pickle,datetime as dt
H=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.abspath(sys.argv[1]); os.environ.setdefault('SPORTS_CACHE','/tmp/sports-cache'); os.environ.setdefault('SPORTS_LOG','/tmp/sports-log'); os.chdir(H); sys.path.insert(0,H)
os.makedirs(os.environ['SPORTS_CACHE'],exist_ok=True); W='/tmp/sports-work'; os.makedirs(W,exist_ok=True)
import injuries,changes
from providers import ProviderError,now
from zoneinfo import ZoneInfo
def off(*a,**k): raise ProviderError('a web page, not read by the unattended refresh')
injuries.covers=off; injuries.nflcom=off
S=pickle.loads(gzip.decompress(open('state.pkl.gz','rb').read())); T0=(dt.datetime.now(ZoneInfo('America/New_York')).date()-dt.timedelta(2)).isoformat()
X=json.load(open('slate.json')); ID={i:v['id'] for i,v in X.items()}; FX={i:v['fx'] for i,v in X.items()}; E=os.path.join(OUT,'extra.json')
if os.path.exists(E):
    for g in json.load(open(E)):
        if g['id'] in ID or g['k'] not in('nba','nfl','nhl','epl','mbb','cfb','esp','ger','ita','fra','wbb','chm','chw'): continue
        S['G'].append({q:g[q] for q in('id','p','hi','ai','h','a','d','t','lg')}); S['K'][g['id']]=(g['k'],g['ac'],g['hc']); ID[g['id']]=g['page']; FX[g['id']]=g['fx']
S['G']=[g for g in S['G'] if g['d']>=T0]
if not S['G']: print('no games left on the slate'); json.dump(dict(at=now(),games={}),open(os.path.join(OUT,'big.json'),'w')); sys.exit()
json.dump(S['PR'],open('playrate.json','w')); A=injuries.run(S['G'],S['ros']); ok=[s for s in A['sources'] if s['ok']]
if not ok: raise SystemExit('every injury feed failed, so the last overlay is kept and the page shows its age')
json.dump(A,open('avail.json','w'),ensure_ascii=False)
import availjoin as J; J.OBJ.update(S['O']); import live
from join_codes import clean
B=live.scores(S['G']); [x.pop('l',None) for x in B.values()];   # the feed's betting line is thrown away here
fresh={s['sport'] for s in ok}; games={}; deep={}
nn=lambda v:int(v) if str(v).isdigit() else 'missing'; M='missing'
for g in S['G']:
    i=g['id']; k,a,h=S['K'][i]; o={}; b=B.get(i)
    if b: o['score']=dict(status={'in':'in progress','post':'final'}.get(b['s'],'scheduled'),status_text=b['x'] or M,score=dict(home=nn(b['sc'][1]),away=nn(b['sc'][0]),label='OBSERVED') if b.get('sc') else dict(home=M,away=M,label='UNKNOWN'))
    if k in fresh:
        try: av=J.build(g,k,a,h,S['R'].get(k,{}))
        except Exception as e: print('left out',ID[i],repr(e)[:80]); continue
        deep[i]=av; T=av['t']; f=lambda t:[dict(name=p['n'],position=p.get('p') or M,status=p['s'],reason=p.get('d') or M,role=p.get('ro') or M,source=p['src'],source_time=p.get('at') or M,label='OBSERVED') for p in t['rows'] if not p.get('st')]; cv=[t.get('cov') or [] for t in T]; any_=cv[0] or cv[1]
        o['injuries']=dict(home=f(T[1]),away=f(T[0]),checked=A['at'],sources=dict(home=cv[1],away=cv[0]),label='OBSERVED' if any_ else 'UNKNOWN',note='A player who is not listed is not confirmed healthy.' if any_ else 'No injury report was available for these teams. Nobody here is confirmed healthy.')
        x=FX.get(i)
        if x and (not b or b['s']=='pre'): mu,ph,pa,ij=changes.fc(x,av.get('adj')); o['forecast']=dict(expectedMargin=round(mu,1),winChance=round(ph,3),win_chance_away=round(pa,3),draw_chance=round(max(0,1-ph-pa),3) if x['c'] else 0,injury_change=round(ij,2))
    if o: games[ID[i]]=o
def w(n,o): p=os.path.join(OUT,n); os.makedirs(os.path.dirname(p),exist_ok=True); s=json.dumps(clean(o),ensure_ascii=False,separators=(',',':'),allow_nan=False); open(p,'w').write(s); return len(s)
z=w('big.json',dict(at=A['at'],sources=[{q:s.get(q) for q in('sport','source','ok','records','error')} for s in A['sources']],games=games)); y=w('deep-live.json',dict(at=A['at'],av=deep,g=B))
print('games',len(games),'with injuries',len(deep),'scores',len(B),'bytes',z,y,'failed',[f"{s['sport']} {s['source']}: {s.get('error','')[:60]}" for s in A['sources'] if not s['ok']])
