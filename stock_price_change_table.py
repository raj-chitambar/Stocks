import argparse
import datetime
import html
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path


GREEN = "\033[92m"
RED = "\033[91m"
RESET = "\033[0m"

DASHBOARD_FILE = Path(__file__).with_name("stocks_dashboard.html")

TECH_COMPANIES = [
    ("Apple", "AAPL"),
    ("Microsoft", "MSFT"),
    ("NVIDIA", "NVDA"),
    ("Alphabet", "GOOGL"),
    ("Meta Platforms", "META"),
]

SPORTS_COMPANIES = [
    ("Nike", "NKE"),
    ("Adidas", "ADDYY"),
    ("On Holding / OnCloud", "ONON"),
]

COMPANIES = TECH_COMPANIES

COMPANY_GROUPS = [
    ("Tech Companies", TECH_COMPANIES),
    ("Sports Companies", SPORTS_COMPANIES),
]

NEWS_ARTICLES = {
    "MSFT": {
        "title": "Microsoft stock continues downward trend, dropping 10%",
        "url": "https://www.windowscentral.com/microsoft/microsoft-shares-dip-10-percent-over-the-last-three-months-ballooning-infrastructure-capex-shrinking-ai-hype-and-googles-resurgence-blamed",
        "summary": (
            "Windows Central linked Microsoft's slide to rising AI infrastructure "
            "capex, cooling AI enthusiasm, regulatory pressure, and stronger AI "
            "competition from Google."
        ),
    },
    "GOOGL": {
        "title": "Bad News for Alphabet Stock Is Good News for Copper Investors",
        "url": "https://www.barrons.com/articles/alphabet-stock-copper-ai-capex-8a7f170b",
        "summary": (
            "Barron's reported that Alphabet fell after an unexpected $80 billion "
            "equity raise to fund AI infrastructure spending unnerved investors."
        ),
    },
    "META": {
        "title": "Meta Stock Slumps Further As Bulls And Bears Debate Tech Giant's AI 'Evolution'",
        "url": "https://www.investors.com/news/technology/meta-stock-ai-bull-bear-debate/",
        "summary": (
            "Investor's Business Daily said Meta's weakness reflects investor "
            "concern over its AI pivot, higher fixed costs, heavy data-center "
            "spending, product uncertainty, and regulatory risk."
        ),
    },
    "NKE": {
        "title": "Nike's turnaround prospects suffer crunching tackle a day before the World Cup's kickoff",
        "url": "https://www.marketwatch.com/story/nike-has-just-had-its-stock-downgraded-one-day-before-the-world-cup-starts-0ac8cd74",
        "summary": (
            "MarketWatch reported that Nike was pressured by an RBC price-target cut "
            "tied to slower turnaround progress, weak product excitement, and "
            "revenue growth expected to trail the sector."
        ),
    },
    "ADDYY": {
        "title": "Adidas profits boosted by early World Cup sales",
        "url": "https://www.ft.com/content/e5c96b2c-7856-42bf-853f-41285eb8d1a8",
        "summary": (
            "The Financial Times reported that Adidas benefited from early World "
            "Cup merchandise sales, strong direct-to-consumer growth, and better "
            "than expected quarterly revenue."
        ),
    },
    "ONON": {
        "title": "On Holding Stock Jumps. Earnings Showed Strong Demand for Premium Sneakers.",
        "url": "https://www.barrons.com/articles/on-holding-stock-earnings-62b20bc0",
        "summary": (
            "Barron's reported that On Holding jumped after stronger than expected "
            "earnings, raised guidance, resilient premium demand, and margin gains."
        ),
    },
}


