import numpy as np
import pandas as pd

def scores(d):
    d=d.copy()
    p,f,v=d.SP500,d.FG,d.Velocity
    missing=p*np.nan
    x=d.get('VIX',missing)
    y=d.get('Spread',missing).shift()
    b=d.get('Breadth',missing)
    clip=lambda s:s.clip(0,1)
    stress={
        'Below 200d MA':(clip((1-p/d.MA200)/.15),20),
        'Drawdown from 252d high':(clip((1-p/p.rolling(252).max())/.25),20),
        'Fear level':(clip((45-f)/40),20),
        '5d fear surge':(clip((f.shift(5)-f)/25).where(f.rolling(6).count()==6),10),
        'VIX level':(clip((x-18)/22),15),
        'Spread above 60d low':(clip((y-y.rolling(60).min())/2),15)}
    # A turn persists only while fear keeps easing.
    turn=pd.concat([(d.Turn.shift(i,fill_value=False)&(v.rolling(i+1).max()<0))*(1-i*.2) for i in range(5)],axis=1).max(axis=1)
    turn=turn.where(v<0,0).where(v.notna()&v.shift().notna())
    div=d.Divergence.astype(float).where(f.rolling(21).count()==21)
    recovery={
        'Fear turn':(turn,20),
        'Slowing fear':(clip(-d.Acceleration/1.5),10),
        'Price / fear divergence':(div,10),
        'VIX retreat':(clip((1-x/x.rolling(10).max())/.25),15),
        'Credit spread retreat':(clip((y.rolling(10).max()-y)/.5),15),
        'Breadth rebound':(clip((b-b.rolling(10).min())/20)*(b.rolling(10).min()<30),15),
        'Above 10d MA':(clip((p/d.MA10-1)/.02),15)}
    groups={'Capitulation':stress,'Recovery':recovery}
    for name,items in groups.items():
        pts=pd.DataFrame({k:s*w for k,(s,w) in items.items()})
        d[name+'Coverage']=sum(pts[k].notna()*w for k,(_,w) in items.items())
        d[name+'Mask']=sum(pts[k].notna()*(1<<i) for i,k in enumerate(items))
        d[name]=100*pts.sum(axis=1)/d[name+'Coverage'].where(d[name+'Coverage']>=65)
        for k in pts: d[k]=pts[k]
    mask=d.CapitulationMask*128+d.RecoveryMask
    d['Profile']=mask
    g=mask.ne(mask.shift()).cumsum()
    d['Peak']=d.Capitulation.groupby(g).transform(lambda s:s.rolling(10,min_periods=1).max())
    d['Evidence']=np.sqrt(d.Peak*d.Recovery)
    d['Change5']=d.Evidence.groupby(g).diff(5)
    d['Speed']=d.Change5/5
    d['Accel']=d.Speed.groupby(g).diff(5)/5
    return d,groups

def outcomes(d,holdout=True,stress_only=False):
    from engine import study
    start=int(.7*len(d)) if holdout else 0
    ok=(d.Profile==d.Profile.iloc[-1])&d.Evidence.notna()&(np.arange(len(d))>=start)
    if stress_only: ok &= d.SP500<=.95*d.SP500.rolling(252).max()
    bands=pd.cut(d.Evidence,[0,20,40,60,80,100],include_lowest=True,labels=False)
    samples={f'{i*20}–{i*20+20}':bands==i for i in range(5)}
    samples.update({'Extreme fear':d.Streak>0,'Below MA200':d.SP500<d.MA200,'Both conditions':(d.Streak>0)&(d.SP500<d.MA200),'All eligible':ok})
    rows=[]
    for label,m in samples.items():
        e=study(d,ok&m&(np.arange(len(d))<len(d)-60),60)
        idx=d.index.get_indexer(e.Signal)
        loss=np.array([100*(d.SP500.iloc[i:i+41].min()/d.SP500.iloc[i]-1) for i in idx])
        rows.append([label,len(e),round(100*(loss>=-2.00000001).mean(),1) if len(e) else None,
                     round(np.median(loss),2) if len(e) else None,round(e['End return %'].median(),2) if len(e) else None])
    return pd.DataFrame(rows,columns=['Sample','Episodes','Within 2% • 40d (%)','Median downside • 40d (%)','Median return • 60d (%)'])
