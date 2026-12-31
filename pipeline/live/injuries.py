"""One availability record per player, from every source that covers the league. Statuses are never guessed:
a player with no record is "not listed", which is not the same as healthy, and Questionable is never turned into Out.
Writes avail.json: {"records":[...], "coverage":{sport:team:[...]}, "sources":[...], "conflicts":n}"""
import json,re,html,subprocess,datetime,os,sys,unicodedata,tempfile
from providers import fetch,ProviderError,event,now
UTC=datetime.timezone.utc; NOW=lambda:datetime.datetime.now(UTC); ET=datetime.timezone(datetime.timedelta(hours=-5))   # winter; report clock times are Eastern
STATUS=('Out','Doubtful','Questionable','Probable','Available','Injured reserve','Suspended','Unknown')
MAP={'out':'Out','doubtful':'Doubtful','questionable':'Questionable','probable':'Probable','available':'Available','active':'Available','day-to-day':'Questionable','day to day':'Questionable','game time decision':'Questionable','injured reserve':'Injured reserve','ir':'Injured reserve','suspension':'Suspended','suspended':'Suspended','out for season':'Out','out indefinitely':'Out','physically unable to perform':'Injured reserve','pup':'Injured reserve','non-football injury':'Injured reserve','reserve':'Injured reserve','late scratch':'Out','upgraded to probable':'Probable','downgraded to out':'Out','upgraded to questionable':'Questionable','downgraded to questionable':'Questionable','downgraded to doubtful':'Doubtful','ineligible':'Out','redshirt':'Out','left squad':'Out','personal':'Out','opt out':'Out'}
def norm(raw):
    r=re.sub(r'\s+',' ',(raw or '').strip().lower())
    if r in MAP: return MAP[r]
    for k in sorted(MAP,key=len,reverse=True):
        if len(k)>3 and r.startswith(k): return MAP[k]
    return 'Unknown'
NM=lambda n:'' if n!=n else re.sub(r'[^a-z]','',re.sub(r'\b(jr|sr|ii|iii|iv|v)\b\.?','',unicodedata.normalize('NFKD',(n or '').translate(str.maketrans({'ß':'ss','ı':'i','ø':'o','Ø':'O','ł':'l','đ':'d'}))).encode('ascii','ignore').decode().lower()))
RANK={'NBA official injury report':3,'NFL.com injury report':3,'NFL report (nflverse file)':3,'Premier League fantasy feed':2,'ESPN':2,'Covers':1}
# how long an unresolved listing (not Out or IR) can stand before it says nothing about the next game, days
LIFE={'nfl':8,'cfb':16,'nba':4,'mbb':6,'nhl':5,'epl':10}
def rec(**k): return dict(dict(pid='',name='',team='',sport='',pos='',status='Unknown',raw='',desc='',practice='',expected='',source='',src_at=None,got_at=now()),**k)
def espn(sport,path):
    d=fetch(f'https://site.api.espn.com/apis/site/v2/sports/{path}/injuries','ESPN',f'{sport} injuries',max_age=900); o=[]
    for t in d.get('injuries',[]):
        for x in t.get('injuries',[]):
            a=x['athlete']; h=next((l['href'] for l in a.get('links',[]) if '/id/' in l['href']),''); i=re.search(r'/id/(\d+)',h); e=x.get('details') or {}
            o.append(rec(pid='espn:'+i.group(1) if i else '',name=a['displayName'],team=str(t['id']),sport=sport,pos=(a.get('position') or {}).get('abbreviation',''),status=norm(x.get('status')),raw=x.get('status') or '',desc=' '.join(v for v in(e.get('side') if e.get('side') not in('Not Specified',None) else '',e.get('type') or '',e.get('detail') if e.get('detail') not in('Not Specified',None) else '') if v).strip(),expected=e.get('returnDate') or '',source='ESPN',src_at=x.get('date'),note=(x.get('shortComment') or '')[:220]))
    return o
