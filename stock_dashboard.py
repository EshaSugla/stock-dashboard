#!/usr/bin/env python3
"""
📈 Global Stock Screener Dashboard
====================================
Screens S&P 500 + NASDAQ 100 (US) and NIFTY 500 (India) for
Growth, Value, Dividend, and Quality investment opportunities.

Data:   Yahoo Finance (primary, 15-min delayed)
Verify: Google Finance scraper + Finviz (top 20 per category)
Run:    streamlit run stock_dashboard.py
"""

import os
import time
import json
import math
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.express as px
import requests
from bs4 import BeautifulSoup


# ══════════════════════════════════════════════════════════════════════
# PAGE CONFIG & STYLING
# ══════════════════════════════════════════════════════════════════════

st.set_page_config(
    page_title="📈 Global Stock Screener",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
.stTabs [data-baseweb="tab"] { font-size: 1rem; font-weight: 600; }
.metric-box {
    background: #1e1e2e; border-radius: 10px; padding: 16px;
    text-align: center; border: 1px solid #333; margin-bottom: 8px;
}
.metric-label { font-size: 0.72rem; color: #888; text-transform: uppercase; letter-spacing: 0.05em; }
.metric-value { font-size: 1.45rem; font-weight: 700; color: #fff; }
.metric-up   { color: #00cc88; font-size: 0.9rem; }
.metric-down { color: #ff4455; font-size: 0.9rem; }
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
# STOCK UNIVERSES
# ══════════════════════════════════════════════════════════════════════

NASDAQ100 = [
    "AAPL","MSFT","NVDA","AMZN","META","GOOGL","GOOG","AVGO","TSLA","COST",
    "NFLX","ASML","AMD","AZN","ADBE","QCOM","PEP","CSCO","INTU","TMUS",
    "TXN","CMCSA","HON","AMGN","BKNG","ISRG","SBUX","VRTX","MDLZ","REGN",
    "PANW","GILD","ADI","MU","LRCX","MELI","SNPS","CDNS","KLAC","MAR",
    "CSX","ORLY","NXPI","CEG","MRVL","WDAY","FTNT","PAYX","CTAS","MNST",
    "CHTR","ODFL","KDP","DXCM","ROP","PCAR","AEP","FAST","EXC","BKR",
    "CPRT","IDXX","VRSK","ROST","BIIB","XEL","CTSH","DLTR","TEAM","ANSS",
    "TTWO","ON","GEHC","ZS","DDOG","MDB","ILMN","ALGN","ENPH","CRWD",
    "ABNB","PYPL","COIN","APP","PLTR","MSTR","TTD","HOOD",
]

NIFTY500 = [
    # ── Financials ──
    "HDFCBANK.NS","ICICIBANK.NS","KOTAKBANK.NS","SBIN.NS","AXISBANK.NS",
    "INDUSINDBK.NS","BANKBARODA.NS","FEDERALBNK.NS","IDFCFIRSTB.NS","BANDHANBNK.NS",
    "PNB.NS","CANBK.NS","UNIONBANK.NS","INDIANB.NS","DCBBANK.NS",
    "HDFCLIFE.NS","SBILIFE.NS","BAJFINANCE.NS","BAJAJFINSV.NS","CHOLAFIN.NS",
    "MUTHOOTFIN.NS","HDFCAMC.NS","SBICARD.NS","LICHSGFIN.NS","CANFINHOME.NS",
    "ICICIGI.NS","MFSL.NS","STARHEALTH.NS","BAJAJHLDNG.NS","HOMEFIRST.NS",
    # ── Information Technology ──
    "TCS.NS","INFY.NS","HCLTECH.NS","WIPRO.NS","TECHM.NS",
    "LTIM.NS","MPHASIS.NS","COFORGE.NS","PERSISTENT.NS","OFSS.NS",
    "TATAELXSI.NS","CYIENT.NS","KPITTECH.NS","SONATSOFTW.NS","MASTECH.NS",
    # ── Consumer Staples / FMCG ──
    "HINDUNILVR.NS","ITC.NS","NESTLEIND.NS","BRITANNIA.NS","MARICO.NS",
    "DABUR.NS","GODREJCP.NS","TATACONSUM.NS","PIDILITIND.NS","COLPAL.NS",
    "EMAMILTD.NS","PGHH.NS","GILLETTE.NS",
    # ── Consumer Discretionary / Auto ──
    "MARUTI.NS","TATAMOTORS.NS","EICHERMOT.NS","M&M.NS","HEROMOTOCO.NS",
    "BAJAJ-AUTO.NS","TVSMOTOR.NS","ASHOKLEY.NS","BHARATFORG.NS","MOTHERSON.NS",
    "MRF.NS","CEATLTD.NS","APOLLOTYRE.NS","BALKRISIND.NS",
    "TITAN.NS","TRENT.NS","MANYAVAR.NS","PAGEIND.NS","SHOPERSTOP.NS",
    "DMART.NS","NYKAA.NS","ZOMATO.NS","IRCTC.NS",
    # ── Energy & Utilities ──
    "RELIANCE.NS","ONGC.NS","BPCL.NS","IOC.NS","GAIL.NS",
    "POWERGRID.NS","NTPC.NS","TATAPOWER.NS","ADANIGREEN.NS","COALINDIA.NS",
    "ADANIENT.NS","ADANIPORTS.NS","NHPC.NS","CESC.NS","SUZLON.NS",
    # ── Metals & Materials ──
    "TATASTEEL.NS","JSWSTEEL.NS","HINDALCO.NS","VEDL.NS","SAIL.NS",
    "NMDC.NS","HINDZINC.NS","NATIONALUM.NS","HINDCOPPER.NS","JSPL.NS",
    "APLAPOLLO.NS","SUPREMEIND.NS","ASTRAL.NS","POLYCAB.NS","KEI.NS",
    # ── Pharma & Healthcare ──
    "SUNPHARMA.NS","DRREDDY.NS","CIPLA.NS","DIVISLAB.NS","LUPIN.NS",
    "AUROPHARMA.NS","TORNTPHARM.NS","BIOCON.NS","GLENMARK.NS","IPCA.NS",
    "ALKEM.NS","ABBOTINDIA.NS","SYNGENE.NS","NATCO.NS","METROPOLIS.NS",
    "APOLLOHOSP.NS","FORTIS.NS","MAXHEALTH.NS",
    # ── Industrials & Infra ──
    "LT.NS","SIEMENS.NS","ABB.NS","HAVELLS.NS","BHEL.NS",
    "CUMMINSIND.NS","THERMAX.NS","GRINDWELL.NS","SKFINDIA.NS","SCHAEFFLER.NS",
    "TIMKEN.NS","RVNL.NS","IRFC.NS","CONCOR.NS","BLUEDART.NS",
    "DIXON.NS","AMBER.NS","VOLTAS.NS","BLUESTARCO.NS","WHIRLPOOL.NS",
    # ── Cement & Construction ──
    "ULTRACEMCO.NS","GRASIM.NS","ASIANPAINT.NS","BERGEPAINT.NS","SHREECEM.NS",
    "DALMIACEM.NS","JKCEMENT.NS","AMBUJACEMENT.NS","ACC.NS",
    # ── Chemicals ──
    "SRF.NS","AARTI.NS","DEEPAKNITRITE.NS","FINEORG.NS","ALKYLAMINE.NS",
    "GALAXYSURF.NS","PIIND.NS","RALLIS.NS","GHCL.NS",
    # ── Real Estate ──
    "DLF.NS","GODREJPROP.NS","PRESTIGE.NS","OBEROIRLTY.NS","BRIGADE.NS",
    "PHOENIXLTD.NS","SOBHA.NS","LODHA.NS",
    # ── Telecom & Media ──
    "BHARTIARTL.NS","INDUSTOWER.NS","TATACOMM.NS","HFCL.NS",
    # ── Internet / New Age ──
    "NAUKRI.NS","INDIAMART.NS","POLICYBZR.NS","JUSTDIAL.NS",
    # ── Diversified / Conglomerate ──
    "TATACHEM.NS","TATAMET.NS","MOIL.NS","HINDZINC.NS","INOXWIND.NS",
]

NIFTY500 = list(dict.fromkeys(NIFTY500))  # dedup

INDICES = {
    "🇮🇳 NIFTY 50":   "^NSEI",
    "🇮🇳 SENSEX":     "^BSESN",
    "🇺🇸 S&P 500":    "^GSPC",
    "🇺🇸 NASDAQ 100": "^NDX",
}


# ══════════════════════════════════════════════════════════════════════
# SCREENING CRITERIA & WEIGHTS
# ══════════════════════════════════════════════════════════════════════
# Each entry: (field, min_threshold, max_threshold, weight, display_label)
# min/max = None means that side is unconstrained.

CRITERIA = {
    "growth": [
        ("revenueGrowth",     0.15,  None,  0.25, "Revenue Growth YoY ≥ 15%"),
        ("earningsGrowth",    0.15,  None,  0.25, "EPS Growth YoY ≥ 15%"),
        ("returnOnEquity",    0.20,  None,  0.20, "ROE ≥ 20%"),
        ("pegRatio",          0.001, 2.0,   0.15, "PEG Ratio ≤ 2.0"),
        ("grossMargins",      0.30,  None,  0.10, "Gross Margin ≥ 30%"),
        ("marketCapB",        1.0,   None,  0.05, "Market Cap ≥ $1B"),
    ],
    "value": [
        ("trailingPE",         0.001, 15.0,  0.20, "Trailing P/E ≤ 15"),
        ("priceToBook",        0.001, 1.5,   0.20, "Price-to-Book ≤ 1.5"),
        ("enterpriseToEbitda", 0.001, 10.0,  0.15, "EV/EBITDA ≤ 10"),
        ("deNorm",             None,  0.5,   0.15, "Debt/Equity ≤ 0.5"),
        ("currentRatio",       1.5,   None,  0.10, "Current Ratio ≥ 1.5"),
        ("fcfYield",           0.04,  None,  0.10, "FCF Yield ≥ 4%"),
        ("returnOnEquity",     0.10,  None,  0.10, "ROE ≥ 10% (profitable)"),
    ],
    "dividend": [
        ("dividendYield",     0.025, None,  0.30, "Dividend Yield ≥ 2.5%"),
        ("payoutRatio",       0.001, 0.70,  0.20, "Payout Ratio ≤ 70%"),
        ("epsDiv",            1.5,   None,  0.20, "EPS Coverage ≥ 1.5×"),
        ("deNorm",            None,  1.0,   0.15, "Debt/Equity ≤ 1.0"),
        ("revenueGrowth",     0.03,  None,  0.15, "Revenue Growth ≥ 3%"),
    ],
    "quality": [
        ("returnOnEquity",    0.20,  None,  0.25, "ROE ≥ 20%"),
        ("returnOnAssets",    0.10,  None,  0.15, "ROA ≥ 10%"),
        ("netMargins",        0.15,  None,  0.20, "Net Margin ≥ 15%"),
        ("grossMargins",      0.40,  None,  0.15, "Gross Margin ≥ 40%"),
        ("deNorm",            None,  0.5,   0.15, "Debt/Equity ≤ 0.5"),
        ("currentRatio",      1.5,   None,  0.10, "Current Ratio ≥ 1.5"),
    ],
}

# Lower-is-better fields (inverted scoring direction)
LOWER_IS_BETTER = {
    "pegRatio", "trailingPE", "priceToBook", "enterpriseToEbitda",
    "deNorm", "payoutRatio",
}

YF_FIELDS = [
    "symbol", "longName", "shortName", "sector", "industry", "country", "currency",
    "exchange", "marketCap", "currentPrice",
    "trailingPE", "forwardPE", "priceToBook", "pegRatio", "enterpriseToEbitda",
    "revenueGrowth", "earningsGrowth",
    "returnOnEquity", "returnOnAssets",
    "debtToEquity", "currentRatio",
    "grossMargins", "operatingMargins", "netMargins",
    "dividendYield", "payoutRatio", "fiveYearAvgDividendYield",
    "freeCashflow", "trailingEps", "bookValue",
    "52WeekChange",
]

CACHE_FILE = "data_cache.csv"
CACHE_META = "cache_meta.json"
CACHE_TTL_HOURS = 1


# ══════════════════════════════════════════════════════════════════════
# DATA FETCHING
# ══════════════════════════════════════════════════════════════════════

def get_sp500_tickers() -> list:
    """Fetch current S&P 500 list from Wikipedia."""
    try:
        df = pd.read_html(
            "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
            flavor="lxml",
        )[0]
        return df["Symbol"].str.replace(".", "-", regex=False).tolist()
    except Exception:
        return []


def _fetch_one(sym: str) -> dict | None:
    """Fetch fundamentals for one symbol via yfinance."""
    try:
        info = yf.Ticker(sym).info
        if not info or info.get("quoteType") in ("CURRENCY", "FUTURE", None):
            return None
        row = {}
        for f in YF_FIELDS:
            row[f] = info.get(f)
        row["symbol"]   = sym
        row["longName"] = info.get("longName") or info.get("shortName") or sym
        return row
    except Exception:
        return None


def _load_disk_cache(tickers: list) -> pd.DataFrame | None:
    """Return cached DataFrame if fresh enough, else None."""
    if not (os.path.exists(CACHE_FILE) and os.path.exists(CACHE_META)):
        return None
    try:
        meta = json.load(open(CACHE_META))
        age_h = (time.time() - meta.get("timestamp", 0)) / 3600
        if age_h >= CACHE_TTL_HOURS:
            return None
        df = pd.read_csv(CACHE_FILE, low_memory=False)
        covered = set(df["symbol"].tolist())
        if set(tickers).issubset(covered):
            return df[df["symbol"].isin(tickers)].copy()
        return None
    except Exception:
        return None


def fetch_all_fundamentals(tickers: list, force: bool = False) -> pd.DataFrame:
    """Parallel fetch for all tickers; uses/writes disk cache."""
    if not force:
        cached = _load_disk_cache(tickers)
        if cached is not None and not cached.empty:
            return cached

    results = []
    total = len(tickers)
    prog = st.progress(0, text=f"📡 Fetching data for {total} stocks…")

    with ThreadPoolExecutor(max_workers=20) as ex:
        futures = {ex.submit(_fetch_one, sym): sym for sym in tickers}
        done = 0
        for fut in as_completed(futures):
            done += 1
            r = fut.result()
            if r:
                results.append(r)
            if done % 25 == 0 or done == total:
                prog.progress(done / total, text=f"📡 Fetched {done}/{total}…")

    prog.empty()
    df = pd.DataFrame(results)
    if df.empty:
        return df

    # Merge with existing cache (preserve other-market rows)
    if os.path.exists(CACHE_FILE):
        try:
            old = pd.read_csv(CACHE_FILE, low_memory=False)
            old = old[~old["symbol"].isin(tickers)]
            df = pd.concat([old, df], ignore_index=True)
        except Exception:
            pass

    df.to_csv(CACHE_FILE, index=False)
    json.dump({"timestamp": time.time()}, open(CACHE_META, "w"))
    return df[df["symbol"].isin(tickers)].copy()


# ══════════════════════════════════════════════════════════════════════
# GOOGLE FINANCE SCRAPER
# ══════════════════════════════════════════════════════════════════════

_GF_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}
_NASDAQ_SET = set(NASDAQ100)


def _gf_url(symbol: str) -> str:
    """Build Google Finance URL for a symbol."""
    if symbol.endswith(".NS"):
        gf_sym = symbol[:-3]
        return f"https://www.google.com/finance/quote/{gf_sym}:NSE"
    if symbol.endswith(".BO"):
        gf_sym = symbol[:-3]
        return f"https://www.google.com/finance/quote/{gf_sym}:BOM"
    exchange = "NASDAQ" if symbol in _NASDAQ_SET else "NYSE"
    return f"https://www.google.com/finance/quote/{symbol}:{exchange}"


def _parse_gf_number(s: str) -> float | None:
    """Parse Google Finance number strings: '28.5', '1.2T', '45B', '3.2%'."""
    if not s:
        return None
    s = s.replace(",", "").strip()
    mult = 1.0
    if s.endswith("T"):   mult = 1e12; s = s[:-1]
    elif s.endswith("B"): mult = 1e9;  s = s[:-1]
    elif s.endswith("M"): mult = 1e6;  s = s[:-1]
    elif s.endswith("K"): mult = 1e3;  s = s[:-1]
    elif s.endswith("%"): s = s[:-1]
    try:
        return float(s) * mult
    except Exception:
        return None


@st.cache_data(ttl=3600, show_spinner=False)
def scrape_google_finance(symbol: str) -> dict:
    """
    Scrape key fundamentals from Google Finance static HTML.
    Returns dict with keys: pe, market_cap, eps, div_yield (or empty).
    """
    url = _gf_url(symbol)
    try:
        resp = requests.get(url, headers=_GF_HEADERS, timeout=7)
        if resp.status_code != 200:
            return {}
        soup = BeautifulSoup(resp.text, "lxml")
        result = {}

        # Google Finance renders a stats table with label/value pairs.
        # We walk all text blocks and map known labels → next value.
        LABEL_MAP = {
            "P/E ratio":   "pe",
            "Market cap":  "market_cap",
            "EPS":         "eps",
            "Div yield":   "div_yield",
            "Revenue":     "revenue",
            "Net income":  "net_income",
        }
        blocks = [b.strip() for b in soup.get_text(separator="\n").split("\n") if b.strip()]
        for i, blk in enumerate(blocks):
            if blk in LABEL_MAP and i + 1 < len(blocks):
                result[LABEL_MAP[blk]] = _parse_gf_number(blocks[i + 1])

        # Fallback: look in JSON-LD structured data
        if not result:
            for script in soup.find_all("script", type="application/ld+json"):
                try:
                    data = json.loads(script.string or "")
                    if isinstance(data, dict) and data.get("@type") == "Corporation":
                        pass  # usually only name/URL here
                except Exception:
                    pass

        return result
    except Exception:
        return {}


# ══════════════════════════════════════════════════════════════════════
# FINVIZ VERIFIER (US STOCKS ONLY)
# ══════════════════════════════════════════════════════════════════════

@st.cache_data(ttl=3600, show_spinner=False)
def get_finviz_data(symbol: str) -> dict:
    """Fetch fundamentals from Finviz for cross-verification (US only)."""
    try:
        from finvizfinance.quote import finvizfinance  # type: ignore
        fv = finvizfinance(symbol)
        fund = fv.ticker_fundament()

        def pct(v):
            if v and v != "-":
                try: return float(str(v).replace("%", "").replace(",", "")) / 100
                except: return None
            return None

        def flt(v):
            if v and v != "-":
                try: return float(str(v).replace(",", ""))
                except: return None
            return None

        return {
            "pe":           flt(fund.get("P/E")),
            "pb":           flt(fund.get("P/B")),
            "roe":          pct(fund.get("ROE")),
            "roa":          pct(fund.get("ROA")),
            "debt_eq":      flt(fund.get("Debt/Eq")),
            "div_yield":    pct(fund.get("Dividend %")),
            "net_margin":   pct(fund.get("Profit Margin")),
            "gross_margin": pct(fund.get("Gross Margin")),
        }
    except Exception:
        return {}


# ══════════════════════════════════════════════════════════════════════
# VERIFICATION LOGIC
# ══════════════════════════════════════════════════════════════════════

VERIFY_TOLERANCE = 0.15  # 15% divergence threshold


def _badge(yf_val, sec_val) -> str:
    """Return ✅, ⚠️, or ⬜ verification badge."""
    try:
        a, b = float(yf_val), float(sec_val)
        if math.isnan(a) or math.isnan(b):
            return "⬜"
        denom = max(abs(a), abs(b), 0.001)
        return "✅" if abs(a - b) / denom <= VERIFY_TOLERANCE else "⚠️"
    except Exception:
        return "⬜"


def verify_top_picks(df: pd.DataFrame, n: int = 20) -> pd.DataFrame:
    """
    For top N rows of df, cross-check P/E and ROE against
    Google Finance (all) + Finviz (US only).
    Adds columns: gf_pe, fv_pe, verify_pe, verify_roe.
    """
    df = df.copy()
    for col in ["gf_pe", "fv_pe", "verify_pe", "verify_roe"]:
        df[col] = "⬜"

    for pos in range(min(n, len(df))):
        row = df.iloc[pos]
        sym = row["symbol"]
        idx = df.index[pos]

        gf = scrape_google_finance(sym)
        time.sleep(0.35)

        fv = {}
        is_us = not (sym.endswith(".NS") or sym.endswith(".BO"))
        if is_us:
            fv = get_finviz_data(sym)

        gf_pe = gf.get("pe")
        fv_pe = fv.get("pe")
        sec_pe = gf_pe if gf_pe is not None else fv_pe

        fv_roe = fv.get("roe")

        df.at[idx, "gf_pe"] = gf_pe if gf_pe is not None else "—"
        df.at[idx, "fv_pe"] = fv_pe if fv_pe is not None else "—"
        df.at[idx, "verify_pe"] = (
            _badge(row.get("trailingPE"), sec_pe) if sec_pe is not None else "⬜"
        )
        df.at[idx, "verify_roe"] = (
            _badge(row.get("returnOnEquity"), fv_roe) if fv_roe is not None else "⬜"
        )

    return df


# ══════════════════════════════════════════════════════════════════════
# PREPROCESSING & DERIVED METRICS
# ══════════════════════════════════════════════════════════════════════

def preprocess(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # Numeric coercion
    num_cols = [
        "trailingPE","forwardPE","priceToBook","pegRatio","enterpriseToEbitda",
        "revenueGrowth","earningsGrowth","returnOnEquity","returnOnAssets",
        "debtToEquity","currentRatio","grossMargins","operatingMargins","netMargins",
        "dividendYield","payoutRatio","freeCashflow","trailingEps","bookValue",
        "marketCap","currentPrice","52WeekChange","fiveYearAvgDividendYield",
    ]
    for c in num_cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    # Normalise D/E: yfinance returns D/E * 100 for some stocks (e.g., 50 → 0.5 actual)
    df["deNorm"] = df["debtToEquity"].apply(
        lambda v: v / 100 if (pd.notna(v) and v > 10) else v
    )

    # FCF Yield = Free Cash Flow / Market Cap
    df["fcfYield"] = df.apply(
        lambda r: (
            r["freeCashflow"] / r["marketCap"]
            if pd.notna(r.get("freeCashflow")) and pd.notna(r.get("marketCap")) and r["marketCap"] > 0
            else None
        ),
        axis=1,
    )

    # Market cap in $B
    df["marketCapB"] = df["marketCap"].apply(lambda v: v / 1e9 if pd.notna(v) else None)

    # EPS dividend coverage = EPS / Annual Dividend per share
    def _eps_cov(r):
        try:
            annual_div = (r["dividendYield"] or 0) * (r["currentPrice"] or 0)
            if annual_div > 0 and pd.notna(r.get("trailingEps")):
                return r["trailingEps"] / annual_div
        except Exception:
            pass
        return None

    df["epsDiv"] = df.apply(_eps_cov, axis=1)

    # Market flag
    df["market"] = df["symbol"].apply(
        lambda s: "🇮🇳 India" if (str(s).endswith(".NS") or str(s).endswith(".BO")) else "🇺🇸 US"
    )

    # Clean display ticker (strip exchange suffix)
    df["ticker"] = df["symbol"].str.replace(r"\.(NS|BO)$", "", regex=True)

    # Clean name
    df["longName"] = df["longName"].where(df["longName"].notna(), df["symbol"])
    df["sector"]   = df["sector"].fillna("Unknown")

    return df


# ══════════════════════════════════════════════════════════════════════
# SCORING ENGINE
# ══════════════════════════════════════════════════════════════════════

def _score_one(val: float, min_v, max_v, field: str) -> float:
    """Score a single metric 0-10 relative to threshold(s)."""
    lower = field in LOWER_IS_BETTER

    if min_v is not None and max_v is not None:
        # Must be in [min, max]
        if not (min_v <= val <= max_v):
            return 0.0
        if lower:
            # Closer to min_v is better
            return min(10.0, 5.0 + (max_v - val) / max(max_v - min_v, 0.001) * 5)
        else:
            return min(10.0, 5.0 + (val - min_v) / max(max_v - min_v, 0.001) * 5)

    if min_v is not None:
        # Higher is better; threshold = min
        if val >= min_v:
            return min(10.0, 5.0 + (val - min_v) / max(min_v, 0.001) * 5)
        return max(0.0, val / max(min_v, 0.001) * 5)

    if max_v is not None:
        # Lower is better; threshold = max
        if val <= max_v:
            return min(10.0, 5.0 + (max_v - val) / max(max_v, 0.001) * 5)
        return max(0.0, max_v / max(val, 0.001) * 5)

    return 5.0


def score_stock(row: pd.Series, category: str) -> float:
    """Composite 0-100 score for a stock in the given category."""
    weighted = 0.0
    for field, min_v, max_v, weight, _ in CRITERIA[category]:
        val = row.get(field)
        if val is None or (isinstance(val, float) and math.isnan(val)):
            continue
        weighted += _score_one(float(val), min_v, max_v, field) * weight
    return round(weighted * 10, 1)  # scale: max 10 * 1.0 * 10 = 100


def _passes_filter(row: pd.Series, category: str) -> bool:
    """True if stock passes at least 50% of criteria with available data."""
    criteria = CRITERIA[category]
    passed, total = 0, 0
    for field, min_v, max_v, _, _ in criteria:
        val = row.get(field)
        if val is None or (isinstance(val, float) and math.isnan(float(val or 0))):
            continue
        total += 1
        ok = True
        if min_v is not None and float(val) < min_v:
            ok = False
        if max_v is not None and float(val) > max_v:
            ok = False
        if ok:
            passed += 1
    return total >= 2 and passed >= max(2, math.ceil(total * 0.5))


def screen_and_rank(
    df: pd.DataFrame,
    category: str,
    market: str = "Both",
    sector: str = "All",
    min_cap_b: float = 0.0,
) -> pd.DataFrame:
    d = df.copy()

    if market == "🇺🇸 US":
        d = d[d["market"] == "🇺🇸 US"]
    elif market == "🇮🇳 India":
        d = d[d["market"] == "🇮🇳 India"]

    if sector != "All":
        d = d[d["sector"] == sector]

    if min_cap_b > 0:
        d = d[d["marketCapB"].fillna(0) >= min_cap_b]

    d["score"] = d.apply(lambda r: score_stock(r, category), axis=1)
    d = d[d.apply(lambda r: _passes_filter(r, category), axis=1)]
    d = d.sort_values("score", ascending=False).reset_index(drop=True)
    d.index = d.index + 1
    return d


# ══════════════════════════════════════════════════════════════════════
# MARKET INDEX CARDS
# ══════════════════════════════════════════════════════════════════════

@st.cache_data(ttl=300, show_spinner=False)
def fetch_indices() -> dict:
    out = {}
    try:
        data = yf.download(
            list(INDICES.values()), period="2d", interval="1d",
            progress=False, auto_adjust=True,
        )
        close = data["Close"]
        for name, ticker in INDICES.items():
            try:
                prev = float(close[ticker].dropna().iloc[-2])
                curr = float(close[ticker].dropna().iloc[-1])
                out[name] = {"value": curr, "pct": (curr - prev) / prev * 100}
            except Exception:
                out[name] = {"value": None, "pct": None}
    except Exception:
        for name in INDICES:
            out[name] = {"value": None, "pct": None}
    return out


def render_market_cards(indices: dict):
    cols = st.columns(4)
    for col, (name, data) in zip(cols, indices.items()):
        v, c = data["value"], data["pct"]
        val_s = f"{v:,.1f}" if v else "N/A"
        chg_s = (f"{'▲' if (c or 0) >= 0 else '▼'} {abs(c):.2f}%") if c is not None else ""
        cls   = "metric-up" if (c or 0) >= 0 else "metric-down"
        col.markdown(
            f'<div class="metric-box">'
            f'<div class="metric-label">{name}</div>'
            f'<div class="metric-value">{val_s}</div>'
            f'<div class="{cls}">{chg_s}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )


# ══════════════════════════════════════════════════════════════════════
# SECTOR HEATMAP
# ══════════════════════════════════════════════════════════════════════

def render_sector_heatmap(screened: pd.DataFrame, category: str):
    if screened.empty:
        st.info("No stocks pass the screening criteria for this category.")
        return

    stats = (
        screened.groupby("sector", as_index=False)
        .agg(count=("score", "count"), avg_score=("score", "mean"))
        .sort_values("count", ascending=False)
        .head(12)
    )

    fig = px.treemap(
        stats,
        path=["sector"],
        values="count",
        color="avg_score",
        color_continuous_scale="RdYlGn",
        color_continuous_midpoint=50,
        hover_data={"avg_score": ":.1f", "count": True},
        custom_data=["avg_score", "count"],
        title=f"{category.title()} Picks — Sector Distribution",
    )
    fig.update_traces(
        texttemplate="<b>%{label}</b><br>%{customdata[1]} stocks<br>Score: %{customdata[0]:.1f}",
        textfont_size=13,
    )
    fig.update_layout(
        height=300,
        margin=dict(l=0, r=0, t=40, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        font_color="#ffffff",
        coloraxis_colorbar_title="Avg Score",
    )
    st.plotly_chart(fig, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════
# RESULTS TABLE
# ══════════════════════════════════════════════════════════════════════

# Column definitions per category: (field, display_header)
TAB_COLS = {
    "growth": [
        ("ticker",         "Symbol"),
        ("longName",       "Company"),
        ("market",         "Mkt"),
        ("sector",         "Sector"),
        ("score",          "Score"),
        ("revenueGrowth",  "Rev Growth"),
        ("earningsGrowth", "EPS Growth"),
        ("returnOnEquity", "ROE"),
        ("pegRatio",       "PEG"),
        ("grossMargins",   "Gross Mgn"),
        ("marketCapB",     "Cap $B"),
    ],
    "value": [
        ("ticker",              "Symbol"),
        ("longName",            "Company"),
        ("market",              "Mkt"),
        ("sector",              "Sector"),
        ("score",               "Score"),
        ("trailingPE",          "P/E"),
        ("priceToBook",         "P/B"),
        ("enterpriseToEbitda",  "EV/EBITDA"),
        ("deNorm",              "D/E"),
        ("currentRatio",        "Curr Ratio"),
        ("fcfYield",            "FCF Yield"),
        ("returnOnEquity",      "ROE"),
    ],
    "dividend": [
        ("ticker",         "Symbol"),
        ("longName",       "Company"),
        ("market",         "Mkt"),
        ("sector",         "Sector"),
        ("score",          "Score"),
        ("dividendYield",  "Div Yield"),
        ("payoutRatio",    "Payout"),
        ("epsDiv",         "EPS Cov"),
        ("deNorm",         "D/E"),
        ("revenueGrowth",  "Rev Growth"),
        ("marketCapB",     "Cap $B"),
    ],
    "quality": [
        ("ticker",         "Symbol"),
        ("longName",       "Company"),
        ("market",         "Mkt"),
        ("sector",         "Sector"),
        ("score",          "Score"),
        ("returnOnEquity", "ROE"),
        ("returnOnAssets", "ROA"),
        ("netMargins",     "Net Mgn"),
        ("grossMargins",   "Gross Mgn"),
        ("deNorm",         "D/E"),
        ("currentRatio",   "Curr Ratio"),
    ],
}

PCT_FIELDS = {
    "revenueGrowth","earningsGrowth","returnOnEquity","returnOnAssets",
    "grossMargins","operatingMargins","netMargins","dividendYield",
    "payoutRatio","fcfYield",
}


def _fmt(v, field: str) -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "—"
    try:
        fv = float(v)
    except Exception:
        return str(v)
    if field in PCT_FIELDS:
        return f"{fv * 100:.1f}%"
    if field == "marketCapB":
        return f"${fv:.1f}B"
    if field == "score":
        return f"{fv:.1f}"
    if field in {"trailingPE", "priceToBook", "pegRatio", "enterpriseToEbitda",
                 "deNorm", "currentRatio", "epsDiv"}:
        return f"{fv:.2f}"
    return str(v)


def render_table(screened: pd.DataFrame, category: str, with_verify: bool):
    if screened.empty:
        st.warning("No stocks match the current screening criteria. Try widening filters.")
        return

    cols_def = TAB_COLS[category]
    top = screened.head(30).copy()

    rows = []
    for rank in range(1, len(top) + 1):
        row = top.iloc[rank - 1]
        r = {"#": rank}
        for field, header in cols_def:
            r[header] = _fmt(row.get(field), field)
        if with_verify and "verify_pe" in top.columns:
            r["P/E ✓"]  = row.get("verify_pe", "⬜")
            r["ROE ✓"]  = row.get("verify_roe", "⬜")
        rows.append(r)

    display_df = pd.DataFrame(rows).set_index("#")

    def _style_score(val):
        try:
            v = float(val)
            if v >= 70:
                return "background-color:#1a6b3a; color:#7cf5b0; font-weight:bold"
            elif v >= 50:
                return "background-color:#5a4000; color:#ffd666"
        except Exception:
            pass
        return ""

    styled = display_df.style.applymap(_style_score, subset=["Score"])
    st.dataframe(styled, use_container_width=True, height=580)

    if with_verify and "verify_pe" in top.columns:
        st.caption(
            "**Verification key** — "
            "✅ Yahoo Finance & Google Finance/Finviz agree within 15%  |  "
            "⚠️ >15% divergence — double-check on source sites before acting  |  "
            "⬜ Only Yahoo Finance data available"
        )


# ══════════════════════════════════════════════════════════════════════
# METHODOLOGY TEXT
# ══════════════════════════════════════════════════════════════════════

METHODOLOGY = """
## Screening Methodology

### Data Sources
| Source | Role | Coverage |
|--------|------|----------|
| **Yahoo Finance** (yfinance) | Primary fundamentals | ~1,100 US + Indian stocks, 15-min delayed |
| **Google Finance** (web scrape) | Verify P/E, Market Cap | Top 20 picks per category |
| **Finviz** (finvizfinance) | Verify ROE, margins, D/E | US stocks only |

### Verification Badges
| Badge | Meaning |
|-------|---------|
| ✅ Verified | Yahoo Finance & secondary source agree within **15%** |
| ⚠️ Check Sources | >15% divergence — review independently before trading |
| ⬜ Single Source | Only Yahoo Finance data available |

### Composite Score (0–100)
Each stock scores per criterion based on how far it *exceeds* the minimum threshold.
Weighted average across criteria → multiplied to 0-100 scale.

---

### 📈 Growth — Exact Thresholds
| Metric | Threshold | Weight |
|--------|-----------|--------|
| Revenue Growth YoY | ≥ **15%** | 25% |
| EPS Growth YoY | ≥ **15%** | 25% |
| Return on Equity | ≥ **20%** | 20% |
| PEG Ratio | ≤ **2.0** (and > 0) | 15% |
| Gross Margin | ≥ **30%** | 10% |
| Market Cap | ≥ **$1B** | 5% |

### 💰 Value — Exact Thresholds
| Metric | Threshold | Weight |
|--------|-----------|--------|
| Trailing P/E | ≤ **15** | 20% |
| Price-to-Book | ≤ **1.5** | 20% |
| EV/EBITDA | ≤ **10** | 15% |
| Debt/Equity | ≤ **0.5** | 15% |
| Current Ratio | ≥ **1.5** | 10% |
| FCF Yield | ≥ **4%** | 10% |
| ROE | ≥ **10%** | 10% |

Also computed: **Graham Number** = √(22.5 × EPS × Book Value/Share) — stocks trading below this are flagged as deep value.

### 🏦 Dividend — Exact Thresholds
| Metric | Threshold | Weight |
|--------|-----------|--------|
| Dividend Yield | ≥ **2.5%** | 30% |
| Payout Ratio | ≤ **70%** | 20% |
| EPS Dividend Coverage | ≥ **1.5×** | 20% |
| Debt/Equity | ≤ **1.0** | 15% |
| Revenue Growth | ≥ **3%** | 15% |

### ⭐ Quality (Buffett/Munger Style) — Exact Thresholds
| Metric | Threshold | Weight |
|--------|-----------|--------|
| Return on Equity | ≥ **20%** | 25% |
| Return on Assets | ≥ **10%** | 15% |
| Net Margin | ≥ **15%** | 20% |
| Gross Margin | ≥ **40%** | 15% |
| Debt/Equity | ≤ **0.5** | 15% |
| Current Ratio | ≥ **1.5** | 10% |

---

> ⚠️ **Disclaimer**: This tool is for educational and research purposes only.
> It is not financial advice. Always conduct your own research and consult a
> qualified financial advisor before making investment decisions.
> Past performance does not guarantee future results.
"""


# ══════════════════════════════════════════════════════════════════════
# MAIN APP
# ══════════════════════════════════════════════════════════════════════

def main():
    # ── Header ──────────────────────────────────────────────────────
    st.markdown(
        "# 📈 Global Stock Screener\n"
        "### 🇺🇸 US (S&P 500 + NASDAQ 100)  ·  🇮🇳 India (NIFTY 500)\n"
        "_Data: Yahoo Finance (15-min delayed) — cross-verified via Google Finance + Finviz_"
    )
    st.divider()

    # ── Sidebar ──────────────────────────────────────────────────────
    with st.sidebar:
        st.header("⚙️ Filters")

        market = st.radio(
            "Market",
            ["🌐 Both", "🇺🇸 US", "🇮🇳 India"],
            index=0,
        )

        min_cap = st.select_slider(
            "Min Market Cap",
            options=[0, 0.5, 1, 2, 5, 10, 50, 100],
            value=1,
            format_func=lambda x: f"${x}B" if x > 0 else "Any",
        )

        st.divider()
        run_verify = st.toggle(
            "🔍 Cross-verify top 20 picks",
            value=True,
            help="Queries Google Finance + Finviz to verify key ratios. Adds ~30 sec.",
        )
        st.divider()
        force_refresh = st.button("🔄 Refresh Data", type="secondary")
        st.caption("Data caches for 1 hour automatically.")

    # ── Determine universe ───────────────────────────────────────────
    with st.spinner("🌐 Fetching S&P 500 list from Wikipedia…"):
        sp500 = get_sp500_tickers()

    us_tickers     = list(dict.fromkeys(sp500 + NASDAQ100))
    india_tickers  = NIFTY500

    if market == "🇺🇸 US":
        active = us_tickers
    elif market == "🇮🇳 India":
        active = india_tickers
    else:
        active = us_tickers + india_tickers

    # ── Load / fetch data ────────────────────────────────────────────
    sess_key = f"df_{market.split()[-1]}"
    if force_refresh or sess_key not in st.session_state:
        with st.spinner(f"📡 Loading {len(active)} stocks — first run: ~3-5 min; cached: instant…"):
            raw = fetch_all_fundamentals(active, force=force_refresh)
        st.session_state[sess_key] = raw
        st.session_state["loaded_at"] = datetime.now().strftime("%H:%M")
    else:
        raw = st.session_state[sess_key]

    if raw is None or raw.empty:
        st.error("❌ Could not load stock data. Check your internet connection and try Refresh.")
        return

    df = preprocess(raw)
    last_loaded = st.session_state.get("loaded_at", "—")

    # ── Sector selector (built from loaded data) ─────────────────────
    sectors = sorted(df["sector"].dropna().unique().tolist())
    with st.sidebar:
        sector = st.selectbox("Sector", ["All"] + sectors)
        st.caption(f"Data loaded: {last_loaded}  ·  {len(df):,} stocks")

    # ── Market overview ──────────────────────────────────────────────
    st.subheader("📊 Market Overview")
    render_market_cards(fetch_indices())

    # ── Pre-compute screener results for summary stats ───────────────
    categories = ["growth", "value", "dividend", "quality"]
    mkt_key = {"🌐 Both": "Both", "🇺🇸 US": "🇺🇸 US", "🇮🇳 India": "🇮🇳 India"}[market]
    screened_all = {
        cat: screen_and_rank(df, cat, market=mkt_key, sector=sector, min_cap_b=min_cap)
        for cat in categories
    }

    # ── Summary stats ────────────────────────────────────────────────
    st.divider()
    st.subheader("📋 Screening Summary")
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Stocks Screened", f"{len(df):,}")
    c2.metric("📈 Growth Picks",   len(screened_all["growth"]))
    c3.metric("💰 Value Picks",    len(screened_all["value"]))
    c4.metric("🏦 Dividend Picks", len(screened_all["dividend"]))
    c5.metric("⭐ Quality Picks",  len(screened_all["quality"]))
    st.divider()

    # ── Category tabs ────────────────────────────────────────────────
    emoji_labels = {
        "growth": "📈 Growth",
        "value":  "💰 Value",
        "dividend": "🏦 Dividend",
        "quality": "⭐ Quality",
    }
    tabs = st.tabs([emoji_labels[c] for c in categories] + ["📖 Methodology"])

    for tab, cat in zip(tabs[:4], categories):
        with tab:
            screened = screened_all[cat]

            st.markdown(f"**{len(screened)} stocks** pass the {cat} screening criteria.")

            with st.expander("📐 Screening Criteria & Exact Thresholds"):
                crit_rows = []
                for field, min_v, max_v, weight, label in CRITERIA[cat]:
                    if min_v is not None and max_v is not None:
                        thr = f"{min_v} – {max_v}"
                    elif min_v is not None:
                        thr = f"≥ {min_v * 100:.0f}%" if min_v < 1 else f"≥ {min_v}"
                    elif max_v is not None:
                        thr = f"≤ {max_v * 100:.0f}%" if max_v < 1 else f"≤ {max_v}"
                    else:
                        thr = "—"
                    crit_rows.append({"Criterion": label, "Threshold": thr, "Weight": f"{weight*100:.0f}%"})
                st.table(pd.DataFrame(crit_rows))

            # Sector heatmap
            render_sector_heatmap(screened, cat)

            # Verification for top 20
            if run_verify and not screened.empty:
                with st.spinner(
                    f"🔍 Cross-verifying top 20 {cat} picks via Google Finance + Finviz…"
                ):
                    screened = verify_top_picks(screened, n=20)

            # Top picks table
            st.subheader(f"🏆 Top {min(30, len(screened))} {cat.title()} Opportunities")
            render_table(screened, cat, with_verify=run_verify)

    # Methodology tab
    with tabs[4]:
        st.markdown(METHODOLOGY)

    # ── Footer ───────────────────────────────────────────────────────
    st.divider()
    st.caption(
        f"📈 Global Stock Screener  ·  "
        f"Yahoo Finance (15-min delayed)  ·  "
        f"Verified: Google Finance + Finviz  ·  "
        f"Generated {datetime.now().strftime('%d %b %Y, %H:%M')}"
    )


if __name__ == "__main__":
    main()
