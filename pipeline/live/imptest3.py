from imptest import *
def proj11(act,Sa):
    """Expected share of a match for each available player: his usual share when he plays, scaled to eleven places."""
    w={p:max(Sa.get(p,.2),.02) for p in act}; 
    for _ in range(12): s=sum(w.values()); w={p:min(v*11/s,1.) for p,v in w.items()}
    return w
def fplq(k0=6):
    import xg; b,T,E,R,M,key=xg.matches(); pos=lambda p:E[p]['element_type'] if p in E else 3; fx=M[['fx','t','xg','date','home','o']].copy(); g=fx.rename(columns={'fx':'gid','t':'off','o':'de','xg':'num'}); g['den']=1.; g['home']=np.where(g.home,1,-1); r=resid(g,.3).set_index(['gid','off']).r; L=R[R.ok].assign(v=lambda z:z.xg+z.xa,s=lambda z:z.mn/90).merge(fx[['fx','t','date']],on=['fx','t']); pm=(L.groupby(L.id.map(pos)).v.sum()/L.groupby(L.id.map(pos)).s.sum()).to_dict(); o=[]
    for t,z in L.sort_values('date').groupby('t'):
        S,N,V={},{},{}; n=0
        for (d,x),q in z.groupby(['date','fx']):
            if n>=5:
                pr=proj11(list(q[q.mn>=45].id),{p:S[p]/N[p] for p in S}); val=lambda p:(V.get(p,0)+k0*pm[pos(p)])/(S.get(p,0)+k0); kk=11/sum(S.values()); f=sum((pr.get(p,0)-S.get(p,0)*kk)*val(p) for p in set(S)|set(pr)); 
                if (x,t) in r.index: o.append((f,r[(x,t)]))
            for a in q.itertuples(): S[a.id]=S.get(a.id,0)+a.s; N[a.id]=N.get(a.id,0)+1; V[a.id]=V.get(a.id,0)+a.v
            n+=1
    o=np.array(o); return reg(o[:,0],o[:,1])
if __name__=='__main__': print('epl',fplq())
