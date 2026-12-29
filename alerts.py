import os
import smtplib
import ssl
from email.message import EmailMessage
from engine import online, prepare, analyze, pd

ADDRESS = 'anuj@anujvarma.com'


def send():

    password = os.environ.get(
        'SMTP_PASSWORD', ''
    ).strip().replace(' ', '')

    if not password:
        raise SystemExit(
            'Set SMTP_PASSWORD in repository Actions secrets.'
        )

    print("Loading market data...")

    d, _ = analyze(prepare(online()))
    r = d.iloc[-1]

    today = pd.Timestamp.now(
        tz="America/New_York"
    ).date()

    data_date = r.name.date()
    age = (today - data_date).days

    print(f"Latest market data: {data_date}")

    flags = {
        "Extreme fear entered": d.FG <= 20,
        "Acceleration turned negative": d.Acceleration < 0,
        "Fear velocity reversed": d.Turn,
        "Bullish divergence": d.Divergence,
        "80 evidence points reached": d.Points >= 80,
        "Price recovery after extreme fear": (
            (d.SP500 > d.MA10)
            & (d.FG.rolling(10).min() <= 20)
            & (d.Velocity < 0)
        )
    }

    events = [
        name for name, signal in flags.items()
        if signal.iloc[-1] and not signal.iloc[-2]
    ]

    if not events:
        events = ["No new market signals"]

    warning = ""

    if age > 7:
        warning = "WARNING: Market data is stale."

    subject = (
        f"Fear Velocity | {r.Points}/{r.Available}"
        f" | {data_date}"
    )

    text = f"""
FEAR VELOCITY
S&P 500 Bottom Detector
---------------------------------

Report Date: {today}
Market Data Date: {data_date}

{warning}

MARKET SUMMARY

S&P 500: {r.SP500:,.2f}
Fear & Greed Index: {r.FG:.2f}
Fear Level: {100-r.FG:.2f}

3-Day Fear Velocity: {r.Velocity:+.2f}
Fear Acceleration: {r.Acceleration:+.2f}

Evidence Points: {r.Points}/{r.Available}
Market Phase: {r.Phase}

MOVING AVERAGES

10 DMA: {r.MA10:,.2f}
20 DMA: {r.MA20:,.2f}
50 DMA: {r.MA50:,.2f}
200 DMA: {r.MA200:,.2f}

Distance from 200 DMA:
{(r.SP500/r.MA200-1)*100:+.2f}%

MARKET SIGNALS

{chr(10).join(events)}

---------------------------------
Fear Velocity | ANUJ.COM
"""

    msg = EmailMessage()

    msg['Subject'] = subject
    msg['From'] = msg['To'] = ADDRESS
    msg.set_content(text)

    print("Connecting to Gmail...")

    with smtplib.SMTP_SSL(
        'smtp.gmail.com',
        465,
        timeout=30,
        context=ssl.create_default_context()
    ) as smtp:

        smtp.login(ADDRESS, password)

        print("Authentication successful.")

        smtp.send_message(
            msg,
            from_addr=ADDRESS,
            to_addrs=[ADDRESS]
        )

    print("SMTP accepted the report.")


if __name__ == '__main__':
    send()
