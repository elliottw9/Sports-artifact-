"""Matchup math. For each statistic, one model over every game of the season:
    team-game value = league average + home edge + this offense + that defense + noise
All offenses and defenses are solved together, so schedule strength is handled, and each is pulled toward average by an amount the data
sets (few games, more pull). Offense plus defense is the matchup advantage; the model's own error gives how sure it is.
Tested by predicting later games from earlier ones, against the simpler ways people combine two teams."""
import json,sys,numpy as np,pandas as pd
from math import erf,sqrt
Phi=lambda z:.5*(1+erf(z/sqrt(2)))
def conferences(k):
    """College conference of each team, by ESPN id. Pro leagues have none here: everybody plays everybody."""
    import os
    try:
        if k in('mbb','wbb'): d=pd.read_parquet(f'../hist/{k}_2027',columns=['home_id','away_id','home_conference_id','away_conference_id']); return {str(int(float(a))):str(int(float(b))) for s in('home','away') for a,b in zip(d[s+'_id'],d[s+'_conference_id']) if a==a and b==b and float(b)>0}
        if k=='cfb': d=pd.read_parquet(os.environ.get('SPORTS_DATA','../deep')+'/cfb.pq',columns=['home_team_id','away_team_id','home_team_conference','away_team_conference']).drop_duplicates(); return {str(int(a)):str(b) for s in('home','away') for a,b in zip(d[s+'_team_id'],d[s+'_team_conference']) if a==a and isinstance(b,str)}
    except (OSError,KeyError,ValueError) as e: print('no conference list for',k,repr(e)[:80])
    return None
class Fit:
    """value = average + home edge + offense + defense. Each side is held toward average, or in college toward its conference's level, by amounts the data sets.
    The home edge is fixed first with teams left free: strong college teams host weak ones, and held teams would let that leak into the edge."""
    def __init__(s,g,lam=None,conf=None,edge=None):
        """g: off,de,home(1,0,-1),num,den. lam: offense hold, defense hold, conference spread as a multiple of the spread inside a conference."""
        s.T=sorted(set(g.off)|set(g.de)); ix={t:i for i,t in enumerate(s.T)}; s.ix=ix; n=len(s.T); a=g.off.map(ix).values; b=g.de.map(ix).values+n; w=g.den.values/g.den.mean(); y=(g.num/g.den).values; h=g.home.values.astype(float); p=2*n+2
        X=np.zeros((p,p)); r=np.zeros(p); m=len(y)
        for I,J,v in((a,a,w),(b,b,w),(a,b,w),(b,a,w)): np.add.at(X,(I,J),v)
        for k,c in((2*n,np.ones(m)),(2*n+1,h)):
            for I in(a,b): np.add.at(X[k],I,w*c); np.add.at(X[:,k],I,w*c)
            r[k]=(w*c*y).sum()
        X[2*n,2*n]=w.sum(); X[2*n,2*n+1]=X[2*n+1,2*n]=(w*h).sum(); X[2*n+1,2*n+1]=(w*h*h).sum()+1e-6; np.add.at(r,a,w*y); np.add.at(r,b,w*y); yy=(w*y*y).sum(); s.n=n
        if edge is None and conf and (w*h*h).sum()>0: x0=np.linalg.solve(X+np.diag(np.r_[np.full(2*n,.02),1e-9,0]),r); edge=float(x0[2*n+1])
        if edge is not None: K_=1e4*max((w*h*h).sum(),1.); X[2*n+1,2*n+1]+=K_; r[2*n+1]+=K_*edge; yy+=K_*edge*edge
        grp={}; [grp.setdefault((conf or {}).get(t,f'_{t}'),[]).append(i) for t,i in ix.items()]; grp=[np.array(v) for v in grp.values()]; big=conf and max(map(len,grp))>2
        def prior(l,rho):
            """Precision of one side: independent teams, plus a shared part inside each conference."""
            P=np.eye(n)*l; ld=n*np.log(l)
            if rho>0:
                for v in grp: q=len(v); P[np.ix_(v,v)]-=l*rho/(1+q*rho); ld-=np.log1p(q*rho)
            return P,ld
        def go(lo,ld,rho=0.):
            P=np.zeros((p,p)); P[:n,:n],l1=prior(lo,rho); P[n:2*n,n:2*n],l2=prior(ld,rho); C=np.linalg.cholesky(X+P); z=np.linalg.solve(C,r); q=yy-z@z; s2=q/(m-2)   # restricted likelihood, noise profiled out
            return .5*(m-2)*np.log(s2)+np.log(np.diag(C)).sum()-.5*(l1+l2),s2,P
        if lam is None:
            G=[.7,1.5,3,6,12,25,60,200]; R=[0.] if not big else [0.,.3,1.,3.]; c={(i,j,k):go(i,j,k)[0] for i in(G if not big else G[1::2]+[1e3]) for j in(G if not big else G[1::2]+[1e3]) for k in R}; lam=min(c,key=c.get); best=c[lam]
            for st in(1.6,1.25,1.12):   # the grid is coarse, so walk to the real minimum
                for _ in range(12):
                    N=[(lam[0]*x,lam[1]*y_,lam[2]*z_) for x in(1/st,1,st) for y_ in(1/st,1,st) for z_ in((1/st,1,st) if lam[2]>0 and x==y_==1 else (1,)) if (x,y_,z_)!=(1,1,1) and .15<=lam[0]*x<=1e4 and .15<=lam[1]*y_<=1e4 and lam[2]*z_<50]; v={z:go(*z)[0] for z in N}; z=min(v,key=v.get)
                    if v[z]>=best-1e-4: break
                    lam,best=z,v[z]
            s.gain=2*(go(1e6,1e6)[0]-best)
        lam=tuple(lam)+(0.,)*(3-len(lam)); s.lam=lam; _,s.s2,P=go(*lam); s.V=np.linalg.inv(X+P); s.b=s.V@r; s.V*=s.s2; s.L,s.h=s.b[2*n],s.b[2*n+1]; s.edge=edge
    def pred(s,o,d,home=0): return s.L+s.h*home+(s.b[s.ix[o]] if o in s.ix else 0)+(s.b[s.n+s.ix[d]] if d in s.ix else 0)
    def adv(s,o,d):
        i,j=s.ix[o],s.n+s.ix[d]; v=s.V[i,i]+s.V[j,j]+2*s.V[i,j]; return s.b[i],s.b[j],sqrt(v)