def fetch_stock_row(company_name, ticker):
    url = f"https://query2.finance.yahoo.com/v8/finance/chart/{ticker}?range=2mo&interval=1d"
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0",
            "Accept": "application/json",
        },
    )

    with urllib.request.urlopen(request, timeout=20) as response:
        data = json.load(response)

    result = data["chart"]["result"][0]
    timestamps = result["timestamp"]
    closes = result["indicators"]["quote"][0]["close"]

    price_points = [
        (timestamp, close)
        for timestamp, close in zip(timestamps, closes)
        if close is not None
    ]

    latest_timestamp, latest_close = price_points[-1]
    last_30_closes = [close for _, close in price_points[-30:]]
    avg_30_day = sum(last_30_closes) / len(last_30_closes)
    pct_change = ((latest_close - avg_30_day) / avg_30_day) * 100
    price_date = datetime.datetime.fromtimestamp(latest_timestamp).strftime("%Y-%m-%d")

    if pct_change > 5:
        badge_class = "positive"
        status = "Above +5%"
    elif pct_change < -5:
        badge_class = "negative"
        status = "Below -5%"
    else:
        badge_class = "neutral"
        status = "Within +/-5%"

    article = NEWS_ARTICLES.get(ticker) if abs(pct_change) > 5 else None

    return {
        "company": company_name,
        "ticker": ticker,
        "price_date": price_date,
        "latest_close": latest_close,
        "avg_30_day": avg_30_day,
        "pct_change": pct_change,
        "badge_class": badge_class,
        "status": status,
        "article": article,
    }


def format_money(value):
    return f"${value:.2f}"


def format_percent(value):
    return f"{value:+.2f}%"


def fetch_stock_sections():
    return [
        {
            "title": group_title,
            "rows": [fetch_stock_row(company, ticker) for company, ticker in companies],
        }
        for group_title, companies in COMPANY_GROUPS
    ]


def flatten_sections(sections):
    return [row for section in sections for row in section["rows"]]


def print_terminal_table(rows, title=None):
    if title:
        print(f"\n{title}")

    print(
        "Company|Ticker|Price date|Current/Latest close|"
        "30-trading-day average|% vs avg|Status|Driver summary|Article"
    )

    for row in rows:
        pct_change = row["pct_change"]
        if pct_change > 5:
            colored_pct_change = f"{GREEN}{format_percent(pct_change)}{RESET}"
        elif pct_change < -5:
            colored_pct_change = f"{RED}{format_percent(pct_change)}{RESET}"
        else:
            colored_pct_change = format_percent(pct_change)

        article = row["article"] or {}
        print(
            f"{row['company']}|{row['ticker']}|{row['price_date']}|"
            f"{format_money(row['latest_close'])}|{format_money(row['avg_30_day'])}|"
            f"{colored_pct_change}|{row['status']}|"
            f"{article.get('summary', '')}|{article.get('url', '')}"
        )


def build_driver_cell(article):
    if not article:
        return '<span class="muted">No article added</span>'

    return (
        f'<a href="{html.escape(article["url"])}" target="_blank" rel="noopener">'
        f'{html.escape(article["title"])}</a>'
        f'<p>{html.escape(article["summary"])}</p>'
    )


def build_table_rows(rows):
    html_rows = []

    for row in rows:
        badge_class = html.escape(row["badge_class"])
        html_rows.append(
            f"""          <tr>
            <td class="company">{html.escape(row["company"])}</td>
            <td><span class="ticker">{html.escape(row["ticker"])}</span></td>
            <td class="money">{format_money(row["latest_close"])}</td>
            <td class="money">{format_money(row["avg_30_day"])}</td>
            <td><span class="change {badge_class}">{format_percent(row["pct_change"])}</span></td>
            <td><span class="status {badge_class}">{html.escape(row["status"])}</span></td>
            <td class="driver">{build_driver_cell(row["article"])}</td>
          </tr>"""
        )

    return "\n".join(html_rows)


