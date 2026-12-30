"""Does knowing who played actually explain results? Walk-forward tests for the injury math. Nothing goes into the desk's numbers unless it passes here."""
import json,sys,pickle,os,numpy as np,pandas as pd
from mathx import Fit
D='../deep/'
def reg(F,r,w=None):
    F,r=np.asarray(F,float),np.asarray(r,float); w=np.ones(len(F)) if w is None else np.asarray(w,float); b=(w*F*r).sum()/(w*F*F).sum(); e=r-b*F; se=((w*e*e).sum()/(len(F)-1)/(w*F*F).sum())**.5; return dict(slope=round(float(b),3),se=round(float(se),3),t=round(float(b/se),2),n=len(F),sd=round(float(F.std()),3))
def resid(g,cut=.35):
    """Result minus what the matchup model expected from earlier games only."""
    d=np.sort(g.date.unique()); late=d[int(len(d)*cut):]; o=[]; lam=None
    for ch in np.array_split(late,min(10,len(late))):
        a=g[g.date<ch[0]]; b=g[(g.date>=ch[0])&(g.date<=ch[-1])]; F=Fit(a,lam); lam=F.lam
        o+=[(z.gid,z.off,z.de,z.date,z.num/z.den-F.pred(z.off,z.de,z.home),z.den) for z in b.itertuples()]
    return pd.DataFrame(o,columns='gid off de date r w'.split())
GS=lambda b:b.points+.4*b.field_goals_made-.7*b.field_goals_attempted-.4*(b.free_throws_attempted-b.free_throws_made)+.7*b.offensive_rebounds+.3*b.defensive_rebounds+b.steals+.7*b.assists+.7*b.blocks-.4*b.fouls-b.turnovers
def box(k):
    b=pd.read_parquet(D+k+'_box.pq'); b=b[(b.season_type==2)&(b.minutes.fillna(0)>0)].copy()
    for c in b.columns:
        if b[c].dtype==object and c in('points','field_goals_made'): b[c]=pd.to_numeric(b[c],errors='coerce')
    b['gs']=GS(b).fillna(0); b['g']=b.game_id.astype(str); b['t']=b.team_id.astype(int).astype(str); b['p']=b.athlete_id.astype(str); b['s']=b.minutes/b.groupby(['g','t']).minutes.transform('sum')*5; b['date']=b.game_date.astype(str); return b
def project(act,Sa,cap=.8):
    """Share of the game each active player is expected to take: his usual share when he plays, scaled so the five spots are filled, nobody above 80%."""
    w={p:Sa.get(p,.05) for p in act}; f=set()
    for _ in range(8):
        fr=5-cap*len(f); tot=sum(v for p,v in w.items() if p not in f) or 1; n={p:v*fr/tot for p,v in w.items() if p not in f}; h={p for p,v in n.items() if v>cap}
        if not h: break
        f|=h
    return {**{p:cap for p in f},**n}
def change(b,val=None,k0=150):
    """Per team-game, before tip-off: who is active, the minutes they would normally take, and how that lineup differs from the team's season-to-date mix.
    Minutes actually played are not used, because blowouts change them. val None = box-score value so far."""
    o=[]
    for t,z in b.sort_values('date').groupby('t'):
        S,M,Q,N={},{},{},{}; n=0
        for (d,g),x in z.groupby(['date','g']):
            s=dict(zip(x.p,x.s))
            if n>=5:
                pr=project(list(s),{p:S[p]/N[p] for p in S})
                if val is None: tm=sum(Q.values())/max(sum(M.values()),1); v={p:40*((Q[p]+k0*tm)/(M[p]+k0)-tm) for p in M}; f=sum((pr.get(p,0)-S[p]/n)*v[p] for p in M)
                else: f=sum((pr.get(p,0)-S[p]/n)*val.get(p,-1.) for p in M)+sum(q*val.get(p,-1.) for p,q in pr.items() if p not in M)
                o.append((g,t,f,sum(S[p]/n for p in M if p not in s)))
            for r in x.itertuples(): S[r.p]=S.get(r.p,0)+r.s; N[r.p]=N.get(r.p,0)+1; M[r.p]=M.get(r.p,0)+r.minutes; Q[r.p]=Q.get(r.p,0)+r.gs
            n+=1
    return pd.DataFrame(o,columns=['gid','t','f','out'])
def hoops(k):
    G=pickle.load(open(f'g_{k}.pkl','rb'))['ort'].copy(); G['gid']=G.gid.astype(str); 
    if k!='nba': T=set(json.load(open(f'd_{k}.json'))['T']); G['off']=G.off.where(G.off.isin(T),'below'); G['de']=G.de.where(G.de.isin(T),'below')
    r=resid(G); b=box(k); f=change(b); m=r.merge(f,left_on=['gid','off'],right_on=['gid','t']); d=r.merge(f,left_on=['gid','de'],right_on=['gid','t']); n=m.merge(d[['gid','t','r']],on=['gid','t'],suffixes=('','_d')); R=dict(offense=reg(m.f,m.r,m.w),defense=reg(d.f,d.r,d.w),net=reg(n.f,n.r-n.r_d))
    return R
if __name__=='__main__':
    for k in sys.argv[1:]: print(k,json.dumps(hoops(k)))
