import csv

from tenk_assistant import edgar


def fake_find_10k_filings(cik):
    filing = {}
    filing["accession"] = f"acc-{cik}"
    filing["filing_date"] = "9998"
    filing["report_date"] = "9999"
    filing["document"] = ""
    return [filing]


def fake_download_content(cik, ticker, filing):
    return f"data/raw/{ticker}"


def test_main_writes_one_row_per_filing(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(edgar, "COMPANIES", {"AAA": 1, "BBB": 2})
    monkeypatch.setattr(edgar, "find_10k_filings", fake_find_10k_filings)
    monkeypatch.setattr(edgar, "download_content", fake_download_content)

    edgar.main()

    with open("data/manifest.csv", newline="") as f:
        rows = list(csv.DictReader(f))

        assert len(rows) == 2
        assert rows[0]["ticker"] == "AAA"
        assert rows[0]["cik"] == "1"
        assert rows[0]["fiscal_year"] == "9999"
        assert rows[0]["accession"] == "acc-1"
        assert rows[1]["ticker"] == "BBB"
        assert rows[1]["cik"] == "2"
        assert rows[1]["fiscal_year"] == "9999"
        assert rows[1]["accession"] == "acc-2"
