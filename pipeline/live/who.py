"""Points each missing player is worth in one game. The usual rotation is rebuilt without him, his time is shared out among the rest, and the change is put through an effect size
fitted on several seasons (../f3/combined.py -> fc3.json 'missing'). Needs only who.json when it runs.
python3 who.py    writes who.json from this season's box scores"""
import json,os,re
D_=os.path.dirname(os.path.abspath(__file__)); _W=None
from injuries import NM
CFG=dict(nba=(.2,150,40,.8),mbb=(.2,150,40,.8),wbb=(.2,150,40,.8),nhl=(.15,300,60,.8)); LAST=dict(mbb=.446,wbb=.473)      # effect of a regular who sat out the last game, used only where nobody lists him: t 7.0 and 6.4 in 11,000 games each
def W():
    global _W
    if _W is None: _W=json.load(open(os.path.join(D_,'who.json')))
    return _W
def project(act,Sa,cap=.8):
    w={p:Sa.get(p,.05) for p in act}; f=set()
    for _ in range(8):
        fr=5-cap*len(f); tot=sum(v for p,v in w.items() if p not in f) or 1; n={p:v*fr/tot for p,v in w.items() if p not in f}; h={p for p,v in n.items() if v>cap}
        if not h: break
        f|=h
    return {**{p:cap for p in f},**n}
def shift(P,out):
    """P: {key:[name, share of season, share when he plays, value, in rotation]}"""
    act=[p for p,v in P.items() if v[4] and p not in out and v[1]>=.05]
    if len(act)<5: return 0.
    pr=project(act,{p:P[p][2] for p in act}); return sum((pr.get(p,0)-v[1])*v[3] for p,v in P.items())
def team(k,t,rows):
    """rows: [(name,status,position,share)] from the reports. Returns points now, points if the doubtful ones sit too, and a line for each reason."""
    w=W().get(k,{}).get(t); OUT={'Out','Injured reserve','Suspended'}; MAY={'Questionable','Doubtful'}; b=W()['fit'].get(k)
    if not w or not b: return None
    P=w['P']; s=b[0]; ky=lambda n:NM(n); out={ky(r[0]) for r in rows if r[1] in OUT}&set(P); may={ky(r[0]) for r in rows if r[1] in MAY}&set(P); seen={ky(r[0]) for r in rows}; last=set()
    if k in LAST: last={p for p,v in P.items() if v[4] and v[2]>=.2 and v[5] and p not in seen}
    x=lambda o:s*shift(P,o); base=x(set()); a=x(out); L=[]
    for p in out:
        d=a-x(out-{p})
        if abs(d)>=.005: L.append([P[p][0],'listed out',round(d,2)])
    pts=a; 
    if last:
        q=LAST[k]*(shift(P,out|last)-shift(P,out)); pts+=q; one={p:LAST[k]*(shift(P,out|last)-shift(P,(out|last)-{p})) for p in last}; z=sum(one.values()) or 1.
        L+=[[P[p][0],'did not play last game',round(v*q/z,2)] for p,v in one.items() if abs(v)>=.005]
    got=sum(l[2] for l in L); r=round(pts-got,2)
    if abs(r)>=.05: L.append(['Rotation now against the season’s mix','from the box scores',r])
    may_=pts+x(out|may)-a if may else pts; return dict(p=round(pts,3),q=round(may_,3),r=sorted(L,key=lambda l:-abs(l[2])))
def collegeqb(t,day):
    """Only where a named source says the usual quarterback is out. Who started last game was tested as a stand-in and told nothing (t 1.3 in 3,421 games)."""
    w=W().get('cfbqb',{}); n=w.get('news',{}).get('teams',{}).get(t); T=w.get('T',{}).get(t)
    if not n or not T or day>w['news']['through']: return None
    st=n['start']; v=T['V'].get(NM(st),-.12) if st else -.12; d=round(W()['fit']['cfb'][0]*33*(v-T['avg']),2); return dict(p=d,q=d,r=[[n['out'][0],'press report, not confirmed: '+n['why']+(f'. {st} is expected to start' if st else '. No replacement named, so an average backup is used'),d]])