def nba_pdf(teams):
    """The league's own report. It covers only teams with a game on the report's dates."""
    # The league's PDFs are named by the quarter hour. Walk back from now to the newest one. The NBA.com page that lists them is closed to Claude and is not read.
    n=datetime.datetime.now(ET); n=n.replace(minute=n.minute//15*15,second=0,microsecond=0); b=None; ts=lambda z:datetime.datetime.strptime(f'{z[0]} {z[1]}:{z[2]} {z[3]}','%Y-%m-%d %I:%M %p').replace(tzinfo=ET)
    for i in range(24):
        w=n-datetime.timedelta(minutes=15*i); z=(w.strftime('%Y-%m-%d'),w.strftime('%I'),w.strftime('%M'),w.strftime('%p')); u=f'https://ak-static.cms.nba.com/referee/injury/Injury-Report_{z[0]}_{z[1]}_{z[2]}{z[3]}.pdf'
        try: b=fetch(u,'NBA official injury report','latest report',kind='bytes',max_age=30*86400,tries=1); break
        except ProviderError: continue
    if b is None: raise ProviderError('no report in the last six hours')
    with tempfile.NamedTemporaryFile(suffix='.pdf') as f: f.write(b); f.flush(); x=subprocess.run(['pdftotext','-layout',f.name,'-'],capture_output=True,text=True).stdout
    return parse_nba(x,teams,ts(z).astimezone(UTC).isoformat(timespec='seconds'))
def parse_nba(x,teams,at):
    o,team,cov,no=[],None,set(),set(); names=sorted(teams,key=len,reverse=True)
    for bl in re.split(r'\n\s*\n',x.replace('\f','\n\n')):
        tm=next((n for n in names if n in bl or n.replace('LA ','Los Angeles ') in bl),None)
        if tm: team=tm
        if 'NOT YET SUBMITTED' in bl.upper():
            if team: no.add(teams[team])
            continue
        m=re.search(r"([A-Z][\w.'’\- ]*?(?: (?:Jr|Sr|II|III|IV)\.?)?, [A-Z][\w.'’\- ]*?)\s{2,}(Out|Doubtful|Questionable|Probable|Available)\b\s*(.*)",bl)
        if not m or not team: continue
        cov.add(teams[team]); l,f=m.group(1).split(', ',1); l=re.sub(r'^.*\s{2,}','',l); r=' '.join(s.strip() for s in bl.replace(m.group(0),'\x00'+m.group(3)).split('\n') if s.strip() and not re.search(r'Injury Report:|Game Date',s)); r=re.sub(r'^.*?\x00','',r) if r.count('\x00') and not r.split('\x00')[0].strip().startswith('Injury') else r.replace('\x00',''); r=re.sub(r'\s+',' ',r).strip(' -')
        pre=bl.split(m.group(0))[0]; p2=re.search(r'(Injury/Illness.*|G League.*|League Suspension.*)$',pre.strip(),re.S)
        if p2 and p2.group(1)[:12] not in r: r=re.sub(r'\s+',' ',p2.group(1)+' '+r)
        sus='Suspension' in r; o.append(rec(name=f'{f.strip()} {l.strip()}',team=teams[team],sport='nba',status='Suspended' if sus and m.group(2)=='Out' else m.group(2),raw=m.group(2),desc=r.replace('Injury/Illness - ','')[:120],source='NBA official injury report',src_at=at,gl='G League' in r))
    return o,cov,no
def nflcom(teams):
    """The clubs' official practice and game-status report, as NFL.com prints it. A blank game status means no designation has been given."""
    t=fetch('https://www.nfl.com/injuries/','NFL.com injury report','this week',kind='text',max_age=1800); return parse_nfl(t,teams)
def parse_nfl(t,teams):
    x=re.sub(r'(?s)<(script|style|svg).*?</\1>','',t); wk=re.search(r'Players - Week (\d+)',x); o,cov=[],set(); C=lambda s:html.unescape(re.sub(r'\s+',' ',re.sub('<[^>]+>',' ',s))).strip()
    for m in re.finditer(r'(?s)d3-o-section-sub-title"><span>([^<]+)</span>.*?<tbody>(.*?)</tbody>',x):
        i=teams.get(C(m.group(1)))
        if not i: event('WARN','NFL.com club name not matched',name=C(m.group(1))); continue
        cov.add(i)
        for r in re.findall(r'(?s)<tr>(.*?)</tr>',m.group(2)):
            c=[C(v) for v in re.findall(r'(?s)<td[^>]*>(.*?)</td>',r)]
            if len(c)<5: continue
            o.append(rec(name=c[0],team=i,sport='nfl',pos=c[1],desc=c[2],practice={'F':'Full','L':'Limited','D':'Did not practice'}.get(c[3][:1],''),status=norm(c[4]) if c[4] else 'Unknown',raw=c[4] or 'no game status given yet',source='NFL.com injury report',week=int(wk.group(1)) if wk else None))
    return o,cov
def fpl(teams):
    d=fetch('https://fantasy.premierleague.com/api/bootstrap-static/','Premier League fantasy feed','player availability',max_age=1800); T={t['id']:t['name'] for t in d['teams']}; o=[]; cov=set(); S={'i':'Out','s':'Suspended','n':'Out','d':None,'a':None,'u':None}
    for e in d['elements']:
        i=teams.get(T[e['team']]); cov.add(i) if i else None
        if not i or e['status'] in('a','u') : continue
        c=e.get('chance_of_playing_next_round'); s=S[e['status']] or ('Doubtful' if c is not None and c<=25 else 'Questionable' if c is not None and c<=50 else 'Probable' if c else 'Unknown'); m=re.search(r'Expected back (\d+ \w+)',e['news'])
        o.append(rec(pid=f"fpl:{e['id']}",name=f"{e['first_name']} {e['second_name']}",web=e['web_name'],team=i,sport='epl',pos={1:'G',2:'D',3:'M',4:'F'}[e['element_type']],status=s,raw=f"{e['news']}"[:140],desc=e['news'].split(' - ')[0][:80],expected=m.group(1) if m else '',source='Premier League fantasy feed',src_at=e.get('news_added')))
    return o,cov
def covers(sport,path,teams):
    """Covers' league page: short names, a status and the day it was given. Used where nothing official exists, and as a second opinion elsewhere."""
    t=fetch(f'https://www.covers.com/sport/{path}/injuries','Covers',f'{sport} injuries',kind='text',max_age=1800); return parse_covers(t,sport,teams)
def parse_covers(t,sport,teams):
    C=lambda s:html.unescape(re.sub(r'\s+',' ',re.sub('<[^>]+>',' ',s))).strip(); o,cov,miss=[],set(),[]
    for b in re.split(r'covers-CoversSeasonInjuries-blockContainer',t)[1:]:
        h=re.search(r'(?s)covers-CoversMatchups-teamName">.*?<a[^>]*>(.*?)<br>\s*<span>(.*?)</span>',b)
        if not h: continue
        nm=C(h.group(1))+' '+C(h.group(2)); i=teams.get(NM(nm)) or teams.get(NM(C(h.group(2)))+'|'+NM(C(h.group(1)))[:4])
        if not i: miss.append(nm); continue
        cov.add(i); rows=re.findall(r'''(?s)<span class=['"]player-link['"]>(.*?)</span>\s*</td>\s*<td>(.*?)</td>\s*<td><b>(.*?)</b><br>\s*\(\s*(.*?)\)</td>.*?injuryCopy">(.*?)</div>''',b)
        rows=rows or re.findall(r'''(?s)<tr>\s*<td>\s*(?:<a[^>]*>)?(.*?)</td>\s*<td>(.*?)</td>\s*<td><b>(.*?)</b><br>\s*\(\s*(.*?)\)</td>.*?injuryCopy">(.*?)</div>''',b)
        for n,p,s,d,note in rows:
            st,_,de=C(s).partition(' - '); n=C(n); dt=None
            m=re.search(r'(\w{3}) (\d+)$',C(d))
            if m:
                y=NOW().year; dt=datetime.datetime.strptime(f'{m.group(1)} {m.group(2)} {y}','%b %d %Y').replace(tzinfo=ET); dt=dt.replace(year=y-1) if dt>NOW()+datetime.timedelta(days=2) else dt; dt=dt.isoformat()
            o.append(rec(name=n,short=1,team=i,sport=sport,pos=C(p),status=norm(st),raw=C(s),desc=de,source='Covers',src_at=dt,note=C(note)[:220],season=bool(re.search('season',st,re.I))))
    return o,cov,miss
def when(v):
    if not v: return None
    try: d=datetime.datetime.fromisoformat(v.replace('Z','+00:00')); return d if d.tzinfo else d.replace(tzinfo=UTC)
    except ValueError: return None
def nick(a,b):
    """Dax Hill and Daxton Hill: same surname, and one first name is the start of the other, three letters or more. Only ever asked inside one team."""
    x,y=a.split(' ',1),b.split(' ',1)
    if len(x)<2 or len(y)<2 or NM(x[1])!=NM(y[1]): return False
    p,q=sorted((NM(x[0]),NM(y[0])),key=len); return len(p)>=3 and p!=q and q.startswith(p)
def merge(R,rosters=None,at=None):
    """Joins the sources player by player, keeps every claim, marks disagreement, and picks the official or the clearly newer one."""
    at=at or NOW(); by={}
    full={}
    for r in R:
        if not r.get('short'): full.setdefault((r['sport'],r['team']),{}).setdefault(NM(r['name']),r['name'])
    for (sp,t),F_ in full.items():   # a nickname in one source and the full name in another are one player when team, position and status all agree and nobody else fits
        for k,n in list(F_.items()):
            c=[m for m in F_.values() if nick(n,m)]
            if len(c)!=1 or len(NM(c[0]))<=len(k): continue
            A_,B_=[[r for r in R if (r['sport'],r['team'])==(sp,t) and not r.get('short') and NM(r['name'])==NM(z)] for z in(n,c[0])]
            if {r['status'] for r in A_}&{r['status'] for r in B_} and {r['pos'] for r in A_ if r['pos']}&{r['pos'] for r in B_ if r['pos']}:
                for r in A_: r['also'],r['name']=r['name'],c[0]
    for r in R:   # an initial and a surname become a full name only when exactly one teammate fits
        if r.get('short'):
            p=r['name'].split(' ',1); ini,last=NM(p[0])[:1],NM(p[-1]); pool={**{NM(n):n for n in (rosters or {}).get((r['sport'],r['team']),[])},**full.get((r['sport'],r['team']),{})}; c={n for k,n in pool.items() if k.startswith(ini) and k.endswith(last)}; c={NM(x):x for x in c}
            if len(c)==1: r['name']=next(iter(c.values()))
            elif len(c)>1: r['ambiguous']=1
            elif rosters and (r['sport'],r['team']) in rosters: r['offroster']=1
        by.setdefault((r['sport'],r['team'],NM(r['name'])),[]).append(r)
    o=[]
    for (sp,t,_),L in by.items():
        L=[r for r in L]
        for r in L:
            w=when(r['src_at']); age=(at-w).total_seconds()/86400 if w else None; r['age_days']=None if age is None else round(age,1); r['stale']=age is not None and r['source']!='Premier League fantasy feed' and ((r['status'] in('Questionable','Doubtful','Probable','Available') and age>LIFE.get(sp,7)) or (r['status']=='Out' and age>60 and not r.get('season') and not (r['expected'] and (when(r['expected']+'T00:00:00+00:00') or at)>=at)))
        live=[r for r in L if not r['stale']]; said=[r for r in live if r['status']!='Unknown'] or live or L
        # newest wins only when it is at least a day newer than the official word; otherwise the official word stands
        best=max(said,key=lambda r:(RANK.get(r['source'],0),when(r['src_at']) or at)); w=when(best['src_at'])
        for r in said:
            u=when(r['src_at'])
            if RANK.get(r['source'],0)>=2 and u and w and (u-w).total_seconds()>86400: best,w=r,u
        x=dict(best); S={r['status'] for r in said if r['status']!='Unknown'}; play={'Out':0,'Injured reserve':0,'Suspended':0,'Doubtful':1,'Questionable':2,'Probable':3,'Available':3}; x['conflict']=len({play[s] for s in S})>1; x['claims']=[dict(source=r['source'],status=r['status'],raw=r['raw'],at=r['src_at'],stale=r['stale']) for r in L]
        for r in L:
            for k in('pid','pos','desc','practice','expected'): x[k]=x[k] or r[k]
        if x['stale']: x['last_status'],x['status']=x['status'],'Unknown'
        x['verified_at']=max(r['got_at'] for r in L)
        for k in('short','web'): x.pop(k,None)
        o.append(x)
    return o
def run(G,ros):
    """G: the games on the slate. ros: roster.json."""
    KM={'football/nfl':'nfl','football/college-football':'cfb','basketball/nba':'nba','basketball/mens-college-basketball':'mbb','hockey/nhl':'nhl','soccer/eng.1':'epl'}; T={}; R=[]; cov={}; log=[]
    TM=json.load(open('teams.json')) if os.path.exists('teams.json') else {}
    for g in G:
        k=KM.get(g['p'])
        if k:
            for s in'ah': T.setdefault(k,{})[re.sub(r'^#\d+ ','',g[s])]=g[s+'i']
    for k,v in TM.items(): T.setdefault(k,{}).update({n:i for n,i in v.items() if n not in T[k]})
    def go(k,src,f):
        try: r=f(); L,c=r[0],r[1]; R.extend(L); nw=max((x['src_at'] for x in L if x['src_at']),default=None); old=bool(nw) and (when(nw) or NOW())<NOW()-datetime.timedelta(21); [cov.setdefault(f'{k}:{t}',[]).append(src) for t in c if not old]; log.append(dict(sport=k,source=src,ok=not old,**({'error':f'newest listing is {str(nw)[:10]}, too old to count as coverage'} if old else {}),records=len(L),teams=len(c),at=now(),newest=max((x['src_at'] for x in L if x['src_at']),default=None),extra=str(r[2:])[:300] if len(r)>2 else '')); 
        except Exception as e: log.append(dict(sport=k,source=src,ok=False,error=f'{type(e).__name__}: {e}'[:160],at=now())); event('ERROR','injury source failed',sport=k,source=src,error=str(e)[:160])
    for k,p in(('nfl','football/nfl'),('nba','basketball/nba'),('nhl','hockey/nhl')):
        def f(k=k,p=p): L=espn(k,p); return L,{x['team'] for x in L}
        go(k,'ESPN',f)
    def cf():
        L=espn('cfb','football/college-football'); ok=[x for x in L if (when(x['src_at']) or NOW()-datetime.timedelta(999))>NOW()-datetime.timedelta(30)]
        if not ok: raise ProviderError(f'{len(L)} records, none newer than 30 days (newest {max((x["src_at"] for x in L),default="none")}); not used')
        return ok,{x['team'] for x in ok}
    go('cfb','ESPN',cf); go('nba','NBA official injury report',lambda:nba_pdf(T['nba']))
    go('nfl','NFL.com injury report',lambda:nflcom({n.split()[-1]:i for n,i in T['nfl'].items()}))
    if T.get('epl'): go('epl','Premier League fantasy feed',lambda:fpl(eplnames(T['epl'])))
    for k,p in(('nfl','football/nfl'),('cfb','football/ncaaf'),('nba','basketball/nba'),('mbb','basketball/ncaab'),('nhl','hockey/nhl')):
        if T.get(k): go(k,'Covers',lambda k=k,p=p:covers(k,p,{**{NM(n):i for n,i in T[k].items()},**{NM(n.split()[-1])+'|'+NM(n)[:4]:i for n,i in T[k].items()}}))
    rs={(k,t):(ros.get(f'{p}:{t}') or {}).get('names') or [] for p,k in KM.items() for t in T.get(k,{}).values()}; rs={k:v for k,v in rs.items() if v}
    M=merge(R,rs); nm={(k,i):n for k,d in T.items() for n,i in d.items()}
    for x in M: x['team_name']=nm.get((x['sport'],x['team']),'')
    return dict(records=M,coverage=cov,sources=log,at=now(),conflicts=sum(x['conflict'] for x in M))
def eplnames(T):
    A={'Man City':'Manchester City','Man Utd':'Manchester United',"Nott'm Forest":'Nottingham Forest','Spurs':'Tottenham Hotspur'}; d=fetch('https://fantasy.premierleague.com/api/bootstrap-static/','Premier League fantasy feed','club names',max_age=1800); o={}
    for t in d['teams']:
        n=NM(A.get(t['name'],t['name'])); c=[i for k,i in T.items() if NM(k).replace('afc','').startswith(n) or n in NM(k)]
        if len(set(c))==1: o[t['name']]=c[0]
        else: event('WARN','club not on the slate or not matched',club=t['name'])
    return o
if __name__=='__main__':
    G=json.load(open('games.json')); ros=json.load(open('roster.json')); A=run(G,ros); json.dump(A,open('avail.json','w'),ensure_ascii=False,indent=0)
    from collections import Counter
    for s in A['sources']: print(s)
    print(len(A['records']),'records',A['conflicts'],'conflicts'); print(Counter((r['sport'],r['status']) for r in A['records'])); print('stale',Counter(r['sport'] for r in A['records'] if r['stale']),'off roster',Counter(r['sport'] for r in A['records'] if r.get('offroster')))
