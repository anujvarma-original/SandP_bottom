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
from dual import scores,outcomes
d,groups=scores(d)
r=d.iloc[-1]
st.caption(f"{'Uploaded CSV' if upload else 'FRED + community Fear & Greed archive'}   ·   Latest paired close {r.name:%d %b %Y}   ·   {len(d):,} sessions   ·   {d.FG.isna().sum()} missing sentiment readings")
delayed = (pd.Timestamp.now(tz='America/New_York').tz_localize(None).normalize()-r.name).days>3 or raw.SP500.last_valid_index()>r.name
if delayed:
    st.warning('Data may be delayed. Check the paired date before interpreting signals.')
def paper_signals(d):
    p=d.SP500
    valid=(d.CapitulationCoverage==100)&(d.RecoveryCoverage>=85)&d.FG.notna()&d.Evidence.notna()
    ready=valid.rolling(10).sum().eq(10)&d.Profile.rolling(10).min().eq(d.Profile.rolling(10).max())
    checks=pd.DataFrame({
        'Recent stress peak ≥ 40':d.Peak>=40,
        'Recovery ≥ 45':d.Recovery>=45,
        'Recovery up ≥ 5 points over 5 sessions':d.Recovery.diff(5)>=5,
        'Close above 10-day average':p>d.MA10,
        'Two closes below 20-day average':(p<d.MA20)&(p.shift()<d.MA20.shift()),
        'Recovery below 35':d.Recovery<35})
    enter=checks.iloc[:,:4].all(axis=1)
    leave=checks.iloc[:,4:].all(axis=1)
    held=False
    log=[]
    for ok,buy,sell in zip(ready,enter,leave):
        before=held
        if not ok: action='WAIT'
        elif held and sell: action,held='SELL',False
        elif not held and buy: action,held='BUY',True
        else: action='HOLD' if held else 'STAY OUT'
        log.append((action,int(before)))
    book=pd.DataFrame(log,index=d.index,columns=['Signal','Invested at close'])
    # At close t execute the instruction generated at t-1.
    pos=book['Invested at close']
    book['Execution']=book.Signal.shift().where(pos.diff().abs().eq(1),'')
    book['Close']=p
    book['Ready']=ready
    return book,checks

def paper_panel(d,stale):
    book,checks=paper_signals(d)
    action='WAIT' if stale else book.Signal.iloc[-1]
    held=bool(book['Invested at close'].iloc[-1])
    explanations={'BUY':'Enter at the next close. All four entry conditions passed.',
        'SELL':'Exit to cash at the next close. Both exit conditions passed.',
        'HOLD':'Remain invested. The two exit conditions have not both occurred.',
        'STAY OUT':'Remain in cash. At least one entry condition is missing.',
        'WAIT':'Data is delayed.' if stale else 'Insufficient comparable inputs. Keep the existing simulated position.'}
    st.subheader('S&P 500 · paper trading')
    st.markdown(f'**{action}**  ·  {explanations[action]}')
    st.caption(f"Model position at {book.index[-1]:%d %b %Y} close · {'Invested' if held else 'Cash'}  |  Experimental rules · No orders placed")
    with st.expander('Signal checklist and historical results',expanded=False):
        st.table(pd.DataFrame({'Rule':['Buy']*4+['Sell']*2,'Condition':checks.columns,
            'Latest':['Paused' if action=='WAIT' else ('Pass' if v else 'Fail') for v in checks.iloc[-1]]}))
        st.caption('Decisions require 10 consecutive rows with consistent inputs, full capitulation coverage and at least 85% recovery coverage. Breadth is optional. WAIT freezes new decisions. A prior order still executes at the next observed close.')
        if not book.Ready.any():
            st.info('No eligible dates. Supply at least 261 sessions with sentiment, VIX and credit spreads.')
            return
        b=book.loc[book.Ready.idxmax():].copy()
        pos=b['Invested at close']
        returns=b.Close.pct_change().fillna(0)
        curve=pd.DataFrame({'Model':((1+returns*pos.shift(fill_value=0))*(1-.0005*pos.diff().abs().fillna(0))).cumprod(),
                            'Buy and hold':b.Close/b.Close.iloc[0]})
        trades=b.loc[b.Execution!='',['Execution','Close']]
        st.write(f"From {b.index[0]:%d %b %Y} · {sum(b.Execution=='SELL')} completed trades · {sum(~b.Ready)} paused sessions")
        st.table(pd.DataFrame({'Cumulative return':(curve.iloc[-1]-1).map('{:.2%}'.format),
            'Worst drawdown':(curve/curve.cummax()-1).min().map('{:.2%}'.format)}))
        st.line_chart(curve*100)
        st.caption('Both start at 100. Model starts in cash and pays 0.05% per switch. Benchmark tracks the index without costs. No dividends, cash interest or taxes. Historical data may be revised. This is an exploratory simulation with no out-of-sample validation.')
        st.dataframe(trades.tail(15).iloc[::-1])
        st.download_button('Export daily signals and results',b.join(curve).to_csv(),'paper-trades.csv')

