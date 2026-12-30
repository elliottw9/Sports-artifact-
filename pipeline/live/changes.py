"""What changed since the last posted version: injury listings and forecasts for games in the next three days. Writes h/chg.json.
python3 changes.py <folder of the older version>. Nothing here is a new number: it is the difference between two saved files, and both times are shown.
A name that has left the report is written as "no longer listed". That is not the same as cleared to play."""
import json,math,sys,datetime as dt,glob,os,re
from zoneinfo import ZoneInfo
ET=ZoneInfo('America/New_York'); Phi=lambda x:.5*(1+math.erf(x/2**.5)); OUT=re.compile('^(Out|Inj|Sus)')
def fc(f,a):
    """The same sum the page does: strengths, home edge, rest, then availability."""
    s=lambda n:f['iv']*((n[1][0]-a['b'][1][0])+(n[1][1]-a['b'][1][1])-(n[0][0]-a['b'][0][0])-(n[0][1]-a['b'][0][1])) if f.get('iv') and a else 0
    ij=s(a['n']) if a else 0; mu=f['rh']-f['ra']+f['hf']+(f.get('rs') or 0)+(f.get('wd') or 0)+ij; sd=math.hypot(f['sg'],math.hypot(math.hypot(f['ea'],f['eh']),(f.get('ie') or 0)*ij)); return mu,Phi((mu-f['c'])/sd),Phi((-mu-f['c'])/sd),ij
def players(t): return {re.sub('[^a-z]','',p['n'].lower()):p for p in t['rows'] if not p.get('st')}
def words(o,n):
    if o==n: return None
    if n=='Unknown': return ('On the report, no status given'+('' if o is None else ', was '+o.lower()),1)
    if o=='Unknown': return ('No longer listed' if n is None else n+', had no status before',2 if n and OUT.match(n) else 1)
    if o is None: return ('Now listed '+n.lower(),2 if OUT.match(n) else 1)
    if n is None: return ('No longer listed, was '+o.lower(),1)
    return (f'{n}, was {o.lower()}',2 if OUT.match(n) or OUT.match(o) else 1)
def weight(p): m=re.search(r'(\d+)(?: min|%)',p.get('ro') or ''); return int(m[1]) if m else 0
def diff(og,ol,ng,nl,today,days=3):
    O={g['id']:g for g in og}; end=(dt.date.fromisoformat(today)+dt.timedelta(days)).isoformat(); P=[]; F=[]; seen=set(); G=sorted([g for g in ng if today<=g['d']<=end],key=lambda g:(g['d'],g['m']))
    for g in G:
        i=g['id']; a=(ol['games'].get(i) or {}).get('av'); b=(nl['games'].get(i) or {}).get('av'); st=((nl['games'].get(i) or {}).get('g') or {}).get('s')
        if st in('in','post'): continue
        if a and b:
            for s in(0,1):
                x,y=a['t'][s],b['t'][s]; tm=(g['lg'],g['h'] if s else g['a'])
                if tm in seen: continue
                seen.add(tm)
                lost=set(x['cov'])-set(y['cov'])          # a source that failed this time must not read as a player coming off the report
                X,Y=players(x),players(y)
                for k in X|Y:
                    o,n=X.get(k),Y.get(k)
                    if n is None and (lost or y.get('more')): continue
                    if o is None and x.get('more'): continue
                    w=words(o and o['s'],n and n['s'])
                    if w: q=n or o; P.append([i,s,q['n'],q.get('p') or '',w[0],w[1],q.get('ro') or '',q.get('src') or '',weight(q)])
        o=O.get(i)
        if o and o.get('fx') and g.get('fx'):
            aa=(a or {}).get('adj'); bb=(b or {}).get('adj'); u=fc(o['fx'],aa); v=fc(g['fx'],bb); dp=v[1]-u[1]
            if abs(dp)>=.03: ri=v[3]-u[3]; F.append([i,round(u[1],3),round(v[1],3),round(u[0],2),round(v[0],2),'availability' if abs(ri)>abs((v[0]-u[0])-ri) else 'math' if o['fx'].get('v')!=g['fx'].get('v') else 'results'])
    P.sort(key=lambda r:(-r[5],-r[8])); F.sort(key=lambda r:-abs(r[2]-r[1])); return P,F
def main(old):
    J=lambda p:json.load(open(p)); ol,nl=J(old+'/live.json'),J('live.json'); P,F=diff(J(old+'/games.json'),ol,J('games.json'),nl,dt.datetime.now(ET).date().isoformat())
    json.dump(dict(a=ol['at'],b=nl['at'],p=P[:400],f=F[:120],n=[len(P),len(F)]),open('h/chg.json','w'),ensure_ascii=False,separators=(',',':')); print(len(P),'listing changes',len(F),'forecast moves',P[:3],F[:3])
if __name__=='__main__': main(sys.argv[1] if len(sys.argv)>1 else sorted(d for d in glob.glob('../backup/20*') if os.path.exists(d+'/live.json'))[-1])