def test(g,cut=.6,conf=None):
    """Walk forward: every game after the cut is predicted only from days before it. Weighted squared error."""
    D=np.sort(g.date.unique()); c=D[int(len(D)*cut)]; lam=Fit(g[g.date<c],conf=conf).lam; E={k:0. for k in('league','offense','mean','add','odds','model')}; W=n=0; cal=[]; late=D[D>=c]; chunks=np.array_split(late,min(10,len(late)))
    for ch in chunks:
        a=g[g.date<ch[0]]; b=g[(g.date>=ch[0])&(g.date<=ch[-1])]; F=Fit(a,lam,conf); L=a.num.sum()/a.den.sum(); o=a.groupby('off')[['num','den']].sum(); d=a.groupby('de')[['num','den']].sum(); O,A=(o.num/o.den),(d.num/d.den); b=b[b.off.isin(O.index)&b.de.isin(A.index)]
        y,w,h=(b.num/b.den).values,b.den.values/g.den.mean(),F.h*b.home.values; x,z=b.off.map(O).values,b.de.map(A).values; lg=lambda p:np.log(np.clip(p,.01,.99)/(1-np.clip(p,.01,.99)))
        for i,j,yy,ww,hh in zip(b.off,b.de,y,w,h):
            if i in F.ix and j in F.ix and i!='below' and j!='below': q1,q2=F.ix[i],F.n+F.ix[j]; v=F.V[q1,q1]+F.V[q2,q2]+2*F.V[q1,q2]+F.s2/max(ww,1e-9); cal.append((Phi((F.b[q1]+F.b[q2])/sqrt(v)),float(yy-hh>F.L)))
        P=dict(league=np.full(len(y),L),offense=x,mean=(x+z)/2,add=x+z-L,model=np.array([F.pred(i,j) for i,j in zip(b.off,b.de)]))
        P['odds']=1/(1+np.exp(-(lg(x)+lg(z)-lg(L)))) if 0<L<1 and a.num.min()>=0 else P['add']
        for k,p in P.items(): E[k]+=(w*(y-p-h)**2).sum()
        W+=w.sum(); n+=len(b)
    global CAL; CAL=cal; return dict(n=n,**{k:round(100*(1-v/E['league']),1) for k,v in E.items() if k!='league'})
def rate(k,g):
    """One rating for each side of each team, on the league's own scale: opponents, home court and, in college, conference level all solved together."""
    c=g.groupby('off').gid.nunique(); ok=set(c[c>=5].index); g=g.copy(); CF=conferences(k)
    if k in('mbb','wbb'): g=g[g.off.isin(ok)&g.de.isin(ok)]
    elif CF: g=g[g.off.isin(ok)|g.de.isin(ok)]; g['off']=g.off.where(g.off.isin(ok),'below'); g['de']=g.de.where(g.de.isin(ok),'below')
    F=Fit(g,conf=CF)
    if k in('mbb','wbb'): F=Fit(g,(.6*F.lam[0],.6*F.lam[1],F.lam[2]),CF)   # a margin between two teams wants a lighter hold than one stat does: chosen on the 2025 and 2026 seasons (pastcheck.py)
    u=[t for t in F.T if t in ok]; o=pd.Series({t:F.b[F.ix[t]] for t in u}); d=pd.Series({t:F.b[F.n+F.ix[t]] for t in u}); L=F.L+o.mean()+d.mean(); rate.fit=F; return L+o-o.mean(),L+d-d.mean()