def build_dashboard_section(section):
    table_rows = build_table_rows(section["rows"])

    return f"""    <section class="table-section" aria-label="{html.escape(section["title"])}">
      <h2>{html.escape(section["title"])}</h2>
      <div class="table-panel">
        <table>
          <thead>
            <tr>
              <th>Company</th>
              <th>Ticker</th>
              <th>Latest close</th>
              <th>30-day average</th>
              <th>Change</th>
              <th>Status</th>
              <th>Driver / Article</th>
            </tr>
          </thead>
          <tbody>
{table_rows}
          </tbody>
        </table>
      </div>
    </section>"""


def build_dashboard_sections(sections):
    return "\n\n".join(build_dashboard_section(section) for section in sections)


def build_dashboard_html(sections):
    rows = flatten_sections(sections)
    latest_date = max(row["price_date"] for row in rows)
    refreshed_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    positive_count = sum(1 for row in rows if row["pct_change"] > 5)
    negative_count = sum(1 for row in rows if row["pct_change"] < -5)
    dashboard_sections = build_dashboard_sections(sections)

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="refresh" content="86400">
  <title>Tech Stock Dashboard</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #f4f7f6;
      --panel: #ffffff;
      --ink: #18201f;
      --muted: #64706d;
      --line: #dce5e1;
      --green: #0f8f55;
      --green-bg: #e8f7ef;
      --red: #c43232;
      --red-bg: #fdeaea;
      --neutral: #53656a;
      --neutral-bg: #edf2f3;
      --accent: #176b87;
      --shadow: 0 18px 45px rgba(24, 32, 31, 0.08);
    }}

    * {{
      box-sizing: border-box;
    }}

    body {{
      margin: 0;
      min-height: 100vh;
      background: var(--bg);
      color: var(--ink);
      font-family: Arial, Helvetica, sans-serif;
    }}

    .dashboard {{
      width: min(1120px, calc(100% - 32px));
      margin: 0 auto;
      padding: 34px 0 48px;
    }}

    .topbar {{
      display: flex;
      align-items: flex-end;
      justify-content: space-between;
      gap: 20px;
      margin-bottom: 24px;
    }}

    h1 {{
      margin: 0 0 8px;
      font-size: 34px;
      line-height: 1.15;
      letter-spacing: 0;
    }}

    h2 {{
      margin: 0 0 12px;
      font-size: 21px;
      line-height: 1.25;
      letter-spacing: 0;
    }}

    .subtitle {{
      margin: 0;
      color: var(--muted);
      font-size: 15px;
      line-height: 1.5;
    }}

    .as-of {{
      flex: 0 0 auto;
      padding: 10px 12px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: var(--panel);
      color: var(--muted);
      font-size: 14px;
    }}

    .refresh-note {{
      margin: 8px 0 0;
      color: var(--muted);
      font-size: 13px;
    }}

    .summary {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 14px;
      margin-bottom: 18px;
    }}

    .metric {{
      min-height: 104px;
      padding: 18px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: var(--panel);
      box-shadow: var(--shadow);
    }}

    .metric-label {{
      margin: 0 0 10px;
      color: var(--muted);
      font-size: 13px;
      font-weight: 700;
      text-transform: uppercase;
    }}

    .metric-value {{
      margin: 0;
      font-size: 30px;
      font-weight: 800;
      line-height: 1;
    }}

    .table-panel {{
      overflow: hidden;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: var(--panel);
      box-shadow: var(--shadow);
    }}

    .table-section {{
      margin-top: 22px;
    }}

    table {{
      width: 100%;
      border-collapse: collapse;
    }}

    th,
    td {{
      padding: 16px;
      border-bottom: 1px solid var(--line);
      text-align: left;
      vertical-align: middle;
      font-size: 14px;
      white-space: nowrap;
    }}

    .driver {{
      min-width: 280px;
      max-width: 380px;
      white-space: normal;
      line-height: 1.45;
    }}

    .driver a {{
      color: var(--accent);
      font-weight: 800;
      text-decoration: none;
    }}

    .driver p {{
      margin: 6px 0 0;
      color: var(--muted);
    }}

    .muted {{
      color: var(--muted);
    }}

    th {{
      background: #eef5f3;
      color: #3c4b48;
      font-size: 12px;
      text-transform: uppercase;
    }}

    tr:last-child td {{
      border-bottom: 0;
    }}

    .company {{
      font-weight: 800;
      color: var(--ink);
    }}

    .ticker {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-width: 58px;
      padding: 6px 8px;
      border-radius: 7px;
      background: #eaf1f0;
      color: var(--accent);
      font-weight: 800;
      font-size: 12px;
    }}

    .money {{
      font-variant-numeric: tabular-nums;
      font-weight: 700;
    }}

    .change,
    .status {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-width: 92px;
      padding: 7px 10px;
      border-radius: 999px;
      font-weight: 800;
      font-size: 13px;
      font-variant-numeric: tabular-nums;
    }}

    .status {{
      min-width: 112px;
    }}

    .positive {{
      background: var(--green-bg);
      color: var(--green);
    }}

    .negative {{
      background: var(--red-bg);
      color: var(--red);
    }}

    .neutral {{
      background: var(--neutral-bg);
      color: var(--neutral);
    }}

    @media (max-width: 820px) {{
      .topbar {{
        align-items: flex-start;
        flex-direction: column;
      }}

      .summary {{
        grid-template-columns: 1fr;
      }}

      .table-panel {{
        overflow-x: auto;
      }}

      th,
      td {{
        padding: 14px 12px;
      }}
    }}
  </style>
