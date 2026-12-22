import csv

from tenk_assistant import edgar


class FakeResponse:
    def __init__(self, data):
        self.data = data

    def json(self):
        return self.data

    def raise_for_status(self):
        pass


def make_block(forms: list[str]) -> dict:
    block = {
        "form": forms,
        "accessionNumber": [],
        "filingDate": [],
        "reportDate": [],
        "primaryDocument": [],
    }
    for i in range(len(forms)):
        block["accessionNumber"].append(f"acc-{i}")
        block["filingDate"].append("9999")
        block["reportDate"].append("9998")
        block["primaryDocument"].append("")

    return block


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


def test_page_search_opens_older_page(monkeypatch):
    calls = []
    main_page = {
        "filings": {
            "recent": make_block(["10-K", "10-Q", "10-K"]),
            "files": [{"name": "older.json"}],
        }
    }

    older_page = make_block(["10-K", "10-Q", "10-K"])

    def fake_get(url, headers, timeout):
        calls.append(url)
        if url.endswith("older.json"):
            return FakeResponse(older_page)
        else:
            return FakeResponse(main_page)

    monkeypatch.setattr(edgar.httpx, "get", fake_get)
    monkeypatch.setattr(edgar.time, "sleep", lambda seconds: None)
    monkeypatch.setenv("SEC_USER_AGENT", "test")

    result = edgar.find_10k_filings(19617)

    assert len(result) == 3
    assert len(calls) == 2
    assert calls[1].endswith("older.json")


def test_page_search_stops_at_three(monkeypatch):
    calls = []
    main_page = {
        "filings": {
            "recent": make_block(["10-K", "10-K", "10-K"]),
            "files": [{"name": "older.json"}],
        }
    }

    older_page = make_block(["10-K", "10-Q", "10-K"])

    def fake_get(url, headers, timeout):
        calls.append(url)
        if url.endswith("older.json"):
            return FakeResponse(older_page)
        else:
            return FakeResponse(main_page)

    monkeypatch.setattr(edgar.httpx, "get", fake_get)
    monkeypatch.setattr(edgar.time, "sleep", lambda seconds: None)
    monkeypatch.setenv("SEC_USER_AGENT", "test")

    result = edgar.find_10k_filings(320193)
    assert len(result) == 3
    assert len(calls) == 1