paper_panel(d,delayed)
def fmt(x):
    return '—' if pd.isna(x) else f'{x:+.2f}'
def cards(pairs):
    for c,(k,x) in zip(st.columns(len(pairs)),pairs):
        c.metric(k,x,border=True)
def val(x):
    return '—' if pd.isna(x) else f'{x:.1f}'
cards([('Capitulation',val(r.Capitulation)),('10d stress peak',val(r.Peak)),('Recovery',val(r.Recovery)),('Evidence / 100',val(r.Evidence)),('5d change',fmt(r.Change5))])
st.caption(f'Coverage  ·  Capitulation {r.CapitulationCoverage}%  /  Recovery {r.RecoveryCoverage}%     •     Research scores, not probabilities')
def current_readings(r, prior):
    bands = [
        ('Capitulation', r.Capitulation, [
            '🟢 Very little current selling pressure', '🟢 Mild selling pressure',
            '🟠 Moderate selling pressure', '🔴 Heavy selling pressure', '🔴 Extreme selling pressure']),
        ('10d stress peak', r.Peak, [
            '🟢 Very little recent stress', '🟢 Mild stress occurred recently',
            '🟠 Moderate stress occurred recently', '🔴 High stress occurred recently', '🔴 Extreme stress occurred recently']),
        ('Recovery', r.Recovery, [
            '🔴 Very little evidence of recovery', '🟠 Limited evidence of recovery',
            '🟡 Some evidence of recovery', '🟢 Strong evidence of recovery', '🟢 Very strong evidence of recovery']),
        ('Evidence / 100', r.Evidence, [
            '🔴 Very little evidence of a market bottom', '🟠 Limited evidence of a market bottom',
            '🟡 Mixed evidence of a market bottom', '🟢 Strong evidence of a market bottom', '🟢 Very strong evidence of a market bottom'])]
    rows = []
    for label, x, labels in bands:
        shown = val(x)
        meaning = '⚪ Insufficient data' if pd.isna(x) else labels[sum(float(shown) > edge for edge in (20,40,60,80))]
        if pd.notna(x):
            if label=='10d stress peak' and pd.notna(r.Capitulation):
                meaning += f'. Current pressure is {x-r.Capitulation:.1f} points below this peak.' if x-r.Capitulation>=.05 else '. Current pressure is at the recent peak.'
            if label=='Recovery':
                names={'Fear turn':'fear started easing','Slowing fear':'fear momentum slowed','Price / fear divergence':'a new price low came with less fear','VIX retreat':'volatility eased','Credit spread retreat':'credit spreads narrowed','Breadth rebound':'more stocks regained their 50-day average','Above 10d MA':'the index closed above its 10-day average'}
                inputs=groups['Recovery']
                active=sorted([k for k in inputs if r[k]>0],key=lambda k:-r[k])
                earned=sum(r[k] for k in active)
                meaning+=f'. The signals earned {earned:.2f} of {int(r.RecoveryCoverage)} available points.'
                if active:
                    meaning+=' The strongest signs were that '+' and '.join(names[k] for k in active[:2])+'.'
                if x<=40:
                    meaning+=' There is little support for a sustained rebound yet.'
            if label=='Evidence / 100':
                meaning+=f'. Stress peaked at {val(r.Peak)} and recovery scored {val(r.Recovery)}.'
                if r.Peak<r.Recovery:
                    meaning+=' The lower stress peak pulls the combined score down.'
                elif r.Peak>r.Recovery:
                    meaning+=' The weaker recovery reading pulls the combined score down.'
                if x<=40:
                    meaning+=' A low score alone does not predict further losses.'
                meaning+=' This is not a probability.'
        rows.append([label, shown, meaning])
    change = fmt(r.Change5)
    if pd.isna(r.Change5):
        meaning = '⚪ No comparable reading five sessions ago'
    elif float(change) < 0:
        meaning = f'↘ Fell from {prior.Evidence:.2f} to {r.Evidence:.2f}. This alone cannot tell us whether prices will fall further.'
    elif float(change) > 0:
        meaning = f'↗ Rose from {prior.Evidence:.2f} to {r.Evidence:.2f}. A higher score alone cannot confirm a bottom.'
    else:
        change, meaning = '0.00', '🟡 Bottom evidence is unchanged'
    rows.append(['5d change', change, meaning])
    table=pd.DataFrame(rows, columns=['Indicator','Reading','Interpretation'])
    table.insert(2,'What it measures',[
        'Selling pressure at the latest close',
        'Highest capitulation score over the last 10 trading sessions, or since coverage changed',
        'Are selling pressures easing and prices rebounding? Available signals are scaled to 100.',
        'Did a sell-off coincide with signs of recovery? The score is the square root of stress peak × recovery.',
        'Change in the evidence score over five trading sessions, in points'])
    return table

