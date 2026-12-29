import streamlit as st
from plotly.subplots import make_subplots
import plotly.graph_objects as go
from engine import analyze,prepare,online,study,pd,np

st.set_page_config(page_title='Fear Velocity',layout='wide')
@st.cache_data(ttl=3600,show_spinner='Matching daily closes…')
def load():
    return online()

st.sidebar.title('Fear Velocity')
upload=st.sidebar.file_uploader('Optional daily CSV',type='csv')
st.sidebar.caption('Date, SP500, FG • optional VIX, Spread, Breadth')
if st.sidebar.button('Refresh online data'):
    load.clear()
n=st.sidebar.select_slider('Velocity window • sessions',[1,3,5,10,20],value=3)
limit=st.sidebar.slider('Extreme fear • FG at or below',10,40,20)
span=st.sidebar.selectbox('Chart history',[63,126,252,504,2520],index=2)
st.caption('ANUJ.COM   /   MARKET RESEARCH                                      •   S&P 500')
st.title('Fear Velocity')
try:
    raw=pd.read_csv(upload,index_col='Date',parse_dates=True) if upload else load()
    base=prepare(raw)
except Exception as e:
    st.error(f'Data unavailable. Check the source or upload daily data. {e}')
    st.stop()
d,rules=analyze(base,n,limit)
r=d.iloc[-1]
st.caption(f"{'Uploaded CSV' if upload else 'FRED + community Fear & Greed archive'}   ·   Latest paired close {r.name:%d %b %Y}   ·   {len(d):,} sessions   ·   {d.FG.isna().sum()} missing sentiment readings")
if (pd.Timestamp.now(tz='America/New_York').tz_localize(None).normalize()-r.name).days>3 or raw.SP500.last_valid_index()>r.name:
    st.warning('Data may be delayed. Check the paired date before interpreting signals.')
def fmt(x):
    return '—' if pd.isna(x) else f'{x:+.2f}'
def cards(pairs):
    for c,(k,x) in zip(st.columns(len(pairs)),pairs):
        c.metric(k,x,border=True)
cards([('Fear & Greed',f'{r.FG:.1f}'),(f'{n}d fear velocity',fmt(r.Velocity)),('Acceleration',fmt(r.Acceleration)),('S&P vs 200d MA',fmt(100*(r.SP500/r.MA200-1))+'%'),('Evidence points',f'{r.Points} / {r.Available}')])
st.subheader(r.Phase)
st.write(f"Fear is {r.Fear:.1f} out of 100. Positive velocity means fear is rising. Negative acceleration means velocity is falling. Extreme fear streak • {r.Streak} sessions.")
if r.Divergence: st.info('S&P closed below its previous 20-session low while fear stayed below its prior peak.')
if r.FG>limit: st.caption('Outside the selected extreme fear zone. The study below describes past episodes only.')
tab,hist,detail=st.tabs(['Market pulse','Bottom study','Evidence & data'])
with tab:
    z=d.tail(span)
    fig=make_subplots(rows=5,cols=1,shared_xaxes=True,vertical_spacing=.055,row_heights=[.35,.2,.16,.16,.13],subplot_titles=['S&P 500  /  closing price','Fear & Greed  /  lower means more fear','Fear velocity  /  points per session','Acceleration  /  points per session²','Evidence  /  earned and available'])
    for i,k,color in [(1,'SP500','#123d43'),(1,'MA20','#0a9883'),(1,'MA50','#dba449'),(1,'MA200','#9b687b'),(2,'FG','#00796d'),(5,'Available','#bbc8c4'),(5,'Points','#00796d')]:
        fig.add_trace(go.Scatter(x=z.index,y=z[k],name=k,mode='lines',line=dict(color=color,width=2),showlegend=i==1),i,1)
    q=z[z.Divergence]
    fig.add_trace(go.Scatter(x=q.index,y=q.SP500,name='Divergence',mode='markers',marker=dict(color='#d47432',symbol='diamond',size=8)),1,1)
    fig.add_hrect(y0=0,y1=limit,fillcolor='#da6047',opacity=.13,line_width=0,row=2,col=1)
    fig.update_yaxes(range=[0,100],row=2,col=1)
    for i,k in [(3,'Velocity'),(4,'Acceleration')]:
        fig.add_trace(go.Bar(x=z.index,y=z[k],marker_color=np.where(z[k]>0,'#d35c42','#008474'),name=k,showlegend=False),i,1)
    fig.update_layout(height=890,hovermode='x unified',legend=dict(orientation='h',y=1.1),margin=dict(l=5,r=5,t=90,b=15))
    fig.update_annotations(font_size=13,x=0,xanchor='left')
    st.plotly_chart(fig,width='stretch')
    st.dataframe(pd.DataFrame([dict(Window=w,Velocity=r[f'v{w}'],Acceleration=r[f'a{w}']) for w in [1,3,5,10,20]]),hide_index=True)
