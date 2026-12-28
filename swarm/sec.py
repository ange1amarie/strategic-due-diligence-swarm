"""Reads company data from the SEC, or from a saved copy."""
import json
import time
import urllib.request

from . import config

TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"

_last_request = 0.0


def filing_url(cik, accession):
    """The SEC folder that holds every document in one filing."""
    folder = accession.replace("-", "")
    return f"https://www.sec.gov/Archives/edgar/data/{cik}/{folder}/{accession}-index.htm"


def _get_json(url, cache_name):
    """Fetch JSON, storing the response locally and reusing it for a day."""
    global _last_request
    path = config.CACHE_DIR / cache_name
    if path.exists() and time.time() - path.stat().st_mtime < config.CACHE_MAX_AGE_SECONDS:
        return json.loads(path.read_text(encoding="utf-8"))

    wait = config.MIN_SECONDS_BETWEEN_REQUESTS - (time.monotonic() - _last_request)
    if wait > 0:
        time.sleep(wait)
    request = urllib.request.Request(url, headers={"User-Agent": config.sec_user_agent()})
    _last_request = time.monotonic()
    with urllib.request.urlopen(request, timeout=30) as response:
        text = response.read().decode("utf-8")
    data = json.loads(text)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return data


def load_company(ticker, offline=False):
    """Return (facts, description of where they came from)."""
    ticker = ticker.strip().upper()
    if offline:
        if ticker not in config.SNAPSHOT_TICKERS:
            saved = ", ".join(sorted(config.SNAPSHOT_TICKERS))
            raise LookupError(f"No saved data for {ticker}. Saved companies: {saved}.")
        path = config.SNAPSHOT_DIR / f"CIK{config.SNAPSHOT_TICKERS[ticker]:010d}.json"
        return json.loads(path.read_text(encoding="utf-8")), f"saved copy: {path.name}"

    companies = _get_json(TICKERS_URL, "company_tickers.json")
    for company in companies.values():
        if company["ticker"].upper() == ticker:
            cik = int(company["cik_str"])
            url = FACTS_URL.format(cik=cik)
            return _get_json(url, f"CIK{cik:010d}.json"), url
    raise LookupError(f"The SEC's ticker list has no company with ticker {ticker}.")
