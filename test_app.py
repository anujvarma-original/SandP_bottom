from engine import *
d=pd.DataFrame({'SP500':np.arange(100,200),'FG':np.linspace(99,0,100)},index=pd.bdate_range('2020-01-01',periods=100))
x,_=analyze(d)
assert x.Velocity.iloc[-1]==1 and x.Acceleration.iloc[-1]==0
e=study(x,x.FG.notna(),40)
assert len(e)==2 and e.Sessions.max()==0
d.SP500=300-d.SP500
assert study(d,d.FG.notna(),40).Sessions.min()==40
d.iloc[-2,1]=np.nan
assert pd.isna(analyze(d)[0].Velocity.iloc[-1])
print('Checks passed')
