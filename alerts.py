from engine import online,prepare,analyze,pd
import os,smtplib,ssl
from email.message import EmailMessage

d,_=analyze(prepare(online()))
r=d.iloc[-1]
today=pd.Timestamp.now(tz='America/New_York').date()
if (today-r.name.date()).days>7: 
    print('Feed stale. Latest',r.name)
    raise SystemExit()
flags={'Extreme fear entered':d.FG<=20,'Acceleration turned negative':d.Acceleration<0,
       'Fear velocity reversed':d.Turn,'Divergence':d.Divergence,'80 points reached':d.Points>=80,
       'Price recovery after extreme fear':(d.SP500>d.MA10)&(d.FG.rolling(10).min()<=20)&(d.Velocity<0)}
events=[k for k,v in flags.items() if v.iloc[-1] and not v.iloc[-2]]
print(events)

if not events:
    events = ["Daily Market Report - No New Signals"]

if os.getenv('SMTP_HOST'):
    msg=EmailMessage()
   msg['From'] = os.environ['SMTP_USER'].strip()
   msg['To'] = os.environ['MAIL_TO'].strip()
    msg['Subject']=f'Fear Velocity | {r.name.date()} | {events[0]}'
    msg.set_content('\n'.join(events)+f'\nFG {r.FG:.1f} | Velocity {r.Velocity:.2f} | Acceleration {r.Acceleration:.2f}\nPoints {r.Points}/{r.Available}')
   with smtplib.SMTP_SSL(
    os.environ['SMTP_HOST'].strip(),
    465,
    context=ssl.create_default_context(),
    timeout=30
    ) as client:

    client.login(
        os.environ['SMTP_USER'].strip(),
        os.environ['SMTP_PASSWORD'].strip()
    )

    client.send_message(msg)
    print("Email successfully submitted to SMTP server.")
