"""Per game: who is out for each side, what his job was, who replaces him, how sure the source is, and what that does to the headline matchup number."""
import json,re,datetime
import impact as I,who as Z
from injuries import NM,when
A=json.load(open('avail.json')); PR=json.load(open('playrate.json')); KS={'basketball/nba':'nba','football/nfl':'nfl','hockey/nhl':'nhl','soccer/eng.1':'epl','soccer/esp.1':'esp','soccer/ger.1':'ger','soccer/ita.1':'ita','soccer/fra.1':'fra','football/college-football':'cfb','basketball/mens-college-basketball':'mbb','basketball/womens-college-basketball':'wbb','lacrosse/nll':'nll','hockey/pwhl':'pwhl'}
BY={}
for r in A['records']: BY.setdefault((r['sport'],r['team']),[]).append(r)
OBJ={}
def obj(k,ids=None):
    if k not in OBJ:
        try: OBJ[k]=I.Hoops(k) if k in('nba','mbb') else I.Nfl() if k=='nfl' else I.Nhl() if k=='nhl' else I.Epl(ids) if k=='epl' else None
        except Exception as e: print('no role data for',k,type(e).__name__,e); OBJ[k]=None
    return OBJ[k]
ORD={'Out':0,'Injured reserve':1,'Suspended':1,'Doubtful':2,'Questionable':3,'Unknown':4,'Probable':5,'Available':6}
def side(k,tid,code,o):
    """Rows for one team, most important first."""
    L=BY.get((k,tid),[]); gone={NM(r['name']) for r in L if r['status'] in I.OUT}; cov=A['coverage'].get(f'{k}:{tid}',[]); rows=[]; out=set(); may=set()
    for r in L:
        if r['status']=='Available' and not r['conflict']: continue
        if r['status']=='Unknown' and r.get('practice') in('Full','') and not r['stale']: continue
        if r.get('gl'): continue   # on assignment with the minor-league club, not hurt; the lineup math already treats him as out of the rotation
        ro=o.role(code,r['name']) if o else None; p=(ro or {}).get('p')
        if r['status'] in I.OUT: out.add(NM(r['name']) if k=='nfl' else p)
        elif r['status'] in I.MAY: may.add(NM(r['name']) if k=='nfl' else p)
        cf='; '.join(f"{c['source']}: {c['status'] if c['status']!='Unknown' else c['raw']}{' (old)' if c['stale'] else ''}" for c in r['claims']) if r['conflict'] else ''
        rows.append((ORD[r['status']],-(ro or {}).get('sh',0),dict(n=r['name'],p=r['pos'],s=r['status'],raw=r['raw'],d=r['desc'],pr=r['practice'],e=r['expected'],src=r['source'],at=r['src_at'],v=r['verified_at'],st=int(r['stale']),ls=r.get('last_status',''),cf=cf,ro=(ro or {}).get('txt',''),rp=next((n for n in (ro or {}).get('rep') or [] if NM(n) not in gone),''))))
    rows.sort(key=lambda z:(z[0],z[1])); return dict(cov=cov,rows=[z[2] for z in rows][:26],more=max(0,len(rows)-26)),out-{None},may-{None}
def points(k,ts,S,o,g):
    """Points each side gains or loses from who is missing, with a line for each reason. None where nothing is known."""
    w=[]
    for t,s in zip(ts,S):
        R=[(r['n'],r['s'],r['p'],r.get('ro','')) for r in s[0]['rows'] if not r.get('st')]; x=None
        try:
            if k in('nba','mbb','wbb','nhl'): x=Z.team(k,str(t),R)
            elif k=='cfb': x=Z.collegeqb(str(t),g['d'])
            elif k=='nfl' and o:
                b=Z.W()['fit']['nfl']; z=o.shift(t,s[1]); L=[]; p=0.
                if z:
                    p=b[0]*60*z['f']
                    if abs(p)>=.05: L.append([z['name'],'expected to start at quarterback'+('' if z['same'] else f", {z['main']} has thrown most"),round(p,2)])
                q=p; done=set()
                for n,st,ps,ro in R:
                    if ps=='QB' or st not in('Out','Doubtful','Questionable'): continue
                    key=(t,I.NM(n))
                    if key not in o.sn.index:      # the snap counts may carry the full first name: used only when one teammate fits
                        fi,la=(n.split(' ',1)+[''])[:2]; fi,la=I.NM(fi),I.NM(la); c=[x for u,x in o.sn.index if u==t and la and x.endswith(la) and len(fi)>=3 and x[:-len(la)].startswith(fi)]
                        if len(c)!=1: continue
                        key=(t,c[0])
                    if key in done: continue
                    done.add(key)
                    v=o.sn.loc[key]; sh=float(max(v.o,v.d)); sh=sh/100 if sh>1.5 else sh
                    if sh<.35: continue
                    d=b[1]*sh; q+=d
                    if st!='Questionable': p+=d; L.append([n,f'{st.lower()}, plays {100*sh:.0f}% of snaps',round(d,2)])
                x=dict(p=round(p,3),q=round(q,3),r=sorted(L,key=lambda l:-abs(l[2])))
            elif k=='epl' and o:
                b=Z.W()['fit']['epl'][0]; now=b*o.shift(t,s[1])[0]; base=b*o.shift(t,set())[0]; L=[]; T_=o.T[t][1]
                for i in s[1]:
                    d=now-b*o.shift(t,s[1]-{i})[0]
                    if abs(d)>=.005: L.append([T_.name.get(i,'A listed player'),'listed out',round(d,2)])
                r=round(now-sum(l[2] for l in L),2)
                if abs(r)>=.01: L.append(['Players used now against the season’s mix','from the match records',r])
                x=dict(p=round(now,3),q=round(b*o.shift(t,s[1]|s[2])[0],3),r=sorted(L,key=lambda l:-abs(l[2])))
        except Exception as e: print('missing-player points left out',k,t,repr(e)[:100]); x=None
        w.append(x)
    return w if any(w) else None
