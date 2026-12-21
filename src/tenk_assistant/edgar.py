import csv
import logging
import os
import time
from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

COMPANIES = {
    "AAPL": 320193,  # Apple
    "MSFT": 789019,  # Microsoft
    "GOOGL": 1652044,  # Alphabet
    "AVGO": 1730168,  # Broadcom
    "JPM": 19617,  # JPMorgan Chase
    "C": 831001,  # Citigroup
    "WMT": 104169,  # Walmart
    "JNJ": 200406,  # Johnson & Johnson
    "XOM": 34088,  # ExxonMobil (old CIK: 2115436 has no 10-Ks yet)
    "TSLA": 1318605,  # Tesla
}


def extract_10ks(block: dict) -> list[dict]:
    """Return every 10-K in one block of filings, newest first"""
    filings = []
    for i, form in enumerate(block["form"]):
        if form == "10-K":
            filing = {}
            filing["accession"] = block["accessionNumber"][i]
            filing["filing_date"] = block["filingDate"][i]
            filing["report_date"] = block["reportDate"][i]
            filing["document"] = block["primaryDocument"][i]
            filings.append(filing)
    return filings


def find_10k_filings(cik: int) -> list[dict]:
    """Return the latest three 10-K filings for a company, newest first"""
    cik_padded = f"{cik:010d}"
    url = f"https://data.sec.gov/submissions/CIK{cik_padded}.json"
    header = {"User-Agent": os.environ["SEC_USER_AGENT"]}
    response = httpx.get(url, headers=header, timeout=30)
    response.raise_for_status()
    data = response.json()
    recent = data["filings"]["recent"]

    filings = extract_10ks(recent)

    for page in data["filings"]["files"]:
        if len(filings) >= 3:
            break
        url = f"https://data.sec.gov/submissions/{page['name']}"
        response = httpx.get(url, headers=header, timeout=30)
        response.raise_for_status()
        block = response.json()
        filings.extend(extract_10ks(block))
        time.sleep(0.2)

    return filings[:3]


def download_content(cik: int, ticker: str, filing: dict) -> Path:
    """Downloads 10-K form for each company for each year"""
    folder = Path("data/raw/")
    folder.mkdir(parents=True, exist_ok=True)
    year = filing["report_date"][:4]
    file_path = folder / f"{ticker}_{year}.htm"

    accession = filing["accession"].replace("-", "")
    primary_document = filing["document"]
    url = (
        f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession}/{primary_document}"
    )
    response = httpx.get(
        url, headers={"User-Agent": os.environ["SEC_USER_AGENT"]}, timeout=30
    )
    response.raise_for_status()
    file_path.write_bytes(response.content)
    time.sleep(0.2)
    return file_path


def write_manifest(rows: list[dict], path: Path) -> None:
    """Writes the manifest csv file"""
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "ticker",
                "cik",
                "fiscal_year",
                "report_date",
                "filing_date",
                "accession",
                "path",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    rows = []
    for ticker, cik in COMPANIES.items():
        filings = find_10k_filings(cik)
        if len(filings) < 3:
            logger.warning("%s: only %d 10-Ks found", ticker, len(filings))

        for filing in filings:
            path = download_content(cik, ticker, filing)
            logger.info("Downloaded %s", path)

            row = {
                "ticker": ticker,
                "cik": cik,
                "fiscal_year": filing["report_date"][:4],
                "report_date": filing["report_date"],
                "filing_date": filing["filing_date"],
                "accession": filing["accession"],
                "path": path,
            }
            rows.append(row)

    folder = Path("data")
    folder.mkdir(parents=True, exist_ok=True)
    file_path = folder / "manifest.csv"

    write_manifest(rows, file_path)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