def goalie(t,name):
    g=W().get('goalies',{}); w=g.get('T',{}).get(t); b=W()['fit'].get('nhl')
    if not w or not name or not b: return None
    n=NM(name); import unicodedata; v=unicodedata.normalize('NFKD',name).encode('ascii','ignore').decode().lower().split(); key=v[0][:1]+re.sub('[^a-z]','',''.join(v[1:])) if len(v)>1 else n; val=g['V'].get(key,g['none']); return round(b[1]*28*(val-w),3)
def main():
    import sys,numpy as np,pandas as pd; sys.path.insert(0,'../f3'); from imptest import box
    M=json.load(open('fc3.json')); F={k:m['missing']['slope'] for k,m in M.items() if m.get('missing')}; O=dict(fit=F); F['epl']=[.488]; F['cfb']=[1.0]
    def table(b,k0,scale,name):
        T={}
        for t,z in b.sort_values(['date','g']).groupby('t'):
            G=list(dict.fromkeys(z.g)); n=len(G); ix={g:i for i,g in enumerate(G)}; q=z.groupby('p').agg(S=('s','sum'),N=('s','size'),M=('minutes','sum'),Q=('gs','sum'),l=('g',lambda v:ix[v.iloc[-1]]),nm=(name,'last')); tm=q.Q.sum()/q.M.sum(); v=scale*((q.Q+k0*tm)/(q.M+k0)-tm); P={}
            if n<5: continue
            for p,r in q.iterrows():
                key=NM(r.nm)
                if key in P: key+=str(len(P))
                P[key]=[r.nm,round(r.S/n,4),round(r.S/r.N,4),round(float(v[p]),3),int(n-r.l<=12 and r.N>=2),int(r.l<n-1)]
            T[str(t)]=dict(n=n,P=P)
        return T
    for k in('nba','mbb','wbb'):
        b=box(k); _,k0,sc,_=CFG[k]; last=b.sort_values('date').groupby('p').t.last(); b=b[[last[p]==t for p,t in zip(b.p,b.t)]]; O[k]=table(b,k0,sc,'athlete_display_name')
    d=pd.read_parquet('../logs3/nhl.pq'); d=d[(d.season==d.season.max())&(d.pos!='G')&(d['min']>0)].copy(); d['minutes']=d['min']; d['gs']=.75*d.g+.6*d.a+.075*d.sog+.05*d.blk-.05*d.pim; d['nm']=d.name; d['g']=d.game_id.astype(str); d['p']=d.pid.astype(str); d['t']=d.team; d['date']=d.date.astype(str).str[:10]; d['s']=d.minutes/d.groupby(['g','t']).minutes.transform('sum')*5; last=d.sort_values('date').groupby('p').t.last(); d=d[[last[p]==t for p,t in zip(d.p,d.t)]]; O['nhl']=table(d,300,60,'nm')
    import availnhl as AN; G,_=AN.load(); _,z=AN.goalies(G,now=True); val={q:(z['V'].get(q,0)-.002*1200)/(z['S'].get(q,0)+1200) for q in z['S']}; y=max(a for a,_ in z['mix']); O['goalies']=dict(V={q:round(v,5) for q,v in val.items()},none=-.002,T={t:round(sum(val.get(q,-.002)*n for q,n in m.items())/sum(m.values()),5) for (a,t),m in z['mix'].items() if a==y})
    import cfbqb as CQ; _,(S,N,mix,_p)=CQ.go(250,-.12,0); y=max(a for a,_ in mix); vv=lambda t,p:(S.get((t,p),0)-30)/(N.get((t,p),0)+250); O['cfbqb']=dict(news=json.load(open('/home/claude/work/site/cfbqb_news.json')),T={t:dict(avg=round(sum(vv(t,p)*n for p,n in m.items())/sum(m.values()),4),V={NM(p):round(vv(t,p),4) for p in m}) for (a,t),m in mix.items() if a==y})
    json.dump(O,open('/home/claude/work/site/who.json','w'),ensure_ascii=False,separators=(',',':')); print('who',{k:len(v) for k,v in O.items()},'fit',F)
if __name__=='__main__': main()
