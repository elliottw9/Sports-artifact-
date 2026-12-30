"""Team codes: ESPN ids to the code each league's data uses."""
import json,re
from injuries import eplnames
KM={'football/nfl':'nfl','football/college-football':'cfb','basketball/nba':'nba','basketball/mens-college-basketball':'mbb','basketball/womens-college-basketball':'wbb','hockey/nhl':'nhl','soccer/eng.1':'epl','soccer/esp.1':'esp','soccer/ger.1':'ger','soccer/ita.1':'ita','soccer/fra.1':'fra','lacrosse/nll':'nll','hockey/pwhl':'pwhl','hockey/mens-college-hockey':'chm','hockey/womens-college-hockey':'chw'}
NF={v:k for k,v in {'ARI': '22', 'ATL': '1', 'BAL': '33', 'BUF': '2', 'CAR': '29', 'CHI': '3', 'CIN': '4', 'CLE': '5', 'DAL': '6', 'DEN': '7', 'DET': '8', 'GB': '9', 'HOU': '34', 'IND': '11', 'JAX': '30', 'KC': '12', 'LV': '13', 'LAC': '24', 'LA': '14', 'MIA': '15', 'MIN': '16', 'NE': '17', 'NO': '18', 'NYG': '19', 'NYJ': '20', 'PHI': '21', 'PIT': '23', 'SF': '25', 'SEA': '26', 'TB': '27', 'TEN': '10', 'WAS': '28'}.items()}
NH={v:k for k,v in {'ANA': '25', 'BOS': '1', 'BUF': '2', 'CGY': '3', 'CAR': '7', 'CHI': '4', 'COL': '17', 'CBJ': '29', 'DAL': '9', 'DET': '5', 'EDM': '6', 'FLA': '26', 'LAK': '8', 'MIN': '30', 'MTL': '10', 'NSH': '27', 'NJD': '11', 'NYI': '12', 'NYR': '13', 'OTT': '14', 'PHI': '15', 'PIT': '16', 'SJS': '18', 'SEA': '124292', 'STL': '19', 'TBL': '20', 'TOR': '21', 'UTA': '129764', 'VAN': '22', 'VGK': '37', 'WSH': '23', 'WPG': '28'}.items()}
cl=lambda n:re.sub(r'^#\d+ ','',n)
def codes(G):
    NI=json.load(open('nll_ids.json')); o={}
    for g in G:
        k=KM.get(g['p'])
        if k: m=(lambda i:NF[i]) if k=='nfl' else (lambda i:NH[i]) if k=='nhl' else (lambda i:i); o[g['id']]=(k,str(NI.get(cl(g['a']))),str(NI.get(cl(g['h'])))) if k=='nll' else (k,m(g['ai']),m(g['hi']))
    return o
def eplids(G): return eplnames({cl(g[s]):g[s+'i'] for g in G if g['p']=='soccer/eng.1' for s in 'ah'})
def clean(v):
    if isinstance(v,dict): return {k:clean(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)): return [clean(x) for x in v]
    if hasattr(v,'item'): v=v.item()
    return '-' if isinstance(v,float) and v!=v or v=='nan' else v
