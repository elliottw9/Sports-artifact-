"""Provider layer. Every request leaves a receipt, every statistic can carry a class, and a failed provider hands over to the next.

Classes: VERIFIED (published by a named source), CALCULATED (arithmetic on verified inputs), ESTIMATED (a documented model),
INFERRED (indirect evidence, with a confidence), UNKNOWN (no defensible value). Nothing here turns UNKNOWN into a number."""
import json,time,hashlib,datetime,os,urllib.request,urllib.error,re,threading
CLASSES=('VERIFIED','CALCULATED','ESTIMATED','INFERRED','UNKNOWN')
CACHE=os.environ.get('SPORTS_CACHE','../cache'); LOG=os.environ.get('SPORTS_LOG','../logs'); os.makedirs(CACHE,exist_ok=True); os.makedirs(LOG,exist_ok=True)
now=lambda:datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
# seconds to leave between requests; set from each site's own rules
PACE={'www.covers.com':5,'www.nfl.com':5,'official.nba.com':5,'secstatcat.com':10,'ncaa-api.henrygd.me':.36,'nllstatsapp.aordev.com':.5,'www.nll.com':10,'fantasy.premierleague.com':1,'stats.premierlacrosseleague.com':10}
_last,_lock={},threading.Lock()
class ProviderError(Exception): pass
def receipt(**k):
    k={'at':now(),**k}
    with _lock, open(f'{LOG}/receipts.jsonl','a') as f: f.write(json.dumps(k,ensure_ascii=False)+'\n')
    return k
def event(level,msg,**k):
    with _lock, open(f'{LOG}/run.log','a') as f: f.write(f"{now()} {level} {msg} {json.dumps(k,ensure_ascii=False) if k else ''}\n")
def fetch(url,provider,why,kind='json',max_age=6*3600,tries=3,opener=None):
    """GET with pacing, cache and a receipt. Refusals (401, 403, 429) are never retried in another disguise."""
    host=re.sub(r'^https?://([^/]+).*',r'\1',url); key=hashlib.sha1(url.encode()).hexdigest()[:20]; f=f'{CACHE}/{key}'
    import hold; no=opener is None and hold.held(url)
    if no and not os.path.exists(f): receipt(provider=provider,url=url,why=why,status='HELD',error='robots file closes it to Claude'); raise ProviderError(f'{provider}: on hold, its robots file closes it to Claude')
    if opener is None and os.path.exists(f) and (no or time.time()-os.path.getmtime(f)<max_age):
        b=open(f,'rb').read(); receipt(provider=provider,url=url,why=why,status='cache',bytes=len(b),sha256=hashlib.sha256(b).hexdigest()[:16],retrieved=datetime.datetime.fromtimestamp(os.path.getmtime(f),datetime.timezone.utc).isoformat(timespec='seconds'))
        return b if kind=='bytes' else json.loads(b) if kind=='json' else b.decode('utf-8','replace')
    err=None
    for i in range(tries):
        with _lock: w=PACE.get(host,.1)-(time.time()-_last.get(host,0)); _last[host]=time.time()+max(0,w)
        if w>0 and opener is None: time.sleep(w)
        try:
            r=(opener or urllib.request.urlopen)(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (sports-scouting engine; user-directed)'}),timeout=45); b=r.read(); d=b if kind=='bytes' else json.loads(b) if kind=='json' else b.decode('utf-8','replace')
            if opener is None: open(f,'wb').write(b)
            receipt(provider=provider,url=url,why=why,status=getattr(r,'status',200),bytes=len(b),sha256=hashlib.sha256(b).hexdigest()[:16]); return d
        except urllib.error.HTTPError as e:
            err=f'HTTP {e.code}'
            if e.code in(400,401,403,404,410,429): break
        except (ValueError,urllib.error.URLError,TimeoutError,OSError) as e: err=type(e).__name__+': '+str(e)[:80]
        if opener is None: time.sleep(1.5*(i+1))
    receipt(provider=provider,url=url,why=why,status='FAILED',error=err); event('WARN','provider failed',provider=provider,url=url,error=err); raise ProviderError(f'{provider}: {err}')
def stat(value,cls,source,n=None,season=None,at=None,method=None,confidence=None):
    assert cls in CLASSES,cls
    if value is None: cls,source='UNKNOWN',source
    if cls=='INFERRED' and not confidence: raise ValueError('an inferred value needs a confidence')
    if cls in('ESTIMATED','CALCULATED') and not method: raise ValueError(f'a {cls} value needs its method')
    return {k:v for k,v in dict(value=value,cls=cls,source=source,n=n,season=season,at=at or now(),method=method,confidence=confidence).items() if v is not None or k=='value'}
def resolve(what,chain,check=None):
    """Try providers in order. chain: [(provider name, function)]. Returns (data, provider, trail)."""
    trail=[]
    for name,fn in chain:
        try:
            d=fn()
            if d is None or d=={} or d==[]: raise ProviderError('returned nothing')
            bad=check(d) if check else None
            if bad: raise ProviderError('failed check: '+bad)
            trail.append((name,'ok')); event('INFO','resolved',what=what,provider=name,trail=trail); return d,name,trail
        except Exception as e: trail.append((name,f'{type(e).__name__}: {e}'[:160])); event('WARN','trying next provider',what=what,provider=name,error=str(e)[:160])
    event('ERROR','no provider had it',what=what,trail=trail); return None,None,trail
