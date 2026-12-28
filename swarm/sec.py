"""Reads company data and filings from the SEC, or from a saved copy."""
import json
import threading
import time
import urllib.request

from . import config, filing_text

TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"

_last_request = 0.0
_lock = threading.Lock()


def filing_url(cik, accession):
    """The SEC folder that holds every document in one filing."""
    folder = accession.replace("-", "")
    return f"https://www.sec.gov/Archives/edgar/data/{cik}/{folder}/{accession}-index.htm"


def _get_text(url, cache_name):
    """Fetch a page, storing it locally and reusing it for a day."""
    global _last_request
    path = config.CACHE_DIR / cache_name
    with _lock:
        if path.exists() and time.time() - path.stat().st_mtime < config.CACHE_MAX_AGE_SECONDS:
            return path.read_text(encoding="utf-8")
        wait = config.MIN_SECONDS_BETWEEN_REQUESTS - (time.monotonic() - _last_request)
        if wait > 0:
            time.sleep(wait)
        request = urllib.request.Request(url, headers={"User-Agent": config.sec_user_agent()})
        _last_request = time.monotonic()
        with urllib.request.urlopen(request, timeout=60) as response:
            text = response.read().decode("utf-8", errors="replace")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return text


def _get_json(url, cache_name):
    return json.loads(_get_text(url, cache_name))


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


def load_annual_report(facts, offline=False):
    """Return the company's latest 10-K as a list of numbered passages."""
    cik = int(facts["cik"])
    if offline:
        path = config.SNAPSHOT_DIR / f"CIK{cik:010d}-10K.json"
        return filing_text.Filing.from_dict(json.loads(path.read_text(encoding="utf-8")))

    recent = _get_json(SUBMISSIONS_URL.format(cik=cik), f"submissions-{cik}.json")["filings"]["recent"]
    for i, form in enumerate(recent["form"]):
        if form == "10-K":           # newest first
            accession = recent["accessionNumber"][i]
            document = recent["primaryDocument"][i]
            url = (f"https://www.sec.gov/Archives/edgar/data/{cik}/"
                   f"{accession.replace('-', '')}/{document}")
            html = _get_text(url, f"{accession}.htm")
            return filing_text.Filing(
                company=facts["entityName"], form=form, accession=accession,
                filing_date=recent["filingDate"][i], period_end=recent["reportDate"][i],
                url=url, passages=filing_text.to_passages(html))
    raise LookupError("The SEC lists no recent 10-K for this company.")