def net(k,ts,av,gk):
    """Adds the named starting goalies. An unnamed goalie moves nothing."""
    if k!='nhl' or not av.get('who') or not gk: return
    for i,(t,g) in enumerate(zip(ts,gk)):
        if not g or not av['who'][i]: continue
        d=Z.goalie(t,g[0]); av['who'][i]['gk']=[g[0],g[1] or 'listed']
        if d is None: continue
        av['who'][i]['p']=round(av['who'][i]['p']+d,3); av['who'][i]['q']=round(av['who'][i]['q']+d,3); av['who'][i]['r'].append([g[0],f'in goal, {(g[1] or "listed").lower()}, against the club’s usual mix',round(d,2)])
STAT=dict(nba='ort',nfl='epa',epl='xg')
def build(g,k,a,h,R,ids=None):
    sp=KS.get(g['p']); av=dict(at=A['at'],how=I.HOW.get(k,{'wbb':'No open file lists women\'s college injuries. A regular who sat out the last game counts as missing, tested on 10,825 games. The power conferences publish official reports for conference games, linked on those games.','cfb':'No current open file covers college football. The conference reports stop at conference games, so bowl news has to come from the press.'}.get(k,'No open source lists injuries for this league. The report searches for them.')),err=[f"{s['source']}: {s['error']}" for s in A['sources'] if s['sport']==sp and not s['ok']],t=[],rate={q:v for q,v in PR.get(k,{}).items() if v[1]>=20 and q in('Questionable','Doubtful','Probable','Out')})
    o=obj(k,ids) if (sp,g['ai']) in BY or (sp,g['hi']) in BY else None; S=[side(sp,g[s+'i'],c,o) for s,c in(('a',a),('h',h))]; av['t']=[s[0] for s in S]; av['who']=points(k,(a,h),S,o,g); q=STAT.get(k)
    if not q or not o or q not in R or a not in R[q]['ix'] or h not in R[q]['ix'] or not all(s[0]['cov'] for s in S): return av
    M=I.IMP[k]
    def d(c,out):
        if k=='nfl':
            z=o.shift(c,out)
            if not z: return None
            t=f"{z['name']} is first on the depth chart among quarterbacks not listed as out"+('' if z['same'] else f". {z['main']} has thrown most this season")+f". {z['n']} dropbacks since 2023, {z['v']:+.3f} EPA each after shrinking.".replace('-','−'); return (z['f']*M['o'],abs(z['f'])*M['ose'],0,0),t
        f,ch=o.shift(c,out); up=sorted((x for x in ch if x[1]-x[2]>=(1.5 if k=='nba' else 6)),key=lambda x:x[2]-x[1])[:4]; dn=sorted((x for x in ch if x[2]-x[1]>=(1.5 if k=='nba' else 6)),key=lambda x:x[1]-x[2])[:5]; m=lambda L:', '.join(f'{x[0]} {x[2]:.0f} to {x[1]:.0f}' for x in L); t=(f'Fewer minutes than the season so far: {m(dn)}. ' if dn else 'Close to the lineup used all season. ')+(f'More: {m(up)}.' if up else ''); return ((M['o']*f,abs(f)*M['ose'],M.get('d',0)*f,abs(f)*M.get('dse',0))),t
    try:
        w=[d(a,S[0][1]),d(h,S[1][1])]
        if None in w: return av
        av['adj']=I.adjust(R,q,a,h,w[0][0],w[1][0]); av['line']=[w[0][1],w[1][1]]
        if S[0][2] or S[1][2]:
            y=[d(a,S[0][1]|S[0][2]),d(h,S[1][1]|S[1][2])]
            if None not in y: av['adj']['q']=I.adjust(R,q,a,h,y[0][0],y[1][0])['n']
    except Exception as e: av['err'].append('The injury math could not be run for this game.'); print('injury math failed',g['id'],type(e).__name__,e)
    return av
