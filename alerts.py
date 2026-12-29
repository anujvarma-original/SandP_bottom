import os
import smtplib
import ssl
from email.message import EmailMessage
from engine import online, prepare, analyze, pd

# Load email configuration
SMTP_HOST = os.environ["SMTP_HOST"].strip()
SMTP_USER = os.environ["SMTP_USER"].strip()
SMTP_PASSWORD = os.environ["SMTP_PASSWORD"].strip()
MAIL_TO = os.environ["MAIL_TO"].strip()

# Validate email addresses
for name, value in [
    ("SMTP_USER", SMTP_USER),
    ("MAIL_TO", MAIL_TO)
]:
    if not value or "\n" in value or "\r" in value:
        raise ValueError(f"Invalid email address in {name}")

print("Loading market data...")

# Retrieve and analyze market data
d, _ = analyze(prepare(online()))
r = d.iloc[-1]

today = pd.Timestamp.now(tz="America/New_York").date()
data_date = r.name.date()
age = (today - data_date).days

print(f"Latest market data: {data_date}")
print(f"Data age: {age} days")

# Detect market signals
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

print(f"Signals: {events}")

# Data freshness warning
warning = ""

if age > 7:
    warning = "WARNING: Market data is more than 7 days old."

# Construct email
msg = EmailMessage()

msg["From"] = SMTP_USER
msg["To"] = MAIL_TO

msg["Subject"] = (
    f"Fear Velocity | {data_date} | {events[0]}"
)

body = f"""
FEAR VELOCITY
S&P 500 Bottom Detector
----------------------------------------

Report Date: {today}
Market Data Date: {data_date}

{warning}

MARKET SUMMARY
----------------------------------------

S&P 500: {r.SP500:,.2f}
Fear & Greed Index: {r.FG:.2f}
Fear Level: {100 - r.FG:.2f}

3-Day Fear Velocity: {r.Velocity:+.2f}
Fear Acceleration: {r.Acceleration:+.2f}

Evidence Points: {r.Points}/{r.Available}

Market Phase: {r.Phase}

MOVING AVERAGES
----------------------------------------

10 DMA: {r.MA10:,.2f}
20 DMA: {r.MA20:,.2f}
50 DMA: {r.MA50:,.2f}
200 DMA: {r.MA200:,.2f}

S&P vs 200 DMA: {(r.SP500 / r.MA200 - 1) * 100:+.2f}%

MARKET SIGNALS
----------------------------------------

{chr(10).join(events)}

----------------------------------------
Fear Velocity | ANUJ.COM
"""

msg.set_content(body)

# Send email
print("Connecting to SMTP server...")

with smtplib.SMTP_SSL(
    SMTP_HOST,
    465,
    context=ssl.create_default_context(),
    timeout=30
) as client:

    print("Authenticating...")

    client.login(SMTP_USER, SMTP_PASSWORD)

    print("Authentication successful.")

    client.send_message(msg)

    print("Email successfully submitted to SMTP server.")
