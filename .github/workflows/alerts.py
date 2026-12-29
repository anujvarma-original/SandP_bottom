import os,smtplib,ssl
from email.message import EmailMessage


def send(subject,body):
    msg=EmailMessage()
    msg['From']=os.environ['SMTP_USER']
    msg['To']=os.environ['MAIL_TO']
    msg['Subject']=subject
    msg.set_content(body)
    with smtplib.SMTP_SSL(os.environ['SMTP_HOST'],465,context=ssl.create_default_context(),timeout=30) as client:
        client.login(msg['From'],os.environ['SMTP_PASSWORD'])
        if client.send_message(msg):
            raise RuntimeError('Recipient rejected')
    print('SMTP server accepted the message.')

missing=[k for k in ('SMTP_HOST','SMTP_USER','SMTP_PASSWORD','MAIL_TO') if not os.getenv(k,'').strip()]
if missing:
    raise SystemExit('Missing GitHub Actions secrets: '+', '.join(missing))
if os.getenv('GITHUB_EVENT_NAME')=='workflow_dispatch':
    send('Fear Velocity | Email test','Manual GitHub Actions test. No market signal required.')
    raise SystemExit(0)

from engine import online,prepare,analyze,pd
if os.getenv("GITHUB_EVENT_NAME") == "workflow_dispatch":
    msg = EmailMessage()
    msg["From"] = os.environ["SMTP_USER"]
    msg["To"] = os.environ["MAIL_TO"]
    msg["Subject"] = "Fear Velocity | Email Test"
    msg.set_content("Fear Velocity email notifications are working.")

    with smtplib.SMTP_SSL(
        os.environ["SMTP_HOST"],
        465,
        context=ssl.create_default_context(),
        timeout=30
    ) as client:
        client.login(
            os.environ["SMTP_USER"],
            os.environ["SMTP_PASSWORD"]
        )
        client.send_message(msg)

    print("SMTP server accepted the message.")
    raise SystemExit(0)
    d,_=analyze(prepare(online()))
r=d.iloc[-1]
today=pd.Timestamp.now(tz='America/New_York').date()
if (today-r.name.date()).days>4: 
    print('Feed stale. Latest',r.name)
    raise SystemExit('Market feed stale. No email sent.')
flags={'Extreme fear entered':d.FG<=20,'Acceleration turned negative':d.Acceleration<0,
       'Fear velocity reversed':d.Turn,'Divergence':d.Divergence,'80 points reached':d.Points>=80,
       'Price recovery after extreme fear':(d.SP500>d.MA10)&(d.FG.rolling(10).min()<=20)&(d.Velocity<0)}
events=[k for k,v in flags.items() if v.iloc[-1] and not v.iloc[-2]]
if not events:
    print('No new market signals. Scheduled email skipped.')
else:
    send(f'Fear Velocity | {r.name.date()} | {events[0]}', '\n'.join(events)+f'\nFG {r.FG:.1f} | Velocity {r.Velocity:.2f} | Acceleration {r.Acceleration:.2f}\nPoints {r.Points}/{r.Available}')