</head>
<body>
  <main class="dashboard">
    <section class="topbar" aria-label="Dashboard heading">
      <div>
        <h1>Tech Stock Dashboard</h1>
        <p class="subtitle">Latest close compared with the average of the most recent 30 trading closes.</p>
        <p class="refresh-note">Dashboard refreshes once per day. Last generated: {html.escape(refreshed_at)}</p>
      </div>
      <div class="as-of">Prices as of {html.escape(latest_date)}</div>
    </section>

    <section class="summary" aria-label="Stock movement summary">
      <article class="metric">
        <p class="metric-label">Companies tracked</p>
        <p class="metric-value">{len(rows)}</p>
      </article>
      <article class="metric">
        <p class="metric-label">Above +5%</p>
        <p class="metric-value">{positive_count}</p>
      </article>
      <article class="metric">
        <p class="metric-label">Below -5%</p>
        <p class="metric-value">{negative_count}</p>
      </article>
    </section>

{dashboard_sections}
  </main>
</body>
</html>
"""


def build_email_subject(rows):
    positive_count = sum(1 for row in rows if row["pct_change"] > 5)
    negative_count = sum(1 for row in rows if row["pct_change"] < -5)
    return f"Daily Tech Stock Report: {positive_count} above +5%, {negative_count} below -5%"


def email_badge_style(badge_class):
    if badge_class == "positive":
        return "background:#e8f7ef;color:#0f8f55;"
    if badge_class == "negative":
        return "background:#fdeaea;color:#c43232;"
    return "background:#edf2f3;color:#53656a;"


def build_email_table_rows(rows):
    email_rows = []

    for row in rows:
        badge_style = email_badge_style(row["badge_class"])
        article = row["article"]
        if article:
            driver_html = (
                f'<a href="{html.escape(article["url"])}" '
                f'style="color:#176b87;font-weight:700;text-decoration:none;">'
                f'{html.escape(article["title"])}</a>'
                f'<div style="margin-top:6px;color:#64706d;line-height:1.45;">'
                f'{html.escape(article["summary"])}</div>'
            )
        else:
            driver_html = '<span style="color:#64706d;">No article added</span>'

        email_rows.append(
            f"""<tr>
  <td style="padding:14px 12px;border-bottom:1px solid #dce5e1;font-weight:700;color:#18201f;">{html.escape(row["company"])}</td>
  <td style="padding:14px 12px;border-bottom:1px solid #dce5e1;color:#176b87;font-weight:700;">{html.escape(row["ticker"])}</td>
  <td style="padding:14px 12px;border-bottom:1px solid #dce5e1;color:#18201f;font-weight:700;">{format_money(row["latest_close"])}</td>
  <td style="padding:14px 12px;border-bottom:1px solid #dce5e1;color:#18201f;">{format_money(row["avg_30_day"])}</td>
  <td style="padding:14px 12px;border-bottom:1px solid #dce5e1;">
    <span style="display:inline-block;min-width:76px;text-align:center;padding:7px 10px;border-radius:999px;font-weight:700;{badge_style}">{format_percent(row["pct_change"])}</span>
  </td>
  <td style="padding:14px 12px;border-bottom:1px solid #dce5e1;">
    <span style="display:inline-block;padding:7px 10px;border-radius:999px;font-weight:700;{badge_style}">{html.escape(row["status"])}</span>
  </td>
  <td style="padding:14px 12px;border-bottom:1px solid #dce5e1;color:#18201f;min-width:220px;">{driver_html}</td>
