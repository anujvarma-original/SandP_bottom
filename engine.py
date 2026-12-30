from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import pandas as pd
import numpy as np

def fetch(k):
    import requests
    fg=k=='FG'
    url=('https://raw.githubusercontent.com/whit3rabbit/fear-greed-data/main/fear-greed.csv'
         if fg else 'https://fred.stlouisfed.org/graph/fredgraph.csv?id='+k)
    r=requests.get(url,timeout=20)
    r.raise_for_status()
    d=pd.read_csv(BytesIO(r.content),index_col=0,parse_dates=True)
    return d['Fear Greed' if fg else k].rename(k)

def online():
    with ThreadPoolExecutor(4) as pool:
        jobs={k:pool.submit(fetch,k) for k in ['SP500','FG','VIXCLS','BAMLH0A0HYM2']}
        data=[jobs[k].result() for k in ['SP500','FG']]
        for k in ['VIXCLS','BAMLH0A0HYM2']:
            try: data.append(jobs[k].result())
            except Exception: pass
    return pd.concat(data,axis=1).rename(columns={'VIXCLS':'VIX','BAMLH0A0HYM2':'Spread'})

def prepare(raw):
    d=raw.copy().sort_index()
    d.index=pd.to_datetime(d.index)
    d=d.sort_index().dropna(subset=['SP500']).astype(float)
    if d.index.has_duplicates or d.index.hasnans or len(d)<60 or (d.SP500<=0).any() or not d.FG.dropna().between(0,100).all():
        raise ValueError('Check dates, prices and FG range. Supply at least 60 sessions.')
    if d.FG.count()<30: raise ValueError('Insufficient paired observations')
    d.index.name='Date'
    return d.loc[:d.FG.last_valid_index()].copy()

def analyze(d,n=3,limit=20):
    d=d.copy()
    p=d.SP500
    f=d['Fear']=100-d.FG
    for w in [1,3,5,10,20]:
        v=d[f'v{w}']=f.diff(w).div(w).where(f.rolling(w+1).count()==w+1)
        d[f'a{w}']=v.diff(w)/w
    v=d['Velocity']=d[f'v{n}']
    a=d['Acceleration']=d[f'a{n}']
    for w in [10,20,50,200]: d[f'MA{w}']=p.rolling(w).mean()
    low=d.FG.le(limit)
    d['Streak']=low.groupby((~low).cumsum()).cumsum()
    d['Turn']=(v<0)&(v.shift()>=0)
    d['Divergence']=(p<p.shift().rolling(20).min())&(f<f.shift().rolling(20).max())
    d['Phase']=np.select([v.isna()|a.isna(),low&v.lt(0),low&v.gt(0)&a.lt(0),low,v.gt(0)&a.gt(0),v.gt(0),v.lt(0)],
      ['Insufficient history','Extreme fear easing','Fear rising more slowly','Extreme fear','Fear accelerating','Fear building','Fear easing'],'Steady')
    rules={'Extreme fear':(low.where(f.notna()),15),'Velocity turned negative':(d.Turn.where(v.shift().notna()&v.notna()),20),
           'Negative acceleration':((a<0).where(a.notna()),15),'New 20-session low with lower fear peak':(d.Divergence.where(f.rolling(21).count()==21),15),
           'Reclaimed 10-day average':(((p>d.MA10)&(p.shift()<=d.MA10.shift())).where(d.MA10.shift().notna()),5)}
    for col,label,w in [('VIX','VIX below prior peak',10),('Spread','Spreads off prior peak',10),('Breadth','Breadth recovering',10)]:
        x=d.get(col,p*float('nan'))
        if col=='Spread': x=x.shift(1)
        peak=x.shift().rolling(10).max()
        flag=(x<x.shift())&(x<peak)
        if col=='Breadth': flag=(x>x.shift())&(x.shift().rolling(10).min()<30)
        rules[label]=(flag.where(peak.notna()&x.notna()),w)
    d['Points']=sum(s.eq(True)*w for s,w in rules.values())
    d['Available']=sum(s.notna()*w for s,w in rules.values())
    return d,rules

def study(d,mask,h=40):
    rows=[]
    end=-1
    for i in np.flatnonzero(mask.fillna(False)):
        if i<=end or i+h>=len(d): continue
        path=d.SP500.iloc[i:i+h+1].to_numpy()
        t=int(path.argmin())
        rows.append([d.index[i],t,100*(path[t]/path[0]-1),100*(path[-1]/path[0]-1),d.index[i+t]])
        end=i+h
    return pd.DataFrame(rows,columns=['Signal','Sessions','Downside %','End return %','Low date'])