with hist:
    st.subheader('How much further did prices fall?')
    a,b,c=st.columns(3)
    mode=a.selectbox('During extreme fear',['Slowing velocity','Negative velocity','Turn below zero','Rising but slowing','Any velocity','Divergence'])
    below=b.checkbox('Require close below 200d MA')
    h=c.selectbox('Forward sessions',[30,40,60,120],index=1)
    filters=[d.Acceleration<0,d.Velocity<0,d.Turn,(d.Velocity>0)&(d.Acceleration<0),d.FG.notna(),d.Divergence]
    benchmark=(d.FG<=limit)&((d.SP500<d.MA200) if below else True)
    signal=benchmark&filters[['Slowing velocity','Negative velocity','Turn below zero','Rising but slowing','Any velocity','Divergence'].index(mode)]
    st.write('Latest close meets rule' if signal.iloc[-1] else 'Latest close does not meet rule')
    st.caption(f'The low is the first minimum close from day 0 through day {h}. Day 0 counts. Each sample skips overlapping windows and excludes unfinished ones. A low at the end can precede further losses.')
    e=study(d,signal,h)
    if len(e):
        cards([('Episodes',len(e)),('Median sessions to low',f'{e.Sessions.median():g}'),('Median downside',f"{e['Downside %'].median():.2f}%"),('Worst downside',f"{e['Downside %'].min():.2f}%")])
    if len(e)<20: st.warning('Few complete episodes. Small samples can produce unstable frequencies.')
    rows=[]
    for name,m in [('Selected rule',signal),('Extreme fear alone'+(' below MA' if below else ''),benchmark),('All sessions',d.SP500.notna())]:
        t=study(d,m,h)
        rows.append({'Sample':name,'Count':len(t),**{f'Low by day {j}':f'{(t.Sessions<=j).mean():.0%}' if len(t) else '—' for j in [5,10,20]},'Median end return %':t['End return %'].median()})
    st.dataframe(pd.DataFrame(rows),hide_index=True)
    st.caption('Each row starts with its first eligible date. Samples differ in timing. Historical frequencies are descriptive and do not estimate today’s probability.')
    st.dataframe(e,hide_index=True)
    st.download_button('Export episodes',e.to_csv(index=False),'episodes.csv')
with detail:
    st.write('Evidence points are a checklist, not calibrated odds. Missing inputs reduce the available total. Breadth requires an upload.')
    st.table([{'Condition':k,'Weight':w,'Latest':'Unavailable' if pd.isna(s.iloc[-1]) else 'Yes' if s.iloc[-1] else 'No'} for k,(s,w) in rules.items()])
    st.write('Fear = 100 − FG. Velocity is the change in fear over the selected window divided by its length. Acceleration applies the same calculation to velocity. Gaps invalidate affected windows.')
    st.caption('Sources • [Fear & Greed archive](https://github.com/whit3rabbit/fear-greed-data) · [S&P](https://fred.stlouisfed.org/series/SP500) · [VIX](https://fred.stlouisfed.org/series/VIXCLS) · [High yield](https://fred.stlouisfed.org/series/BAMLH0A0HYM2)')
    st.download_button('Export paired inputs',base.to_csv(),'inputs.csv')
    st.download_button('Export daily calculations',d.to_csv(),'velocity.csv')