</tr>"""
        )

    return "\n".join(email_rows)


def build_email_section(section):
    table_rows = build_email_table_rows(section["rows"])

    return f"""          <tr>
            <td style="padding:10px 28px 24px;">
              <h2 style="margin:0 0 12px;font-size:20px;line-height:1.25;color:#18201f;">{html.escape(section["title"])}</h2>
              <table width="100%" cellspacing="0" cellpadding="0" style="border-collapse:collapse;border:1px solid #dce5e1;border-radius:8px;overflow:hidden;">
                <thead>
                  <tr>
                    <th align="left" style="padding:12px;background:#eef5f3;color:#3c4b48;font-size:12px;text-transform:uppercase;">Company</th>
                    <th align="left" style="padding:12px;background:#eef5f3;color:#3c4b48;font-size:12px;text-transform:uppercase;">Ticker</th>
                    <th align="left" style="padding:12px;background:#eef5f3;color:#3c4b48;font-size:12px;text-transform:uppercase;">Latest</th>
                    <th align="left" style="padding:12px;background:#eef5f3;color:#3c4b48;font-size:12px;text-transform:uppercase;">30-Day Avg</th>
                    <th align="left" style="padding:12px;background:#eef5f3;color:#3c4b48;font-size:12px;text-transform:uppercase;">Change</th>
                    <th align="left" style="padding:12px;background:#eef5f3;color:#3c4b48;font-size:12px;text-transform:uppercase;">Status</th>
                    <th align="left" style="padding:12px;background:#eef5f3;color:#3c4b48;font-size:12px;text-transform:uppercase;">Driver / Article</th>
                  </tr>
                </thead>
                <tbody>
{table_rows}
                </tbody>
              </table>
            </td>
          </tr>"""


def build_email_sections(sections):
    return "\n".join(build_email_section(section) for section in sections)


def build_email_html(sections):
    rows = flatten_sections(sections)
    latest_date = max(row["price_date"] for row in rows)
    refreshed_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    positive_count = sum(1 for row in rows if row["pct_change"] > 5)
    negative_count = sum(1 for row in rows if row["pct_change"] < -5)
    neutral_count = len(rows) - positive_count - negative_count
    email_sections = build_email_sections(sections)

    return f"""<!doctype html>
