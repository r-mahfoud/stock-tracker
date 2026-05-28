import yfinance as yf
import smtplib
import os
import sys
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, date

PORTFOLIO = [
    {
        "ticker": "VT",
        "name": "Vanguard Total World ETF",
        "shares": 140,
        "cost_basis_per_share": 152.04,
        "total_cost": 21286.00,
    },
    {
        "ticker": "NDAQ",
        "name": "Nasdaq Inc.",
        "shares": 100,
        "cost_basis_per_share": 87.375,
        "total_cost": 8737.50,
    },
]

TOTAL_INVESTED = 30023.50
GOAL_MADE_SO_FAR = 500.00
NEXT_MILESTONE = 1000.00

RECIPIENT_EMAIL = "rasha.finance24@gmail.com"


def fmt_dollar(amount, show_sign=False):
    sign = ""
    if show_sign:
        sign = "+" if amount >= 0 else "-"
        amount = abs(amount)
    return f"{sign}${amount:,.2f}"


def fmt_pct(pct, show_sign=True):
    sign = "+" if pct >= 0 else ""
    return f"{sign}{pct:.2f}%"


def indicator(value):
    return "✅" if value >= 0 else "🔴"


def fetch_price(ticker):
    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period="2d")
        if hist.empty or len(hist) < 1:
            return None, None, None

        today_close = float(hist["Close"].iloc[-1])

        if len(hist) >= 2:
            prev_close = float(hist["Close"].iloc[-2])
            daily_change = today_close - prev_close
        else:
            daily_change = 0.0

        return today_close, daily_change, None
    except Exception as e:
        return None, None, str(e)


def build_stock_block(holding, price, daily_change):
    ticker = holding["ticker"]
    name = holding["name"]
    shares = holding["shares"]
    cost_basis = holding["cost_basis_per_share"]

    if price is None:
        return (
            f"─────────────────────────\n"
            f"{ticker} — {name}\n"
            f"  ⚠️  Price unavailable\n"
        ), 0.0, 0.0

    daily_pct = (daily_change / (price - daily_change)) * 100 if (price - daily_change) != 0 else 0
    gain_per_share = price - cost_basis
    total_gain = gain_per_share * shares
    gain_pct = (gain_per_share / cost_basis) * 100
    current_value = price * shares
    today_move = daily_change * shares

    ind = indicator(gain_per_share)
    day_ind = indicator(daily_change)

    block = (
        f"─────────────────────────\n"
        f"{ticker} — {name}\n"
        f"  Shares: {shares}\n"
        f"  Today's price: ${price:,.2f}\n"
        f"  Daily change: {day_ind} {fmt_dollar(daily_change, show_sign=True)} ({fmt_pct(daily_pct)})\n"
        f"  Your cost basis: ${cost_basis}/share\n"
        f"  Gain/Loss per share: {ind} {fmt_dollar(gain_per_share, show_sign=True)}\n"
        f"  Total gain/loss: {ind} {fmt_dollar(total_gain, show_sign=True)} ({fmt_pct(gain_pct)})\n"
        f"  Current value: ${current_value:,.2f}\n"
    )

    return block, current_value, today_move


def build_email_body(results):
    today = date.today().strftime("%B %d, %Y")
    total_current_value = sum(r["current_value"] for r in results)
    total_gain = total_current_value - TOTAL_INVESTED
    total_gain_pct = (total_gain / TOTAL_INVESTED) * 100
    today_total_move = sum(r["today_move"] for r in results)
    portfolio_ind = indicator(total_gain)

    lines = [
        "DAILY PORTFOLIO SUMMARY",
        f"Date: {today}",
        "Market: US Close",
        "",
    ]

    for r in results:
        lines.append(r["block"])

    lines += [
        "─────────────────────────",
        "TOTAL PORTFOLIO",
        f"  Total invested: {fmt_dollar(TOTAL_INVESTED)}",
        f"  Current value: ${total_current_value:,.2f}",
        f"  Total gain/loss: {portfolio_ind} {fmt_dollar(total_gain, show_sign=True)} ({fmt_pct(total_gain_pct)})",
        f"  Today's move: {indicator(today_total_move)} {fmt_dollar(today_total_move, show_sign=True)}",
        "",
        "─────────────────────────",
        f"Goal progress: {fmt_dollar(GOAL_MADE_SO_FAR)} made so far → next milestone: {fmt_dollar(NEXT_MILESTONE)}",
    ]

    return "\n".join(lines), total_current_value, today_total_move


def build_subject(total_value, today_move):
    today = date.today().strftime("%b %d, %Y")
    sign = "+" if today_move >= 0 else "-"
    move_str = f"{sign}${abs(today_move):,.0f}"
    return f"📈 Portfolio Update — {today} | Total: ${total_value:,.0f} ({move_str})"


def send_email(subject, body, from_addr, app_password):
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = RECIPIENT_EMAIL

    msg.attach(MIMEText(body, "plain"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(from_addr, app_password)
        server.sendmail(from_addr, RECIPIENT_EMAIL, msg.as_string())


def is_market_open_today():
    stock = yf.Ticker("VT")
    hist = stock.history(period="1d")
    if hist.empty:
        return False
    last_date = hist.index[-1].date()
    return last_date == date.today()


def main():
    from_addr = os.environ.get("GMAIL_FROM")
    app_password = os.environ.get("GMAIL_APP_PASSWORD")

    if not from_addr or not app_password:
        print("ERROR: GMAIL_FROM and GMAIL_APP_PASSWORD environment variables must be set.")
        sys.exit(1)

    print(f"Checking if market was open today ({date.today()})...")
    if not is_market_open_today():
        print("Market closed today — skipping email.")
        sys.exit(0)

    results = []
    for holding in PORTFOLIO:
        ticker = holding["ticker"]
        print(f"Fetching price for {ticker}...")
        price, daily_change, error = fetch_price(ticker)
        if error:
            print(f"  Warning: could not fetch {ticker}: {error}")
        block, current_value, today_move = build_stock_block(holding, price, daily_change or 0.0)
        results.append({"block": block, "current_value": current_value, "today_move": today_move})

    body, total_value, today_move = build_email_body(results)
    subject = build_subject(total_value, today_move)

    print(f"Sending email to {RECIPIENT_EMAIL}...")
    print(f"Subject: {subject}")
    try:
        send_email(subject, body, from_addr, app_password)
        print("Email sent successfully.")
    except Exception as e:
        print(f"ERROR: Failed to send email: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