st.subheader('Understanding your current readings')
st.table(current_readings(r, d.iloc[-6]))
peak_days=min(10,int(d.Profile.iloc[::-1].eq(r.Profile).cummin().sum()))
if peak_days<10:
    st.caption(f'Only {peak_days} of 10 sessions have comparable coverage since the last reset. The stress peak and evidence score may miss earlier selling pressure.')
with st.expander('Which recovery signals earned points?'):
    st.table(pd.DataFrame([[k,val(r[k]),w if pd.notna(r[k]) else 'Unavailable'] for k,(_,w) in groups['Recovery'].items()],columns=['Signal','Earned','Available']).astype(str))
    st.caption('A dash means the signal was excluded. Zero means data was available but the signal earned no points.')
st.caption('The four scores use descriptive bands ending at 20, 40, 60, 80 and 100. The last row shows the direction of change in evidence points over five trading sessions.')

def market_phase(frame):
    window=frame.tail(6)
    first,last=window.iloc[0],window.iloc[-1]
    def delta(key):
        if len(window)!=6 or window[key+'Mask'].nunique()!=1 or window[key].isna().any():
            return np.nan
        return last[key]-first[key]
    c,h=delta('Capitulation'),delta('Recovery')
    p=100*(last.SP500/first.SP500-1) if len(window)==6 else np.nan
    changes=(c,h,p)
    if pd.isna(last.Change5) or any(pd.isna(x) for x in changes):
        return changes,'⚪ Awaiting comparable data','A phase needs six consecutive closes with the same indicators. Individual changes are shown where available.'
    recent=window.Peak.max()>=40
    if c>=5 and h<=-5 and p<0:
        return changes,'🔴 Bottom not yet established','Selling pressure rose, recovery weakened and the index fell. The market could still be searching for a low.'
    if recent and last.Capitulation<=20 and c<=0 and window.Recovery.tail(3).min()>=60 and p>0 and last.SP500>last.MA10:
        return changes,'🔵 Possible post-bottom recovery','Selling pressure is low, recovery has held up for three closes and the index is above its 10-day average. The low may already be behind us.'
    if recent and c<=-5 and h>=5 and p>0 and last.Recovery>=40:
        return changes,'🟢 Bottom potentially established','Selling pressure eased while recovery and price rose. These moves are consistent with a rebound from a low.'
    if last.Capitulation>=40 and c<=-5 and h>=0:
        return changes,'🟠 Bottom potentially forming','Selling pressure remains elevated but has eased. Recovery has held steady or improved.'
    return changes,'🟡 Mixed or inconclusive','The readings do not clearly distinguish a developing low from a rebound or ordinary trading.'

(c5,h5,p5),phase,reason=market_phase(d)
st.subheader('Market phase')
st.markdown('**'+phase+'**')
st.write(reason)
cards([('Capitulation · 5d',fmt(c5)),('Recovery · 5d',fmt(h5)),('S&P 500 · 5d',fmt(p5)+'%' if pd.notna(p5) else '—')])
st.caption('Score changes are in points. The S&P 500 change is the percentage move between closing prices.')
if pd.notna(r.Change5):
    k5=r.Peak-d.Peak.iloc[-6]
    peak_note='An older stress peak left the 10-session window.' if k5<0 else ('A higher stress peak entered the window.' if k5>0 else 'The stress peak held steady.')
    st.write(f'**What moved the evidence score?** {peak_note} The peak changed by {fmt(k5)} points and recovery by {fmt(h5)} points. Together they moved the score by {fmt(r.Change5)} points.')
else:
    st.caption('A change in available indicators restarts the stress window and pauses the combined five-day comparison.')
