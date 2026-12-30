"""What the missing players change. Not a subtraction of averages: the likely lineup is rebuilt from who is left, the minutes are shared out again,
and the difference between that lineup and the season's usual mix is put through an effect size that was tested on this season's games (imptest*.py -> imp.json).
A league whose test did not pass gets roles and shares only, and its matchup numbers are left alone."""
import json,os,re,pickle,numpy as np,pandas as pd
from injuries import NM
from imptest import box,project
from imptest3 import proj11
OUT={'Out','Injured reserve','Suspended'}; MAY={'Questionable','Doubtful'}
IMP=json.load(open('imp.json')) if os.path.exists('imp.json') else {}
f1=lambda v:f'{v:.1f}'; pc=lambda v:f'{100*v:.0f}%'
class Hoops:
    """Season shares and values for every player, from the box scores."""
    def __init__(s,k):
        b=box(k); s.k=k; s.T={}; last=b.sort_values('date').groupby('p').t.last(); lin={}
        if k=='nba' and os.path.exists('nba_val.json'): lin=json.load(open('nba_val.json'))
        for t,z in b.groupby('t'):
            n=z.g.nunique(); q=z.groupby('p').agg(name=('athlete_display_name','last'),pos=('athlete_position_abbreviation','last'),S=('s','sum'),N=('s','size'),M=('minutes','sum'),Q=('gs','sum'),pts=('points','sum'),ast=('assists','sum'),fga=('field_goals_attempted','sum'),ld=('date','max')); tm=q.Q.sum()/q.M.sum(); q['v']=40*((q.Q+150*tm)/(q.M+150)-tm); q['here']=[last[p]==t for p in q.index]; q['lv']=[lin.get(p) for p in q.index]; q['nm']=q.name.map(NM); recent=sorted(z.date.unique())[-10:]; q['rec']=z[z.date.isin(recent)].groupby('p').s.sum().reindex(q.index).fillna(0); q['mg']=q.M/q.N; s.T[t]=(n,q,q.pts.sum())
    def role(s,t,name):
        if t not in s.T: return None
        n,q,P=s.T[t]; r=q[q.nm==NM(name)]
        if not len(r): return dict(txt='Has not played this season',sh=0.,p=None)
        r=r.iloc[0]; pl=q[q.nm==NM(name)].index[0]; return dict(txt=f'{r.mg:.0f} min, {r.pts/r.N:.1f} pts, {r.ast/r.N:.1f} ast in {int(r.N)} of {n} games; {pc(r.pts/P)} of team points',sh=float(r.S/n),p=pl)
    def lineup(s,t,out):
        """Season mix against the lineup with these players missing. Players not used in the last ten games are treated as out of the rotation."""
        n,q,_=s.T[t]; act=q[q.here&~q.index.isin(out)&(q.rec>0)]; Sa=(q.S/q.N).to_dict(); pr=project(list(act.index),{p:Sa[p]*min(1,q.N[p]/ (0.35*n)) for p in act.index}); ch=[(q.name[p],pr.get(p,0)*48 if s.k=='nba' else pr.get(p,0)*40,q.S[p]/n*(48 if s.k=='nba' else 40)) for p in q.index]; return pr,ch
    def shift(s,t,out,col='v'):
        n,q,_=s.T[t]; pr,ch=s.lineup(t,out); v=q[col].astype(float).fillna(-1. if col=='lv' else 0); return float(sum((pr.get(p,0)-q.S[p]/n)*v[p] for p in q.index)),ch