def build(k):
    """Every paired statistic of one league. A statistic is usable only if it shows real team differences and also predicted later games."""
    import pickle
    G=pickle.load(open(f'g_{k}.pkl','rb')); d=json.load(open(f'd_{k}.json')); T=set(d['T']); M={m[1]:m for m in d['M']}; R={}; pool=k in('mbb','wbb'); CF=conferences(k)
    for q,g in G.items():
        if q not in M or len(g)<30: continue
        g=g.copy()
        if pool: g=g[g.off.isin(T)&g.de.isin(T)]   # games against teams outside Division I are left out: lumping those teams together predicted past seasons worse (pastcheck.py)
        try: x=Fit(g,conf=CF); t=test(g,conf=CF)
        except Exception as e: print('no fit',k,q,type(e).__name__,e); continue
        use=[n for n in x.ix if n in T]; iu=[x.ix[n] for n in use]; mo,md=x.b[iu].mean(),x.b[[x.n+i for i in iu]].mean(); _,_,l,f,hi,_=M[q]
        R[q]=dict(q=q,l=l,f=f,hi=hi,L=x.L+mo+md,h=x.h,mo=mo,md=md,ix=x.ix,b=x.b,V=x.V.astype('float32'),n=x.n,test={a:float(b) for a,b in t.items()},real=x.gain,ok=int(x.gain>4 and t['model']>.5),s2=float(x.s2),cal=[(round(a,3),b) for a,b in CAL])
    return R
def pair(R,a,h):
    """{stat: [average, away offense, home defense, % sure, home offense, away defense, % sure, net, % sure, usable]}. The % is the chance that the team with the ball beats the league average on this stat in one game, checked against later games;
    where neither way is better, it is the chance the number runs higher than average."""
    o={}
    for q,r in R.items():
        if a not in r['ix'] or h not in r['ix']: continue
        n=r['n']; i,j=r['ix'][a],r['ix'][h]; b,V=r['b'],r['V']; oa,dh,oh,da=b[i]-r['mo'],b[n+j]-r['md'],b[j]-r['mo'],b[n+i]-r['md']; s_=r['hi'] or 1
        def sure(I,w,v): w=np.array(w,dtype=float); s=max(float(w@V[np.ix_(I,I)]@w)+r['s2']*len(I)/2,1e-12)**.5; return round(100*Phi(s_*v/s))
        z=lambda v:round(float(v),4); net=(oa+dh)-(oh+da)
        o[q]=[z(r['L']),z(oa),z(dh),sure([i,n+j],[1,1],oa+dh),z(oh),z(da),sure([j,n+i],[1,1],oh+da),z(net),sure([i,n+j,j,n+i],[1,1,-1,-1],net),r['ok']]
    return o
def graded(R,g,t,q):
    """One stat, game by game: what happened against what an average team would do against that same opponent, in that venue."""
    r=R.get(q)
    if not r: return {}
    o={}
    for z in g[(g.off==t)|(g.de==t)].itertuples():
        me=z.off==t; opp=z.de if me else z.off
        if opp not in r['ix']: opp='below' if 'below' in r['ix'] else None
        if opp is None: continue
        i=r['ix'][opp]; e=r['L']+r['h']*z.home+((r['b'][r['n']+i]-r['md']) if me else (r['b'][i]-r['mo'])); o.setdefault(z.gid,[None,None])[0 if me else 1]=(z.num/z.den,e)
    return o
if __name__=='__main__':
    import pickle,time
    A=[]
    for k in sys.argv[1:] or('nfl','cfb','nba','mbb','wbb','nhl','epl','esp','ger','ita','fra','nll','pwhl','chm','chw'):
        t0=time.time()
        try: R=build(k)
        except Exception as e: print('no matchup math for',k,type(e).__name__,e); continue
        CZ=[z for r in R.values() if r['ok'] for z in r.pop('cal')]; [r.pop('cal',None) for r in R.values()]; import collections; BK=collections.defaultdict(lambda:[0,0.,0.]); [BK.__setitem__(int(max(a,1-a)*20),[BK[int(max(a,1-a)*20)][0]+1,BK[int(max(a,1-a)*20)][1]+max(a,1-a),BK[int(max(a,1-a)*20)][2]+(h if a>=.5 else 1-h)]) for a,h in CZ]; json.dump([[round(s/n,3),round(h/n,3),n] for _,(n,s,h) in sorted(BK.items()) if n>=50],open(f'cal_{k}.json','w')); pickle.dump(R,open(f'm_{k}.pkl','wb')); t=[r['test'] for r in R.values()]; A+=t; u=[r for r in R.values() if r['ok']]; c=lambda f:sum(map(f,t)); json.dump(dict(stats=len(t),usable=len(u),beats_raw=c(lambda x:x['model']>x['add']),beats_mean=c(lambda x:x['model']>x['mean']),beats_league=c(lambda x:x['model']>0)),open(f'mt_{k}.json','w')); print(k,round(time.time()-t0),'s stats',len(t),'usable',len(u),'beats raw gaps',c(lambda x:x['model']>x['add']),'plain average',c(lambda x:x['model']>x['mean']),'league average',c(lambda x:x['model']>0),flush=True)