with st.expander('How the phase is selected'):
    st.markdown("""
These experimental rules use the first match. They cannot confirm a market low. Changes cover five trading sessions.

- **Bottom not yet established** requires capitulation up at least 5 points, recovery down at least 5 and a lower close than five sessions ago.
- **Possible post-bottom recovery** requires recent stress, capitulation at or below 20 and flat or falling, recovery at least 60 for three closes, and a positive index return with price above the 10-day average.
- **Bottom potentially established** requires recent stress, capitulation down at least 5, recovery up at least 5 to 40 or higher, and a positive index return.
- **Bottom potentially forming** requires capitulation of at least 40 after easing by 5 or more points, with recovery steady or improving.
- Other combinations are mixed. Recent stress means the rolling stress peak reached 40 or more at least once from five sessions ago through today.
""")

with st.expander('How to read these five numbers', expanded=False):
    st.markdown(f'**Capitulation · {val(r.Capitulation)}** — How intense is selling pressure now? Higher scores reflect deeper price declines, more fear, higher volatility or widening credit spreads.')
    st.markdown(f'**10d stress peak · {val(r.Peak)}** — The highest capitulation score over the last 10 trading sessions, including today. The window restarts when indicator coverage changes.')
    st.markdown(f'**Recovery · {val(r.Recovery)}** — How much evidence suggests selling is easing? This combines fear trends, volatility, credit spreads, price recovery and market breadth when available.')
    st.markdown(f'**Evidence / 100 · {val(r.Evidence)}** — The square root of the stress peak times recovery. A high reading requires both recent stress and signs of recovery. It does not estimate the probability of a bottom.')
    change_text='Requires five sessions of history with unchanged indicator coverage.' if pd.isna(r.Change5) else f'Evidence moved from {val(d.Evidence.iloc[-6])} five trading sessions ago to {val(r.Evidence)} now.'
    st.markdown(f'**5d change · {fmt(r.Change5)} points** — {change_text} Positive means evidence strengthened. Negative means it weakened. An old stress peak leaving the window can also lower the score.')
    if pd.notna(r.Evidence):
        st.caption(f'Using rounded inputs, √({val(r.Peak)} × {val(r.Recovery)}) ≈ {val(r.Evidence)}. Calculations use full precision.')
if pd.isna(r.Evidence):
    st.warning('Each score needs at least 65% coverage. Check the breakdown below.')
cards([('Fear & Greed',f'{r.FG:.1f}'),(f'{n}d fear velocity',fmt(r.Velocity)),('Acceleration',fmt(r.Acceleration)),('S&P vs 200d MA',fmt(100*(r.SP500/r.MA200-1))+'%'),('Legacy points',f'{r.Points} / {r.Available}')])
with st.expander(f'How to read {n}d fear velocity'):
    prior=d.FG.iloc[-n-1]
    st.write(f'Average change in fear per trading session = (Fear & Greed {n} sessions ago − latest Fear & Greed) ÷ {n}.')
    if pd.notna(r.Velocity):
        st.write(f'({prior:.3f} − {r.FG:.3f}) ÷ {n} ≈ {r.Velocity:+.2f} points per session.')
    st.caption('Positive means fear rose, negative means it eased. Zero means no net change. Acceleration compares this velocity with the previous equal-length window.')
st.subheader(r.Phase)
st.write(f"Fear is {r.Fear:.1f} out of 100. Positive velocity means fear is rising. Negative acceleration means velocity is falling. Extreme fear streak • {r.Streak} sessions.")
if r.Divergence: st.info('S&P closed below its previous 20-session low while fear stayed below its prior peak.')
if r.FG>limit: st.caption('Outside the selected extreme fear zone. The study below describes past episodes only.')
dual,tab,hist,detail=st.tabs(['Dual scores','Market pulse','Bottom study','Evidence & data'])
with dual:
    cards([('Evidence points / session',fmt(r.Speed)),('Points / session²',fmt(r.Accel))])
    st.line_chart(d[['Capitulation','Recovery','Evidence']].tail(span),color=['#c47722','#009689','#173a54'])
    st.caption('Evidence is the geometric mean of the trailing 10-session capitulation peak and current recovery. Speed averages five sessions. Acceleration compares consecutive five-session speeds. Input changes reset these windows.')
    st.subheader('What contributed today?')
    st.dataframe(pd.DataFrame([[name,k,val(r[k]),w] for name,items in groups.items() for k,(_,w) in items.items()],columns=['Score','Indicator','Earned','Maximum']),hide_index=True)
    st.caption('A dash indicates unavailable data. Each score divides earned points by available weight. Breadth requires a CSV. The fear threshold controls the original study and benchmark. Dual scores use a continuous fear scale.')
    st.subheader('How close was the next low?')
    hold=st.toggle('Use only the final 30% of dates for evaluation',value=True)
    stress_only=st.toggle('Require a drawdown of at least 5% from the 252-session high')
    results=outcomes(d,hold,stress_only)
    if results.iloc[3:5].Episodes.sum()<10: st.warning('Fewer than 10 observations above 60. High scores have too little history to judge reliability.')
    st.dataframe(results,hide_index=True)
    st.caption('Same indicators as today. Each row takes the first eligible close and skips 60 sessions. Rows can overlap. Bands include the upper bound. Within 2% means no close more than 2% below entry through day 40. Returns use day 60. Small samples are unreliable. Fixed rules, no model fitting.')
    st.download_button('Export score study',results.to_csv(index=False),'score-study.csv')