class Nfl:
    def __init__(s):
        k0,prior=250,-.12; c=['season','season_type','week','game_id','posteam','passer_id','passer','qb_dropback','pass','rush','epa']; P=pd.concat([pd.read_parquet(f'../cov/p{y}.pq',columns=c) for y in(2023,2024,2025)]+[pd.read_parquet('../deep/nfl.pq',columns=c)]); P=P[P.epa.notna()&((P['pass']==1)|(P.rush==1))&(P.season_type=='REG')]; db=P[(P.qb_dropback==1)&P.passer_id.notna()]; L=db.groupby('season').epa.transform('mean'); db=db.assign(x=db.epa-L); h=db.groupby('passer_id').x.agg(['sum','size']); s.S,s.n,s.k0,s.prior=h['sum'],h['size'],k0,prior; y=db.season.max(); cur=db[db.season==y]; s.mix=cur.groupby(['posteam','passer_id']).size(); s.sh=(P[P.season==y].qb_dropback==1).mean(); s.nm=cur.groupby('passer_id').passer.last()
        d=pd.read_parquet('../deep/nfl_depth.pq'); d=d[d.dt==d.dt.max()]; s.at=d.dt.max(); d=d.assign(nm=d.player_name.map(NM),sp=d.pos_grp.astype(str).str.contains('Special').astype(int)); s.d=d; w=pd.read_parquet('../deep/nflp.pq'); w['nm']=w.player_display_name.map(NM); s.w=w; sn=pd.read_parquet('../deep/snaps.pq'); sn['nm']=sn.player.map(NM); s.sn=sn.groupby(['team','nm']).agg(o=('offense_pct','mean'),d=('defense_pct','mean'),g=('week','nunique')); s.nteam=sn.groupby('team').week.nunique()
    def val(s,p): return (s.S.get(p,0)+s.k0*s.prior)/(s.n.get(p,0)+s.k0)
    def role(s,t,name):
        n=NM(name); r=[]; x=s.w[(s.w.nm==n)&(s.w.recent_team==t)]; k=(t,n); d=s.d[(s.d.team==t)&(s.d.nm==n)]
        if len(d): e=d.sort_values(['sp','pos_rank']).iloc[0]; r.append(f"{'starter' if e.pos_rank==1 else 'No. '+str(int(e.pos_rank))} at {e.pos_name.lower()}")
        if k in s.sn.index: z=s.sn.loc[k]; r.append(f"{pc(max(z.o,z.d))} of {'offense' if z.o>=z.d else 'defense'} snaps in {int(z.g)} games")
        if len(x):
            x=x.iloc[0]
            for c,l in(('attempts','passes'),('carries','runs'),('targets','targets')):
                tot=s.w[s.w.recent_team==t][c].sum() if 'recent_team' in s.w else 0
                if tot and x.get(c,0)/tot>=.05: r.append(f'{pc(x[c]/tot)} of team {l}')
        rep=[]
        if len(d): e=d.sort_values(['sp','pos_rank']).iloc[0]; q=s.d[(s.d.team==t)&(s.d.pos_slot==e.pos_slot)&(s.d.pos_grp==e.pos_grp)&(s.d.pos_rank>e.pos_rank)].sort_values('pos_rank'); rep=q.player_name.dropna().tolist()
        return dict(txt=', '.join(r) or 'Not on the depth chart or snap counts',rep=rep,p=d.gsis_id.iloc[0] if len(d) else None)
    def shift(s,t,out):
        """EPA per play change from the quarterback likely to start, against the season's mix of quarterbacks."""
        q=s.d[(s.d.team==t)&(s.d.pos_abb=='QB')].sort_values('pos_rank'); a=[r for r in q.itertuples() if NM(r.player_name) not in out]
        if t not in s.mix.index.get_level_values(0) or not a: return None
        st=a[0]; m=s.mix[t]; av=sum(s.val(p)*n for p,n in m.items())/m.sum(); main=m.idxmax(); return dict(f=float(s.sh*(s.val(st.gsis_id)-av)),name=st.player_name,n=int(s.n.get(st.gsis_id,0)),v=s.val(st.gsis_id),main=s.nm.get(main,''),same=main==st.gsis_id)
class Epl:
    def __init__(s,ids):
        import xg; b,T,E,R,M,key=xg.matches(); s.E=E; k2={}; 
        for t,n in T.items():
            if n in ids: k2[t]=ids[n]
        pos=lambda p:E[p]['element_type'] if p in E else 3; L=R[R.ok].assign(v=lambda z:z.xg+z.xa,s=lambda z:z.mn/90); pm=(L.groupby(L.id.map(pos)).v.sum()/L.groupby(L.id.map(pos)).s.sum()).to_dict(); s.T={}
        s.E={i:dict(element_type=e['element_type']) for i,e in E.items()}
        for t,z in L.groupby('t'):
            if t not in k2: continue
            n=z.fx.nunique(); q=z.groupby('id').agg(S=('s','sum'),N=('s','size'),V=('v','sum'),X=('xg','sum')); q['v']=[(V+6*pm[pos(i)])/(S+6) for i,V,S in zip(q.index,q.V,q.S)]; q['name']=[f"{E[i]['first_name']} {E[i]['second_name']}" for i in q.index]; q['nm']=q.name.map(NM); last=sorted(z.fx.unique())[-6:]; q['rec']=z[z.fx.isin(last)].groupby('id').s.sum().reindex(q.index).fillna(0); s.T[k2[t]]=(n,q,q.X.sum())
    def role(s,t,name):
        if t not in s.T: return None
        n,q,X=s.T[t]; r=q[q.nm==NM(name)]
        if not len(r): return dict(txt='Has not played this season',p=None,sh=0.)
        i=r.index[0]; r=r.iloc[0]; return dict(txt=f'{pc(r.S/n)} of minutes, {pc(r.X/X)} of the club\'s xG, {r.V/max(r.S,.1):.2f} xG+xA per 90',p=i,sh=float(r.S/n))
    def shift(s,t,out):
        """Expected goals change from sharing eleven places among the players left. Players who have not featured in six matches are not brought back."""
        n,q,_=s.T[t]; act=[i for i in q.index if i not in out and q.rec[i]>0]; gk=[i for i in act if s.E[i]['element_type']==1]; of=[i for i in act if i not in gk]; w={i:max(q.rec[i]/6,.02) for i in of}; 
        for _ in range(12): z=sum(w.values()); w={p:min(v*10/z,1.) for p,v in w.items()}
        if gk: w[max(gk,key=lambda i:q.rec[i])]=1.
        k=11/q.S.sum(); return float(sum((w.get(i,0)-q.S[i]*k)*q.v[i] for i in q.index)),[(q.name[i],90*w.get(i,0),90*q.S[i]*k) for i in q.index]