<html lang="en">
<body style="margin:0;padding:0;background:#f4f7f6;font-family:Arial,Helvetica,sans-serif;color:#18201f;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#f4f7f6;padding:28px 12px;">
    <tr>
      <td align="center">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:820px;background:#ffffff;border:1px solid #dce5e1;border-radius:12px;overflow:hidden;">
          <tr>
            <td style="background:#176b87;padding:26px 28px;color:#ffffff;">
              <div style="font-size:13px;font-weight:700;text-transform:uppercase;letter-spacing:0.04em;">Daily Market Watch</div>
              <h1 style="margin:8px 0 6px;font-size:28px;line-height:1.2;">Tech Stock Report</h1>
              <div style="font-size:14px;line-height:1.5;color:#d8eef4;">Latest close compared with each stock's 30-trading-day average.</div>
            </td>
          </tr>
          <tr>
            <td style="padding:22px 28px 8px;">
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0">
                <tr>
                  <td style="padding:12px;background:#edf2f3;border-radius:8px;">
                    <div style="font-size:12px;color:#64706d;font-weight:700;text-transform:uppercase;">Companies</div>
                    <div style="margin-top:6px;font-size:26px;font-weight:800;color:#18201f;">{len(rows)}</div>
                  </td>
                  <td width="12"></td>
                  <td style="padding:12px;background:#e8f7ef;border-radius:8px;">
                    <div style="font-size:12px;color:#0f8f55;font-weight:700;text-transform:uppercase;">Above +5%</div>
                    <div style="margin-top:6px;font-size:26px;font-weight:800;color:#0f8f55;">{positive_count}</div>
                  </td>
                  <td width="12"></td>
                  <td style="padding:12px;background:#fdeaea;border-radius:8px;">
                    <div style="font-size:12px;color:#c43232;font-weight:700;text-transform:uppercase;">Below -5%</div>
                    <div style="margin-top:6px;font-size:26px;font-weight:800;color:#c43232;">{negative_count}</div>
                  </td>
                </tr>
              </table>
              <p style="margin:16px 0 0;color:#64706d;font-size:13px;line-height:1.5;">Prices as of {html.escape(latest_date)}. Report generated {html.escape(refreshed_at)}. {neutral_count} stocks are within the +/-5% range.</p>
            </td>
          </tr>
{email_sections}
        </table>
      </td>
    </tr>
  </table>
</body>
</html>
"""


def send_email_report(sections):
    api_key = os.environ["RESEND_API_KEY"]
    report_to = os.environ["REPORT_TO"]
    report_from = os.environ.get("REPORT_FROM", "Stock Report <onboarding@resend.dev>")
    rows = flatten_sections(sections)

    payload = {
        "from": report_from,
        "to": [report_to],
        "subject": build_email_subject(rows),
        "html": build_email_html(sections),
    }
    request = urllib.request.Request(
        "https://api.resend.com/emails",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "StockDashboardEmail/1.0",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            result = json.load(response)
    except urllib.error.HTTPError as error:
        error_body = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Resend rejected the email request with HTTP {error.code}: {error_body}. "
            "Check that RESEND_API_KEY is active, REPORT_FROM is an allowed sender, "
            "and REPORT_TO is allowed by your Resend account."
        ) from error

    print(f"Sent daily email report to {report_to}: {result}")


def write_dashboard(sections):
    DASHBOARD_FILE.write_text(build_dashboard_html(sections), encoding="utf-8")
    print(f"\nUpdated dashboard: {DASHBOARD_FILE}")


def update_dashboard_once(send_email=False):
    sections = fetch_stock_sections()
    for section in sections:
        print_terminal_table(section["rows"], title=section["title"])
    write_dashboard(sections)
    if send_email:
        send_email_report(sections)


def parse_args():
    parser = argparse.ArgumentParser(
        description="Fetch stock prices and generate the HTML stock dashboard."
    )
    parser.add_argument(
        "--watch",
        action="store_true",
        help="Regenerate the dashboard repeatedly.",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=86400,
        help="Seconds between updates when using --watch. Default: 86400.",
    )
    parser.add_argument(
        "--email",
        action="store_true",
        help="Send the HTML report email after updating the dashboard.",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    if not args.watch:
        update_dashboard_once(send_email=args.email)
        return

    action = "Regenerating dashboard"
    if args.email:
        action += " and sending email"
    print(f"{action} every {args.interval} seconds. Press Ctrl+C to stop.")
    while True:
        try:
            update_dashboard_once(send_email=args.email)
        except Exception as error:
            print(f"Update failed: {error}")

        time.sleep(args.interval)


if __name__ == "__main__":
    main()