with tab:
    z=d.tail(span)
    fig=make_subplots(rows=5,cols=1,shared_xaxes=True,vertical_spacing=.055,row_heights=[.35,.2,.16,.16,.13],subplot_titles=['S&P 500  /  closing price','Fear & Greed  /  lower means more fear','Fear velocity  /  points per session','Acceleration  /  points per session²','Evidence  /  legacy earned and available'])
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
    active=bool(signal.iloc[-1])
    st.subheader('Estimated remaining downside from current levels')
    st.write(f'Latest paired S&P 500 close • {r.SP500:,.2f} on {r.name:%d %b %Y}')
    if active:
        st.success('Signal active at the latest paired close. Levels below apply historical losses to that close.')
    else:
        st.info('Signal inactive or required data unavailable. Only historical results are shown.')
    st.caption(f'The low is the first minimum close from day 0 through day {h}. Day 0 counts. Each sample skips overlapping windows and excludes unfinished ones. A low at the end can precede further losses.')
    e=study(d,signal,h)
    if len(e):
        cards([('Episodes',len(e)),('Median sessions to low',f'{e.Sessions.median():g}'),('Median downside',f"{e['Downside %'].median():.2f}%"),('Worst downside',f"{e['Downside %'].min():.2f}%")])
        losses=-e['Downside %']
        scenarios=[]
        for label,q in [('Median',.5),('75th percentile loss',.75),('90th percentile loss',.9),('Worst observed',1)]:
            loss=max(0.,float(losses.quantile(q)))
            row={'Historical scenario':label,'Additional downside':f'{-loss:.2f}%' if loss else '0.00%'}
            if active:
                row['Implied S&P 500 low']=f'{r.SP500*(1-loss/100):,.2f}'
            scenarios.append(row)
        st.table(pd.DataFrame(scenarios).set_index('Historical scenario'))
        st.caption('Loss percentiles use positive loss magnitudes. Larger percentiles indicate deeper declines. The worst observed loss is no limit on future losses.')
        st.markdown('#### How often was the signal close already near the low?')
        proximity=[]
        for threshold in (2,5,10):
            count=int((losses<=threshold+1e-10).sum())
            proximity.append((f'Within {threshold}%',f'{count/len(e):.1%}  ({count}/{len(e)})'))
        cards(proximity)
        st.caption(f'Within 2% means the lowest close through session {h} was at least 98% of the signal close. These groups overlap. The study does not capture intraday lows or lows beyond the window.')
    else:
        st.info('No completed episodes for this rule. Try a shorter horizon or relax the filters.')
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
    st.write('Legacy evidence points are a checklist, not calibrated odds. Missing inputs reduce the available total. Breadth requires an upload.')
    st.table([{'Condition':k,'Weight':w,'Latest':'Unavailable' if pd.isna(s.iloc[-1]) else 'Yes' if s.iloc[-1] else 'No'} for k,(s,w) in rules.items()])
    st.write('Fear = 100 − FG. Velocity is the change in fear over the selected window divided by its length. Acceleration applies the same calculation to velocity. Gaps invalidate affected windows.')
    st.caption('Sources • [Fear & Greed archive](https://github.com/whit3rabbit/fear-greed-data) · [S&P](https://fred.stlouisfed.org/series/SP500) · [VIX](https://fred.stlouisfed.org/series/VIXCLS) · [High yield](https://fred.stlouisfed.org/series/BAMLH0A0HYM2)')
    st.download_button('Export paired inputs',base.to_csv(),'inputs.csv')
    st.download_button('Export daily calculations',d.to_csv(),'velocity.csv')