class Nhl:
    def __init__(s):
        sk=pd.read_csv('../deep/mp_skaters.csv',usecols=['name','team','position','situation','games_played','icetime','I_F_points','I_F_xGoals']); s.s=sk[sk.situation=='all']; go=pd.read_csv('../deep/mp_goalies.csv',usecols=['name','team','situation','games_played','icetime','xGoals','goals']); s.g=go[go.situation=='all']; s.gp=s.s.groupby('team').games_played.max(); s.x=s.s.groupby('team').I_F_xGoals.sum()
    def role(s,t,name):
        n=NM(name); a=s.s[(s.s.team==t)&(s.s.name.map(NM)==n)]; g=s.g[(s.g.team==t)&(s.g.name.map(NM)==n)]
        if len(g): r=g.iloc[0]; return dict(txt=f'goalie, {int(r.games_played)} games, {r.xGoals-r.goals:+.1f} goals saved above expected',p=1)
        if len(a): r=a.iloc[0]; return dict(txt=f'{r.icetime/60/r.games_played:.0f} min a night, {int(r.I_F_points)} points in {int(r.games_played)} games, {pc(r.I_F_xGoals/s.x[t])} of team xG',p=1)
        return dict(txt='Has not played for this team this season',p=None)
Phi=lambda z:.5*(1+__import__('math').erf(z/2**.5))
def adjust(R,q,a,h,da,dh):
    """Moves one headline stat. da, dh: (offense change, its error, defense change, its error) for the away and home team, already on the stat's scale."""
    r=R[q]; n=r['n']; i,j=r['ix'][a],r['ix'][h]; b,V=r['b'],r['V']; oa,dH,oh,dA=b[i]-r['mo'],b[n+j]-r['md'],b[j]-r['mo'],b[n+i]-r['md']; hi=r['hi'] or 1
    def one(I,o,d,so,sd): v=float(V[np.ix_(I,I)].sum())+so**2+sd**2+r.get('s2',0); return round(100*Phi(hi*(o+d)/max(v,1e-12)**.5))
    z=lambda v:round(float(v),4); return dict(L=z(r['L']),f=r['f'],l=r['l'],hi=r['hi'],b=[[z(oa),z(dH),one([i,n+j],oa,dH,0,0)],[z(oh),z(dA),one([j,n+i],oh,dA,0,0)]],n=[[z(oa+da[0]),z(dH+dh[2]),one([i,n+j],oa+da[0],dH+dh[2],da[1],dh[3])],[z(oh+dh[0]),z(dA+da[2]),one([j,n+i],oh+dh[0],dA+da[2],dh[1],da[3])]])
HOW={'nba':'Minutes are shared out again among the players left. Tested on 556 team games this season: lineups the method rated lower did score less and allow more. A team can look better without a listed player when better teammates take his minutes, or when they missed time earlier in the season.','nfl':'The quarterback expected to start moves the number most. Every other regular ruled out costs about two thirds of a point. Players already on injured reserve are in the team\'s results. Tested on 2,200 games since 2019.','epl':'Places are shared out again among the players left, and the change in expected goals and assists moves the attack. Tested on 1,330 team matches over three seasons. The defense is left alone.','mbb':'The usual rotation is rebuilt without the missing players and the change moves the forecast. Tested on 13,902 games over three seasons. A regular who sat out the last game counts as missing even when nobody lists him, at a smaller size.','nhl':'Missing skaters and the named starting goalie both move the forecast. Tested on 11,151 games over nine seasons. With only two seasons on file the effects had been too weak to trust.','cfb':'No open source keeps current college football injuries. The report searches for them.'}
