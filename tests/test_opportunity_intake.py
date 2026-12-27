from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

from ultron.execution import ExecutionLedger
from ultron.opportunity_intake import (
    SOURCE_CONTRACTS,
    discover_and_allocate,
    list_opportunities,
)


def test_two_free_source_contracts_document_terms_limits_and_freshness():
    assert {"Hacker News", "GitHub Search"} <= set(SOURCE_CONTRACTS)
    for contract in SOURCE_CONTRACTS.values():
        assert contract.terms_url.startswith("https://")
        assert contract.max_requests_per_run >= 1
        assert contract.freshness_hours > 0
        assert contract.url.startswith("https://")


def test_discovery_persists_evidence_and_allocates_to_owner_streams(tmp_path):
    now = datetime(2026, 12, 27, 9, 0, tzinfo=UTC)
    hn = """<rss><channel><item>
      <title>AI workflow automation for UK construction teams</title>
      <link>https://news.example/story-1</link>
      <description>Construction teams explore AI automation.</description>
      <pubDate>Sun, 27 Dec 2026 08:30:00 GMT</pubDate>
    </item></channel></rss>"""
    gh = json.dumps({"items": [{
        "full_name": "example/trucking-ai",
        "html_url": "https://github.com/example/trucking-ai",
        "description": "AI for UK trucking and logistics",
        "updated_at": "2026-12-27T08:45:00Z",
    }]})

    def fetcher(url: str) -> str:
        return hn if "news.ycombinator.com" in url else gh

    ledger = ExecutionLedger(tmp_path / "ledger.sqlite3")
    result = discover_and_allocate(
        ledger,
        tmp_path / "opportunities.sqlite3",
        fetcher=fetcher,
        now=now,
    )

    assert result["sources_checked"] == 2
    assert result["source_errors"] == {}
    rows = list_opportunities(tmp_path / "opportunities.sqlite3")
    assert len(rows) == 2
    required = {
        "source_url", "observed_at", "evidence", "eligibility",
        "confidence", "estimated_effort", "risk", "owner_stream",
        "score", "allocated_pipeline_id",
    }
    assert required <= set(rows[0])
    assert {row["owner_stream"] for row in rows} <= {
        "builderflow-ai", "trucks-ai", "airwise-agency", "airwise-uk",
        "remote-employment",
    }
    assert all(row["allocated_pipeline_id"] for row in rows)
    assert len(ledger.list_pipelines()) == 2


def test_repeat_discovery_deduplicates_and_does_not_create_duplicate_pipelines(tmp_path):
    now = datetime(2026, 12, 27, 9, 0, tzinfo=UTC)
    hn = """<rss><channel><item>
      <title>AI automation for small business</title>
      <link>https://news.example/repeat</link>
      <description>SME workflow and marketing.</description>
      <pubDate>Sun, 27 Dec 2026 08:30:00 GMT</pubDate>
    </item></channel></rss>"""
    gh = json.dumps({"items": []})
    def fetcher(url: str) -> str:
        return hn if "news.ycombinator.com" in url else gh

    ledger = ExecutionLedger(tmp_path / "ledger.sqlite3")
    db = tmp_path / "opportunities.sqlite3"
    first = discover_and_allocate(ledger, db, fetcher=fetcher, now=now)
    second = discover_and_allocate(ledger, db, fetcher=fetcher, now=now + timedelta(hours=6))

    assert first["new_opportunities"] == 1
    assert second["new_opportunities"] == 0
    assert second["duplicates"] == 1
    assert len(list_opportunities(db)) == 1
    assert len(ledger.list_pipelines()) == 1


def test_stale_items_are_persisted_but_not_allocated(tmp_path):
    now = datetime(2026, 12, 27, 9, 0, tzinfo=UTC)
    old = now - timedelta(days=5)
    hn = f"""<rss><channel><item>
      <title>AI workflow automation</title>
      <link>https://news.example/old</link>
      <description>Old signal</description>
      <pubDate>{old.strftime('%a, %d %b %Y %H:%M:%S GMT')}</pubDate>
    </item></channel></rss>"""
    def fetcher(url: str) -> str:
        return hn if "news.ycombinator.com" in url else json.dumps({"items": []})

    ledger = ExecutionLedger(tmp_path / "ledger.sqlite3")
    result = discover_and_allocate(
        ledger, tmp_path / "opportunities.sqlite3", fetcher=fetcher, now=now
    )
    row = list_opportunities(tmp_path / "opportunities.sqlite3")[0]
    assert result["new_opportunities"] == 1
    assert row["eligibility"] == "INELIGIBLE_STALE"
    assert row["allocated_pipeline_id"] is None
    assert ledger.list_pipelines() == []


def test_source_failure_is_visible_and_does_not_prevent_other_source(tmp_path):
    hn = """<rss><channel><item>
      <title>AI automation workflow</title>
      <link>https://news.example/ok</link>
      <description>Useful signal</description>
      <pubDate>Sun, 27 Dec 2026 08:30:00 GMT</pubDate>
    </item></channel></rss>"""
    def fetcher(url: str) -> str:
        if "news.ycombinator.com" in url:
            return hn
        raise RuntimeError("rate limited")

    ledger = ExecutionLedger(tmp_path / "ledger.sqlite3")
    result = discover_and_allocate(
        ledger, tmp_path / "opportunities.sqlite3",
        fetcher=fetcher, now=datetime(2026, 12, 27, 9, 0, tzinfo=UTC)
    )
    assert "GitHub Search" in result["source_errors"]
    assert result["new_opportunities"] == 1
    assert len(ledger.list_pipelines()) == 1

def test_keyword_routing_covers_all_five_approved_streams():
    from ultron.opportunity_intake import _stream_for

    assert _stream_for("AI trucking fleet logistics") == "trucks-ai"
    assert _stream_for("construction contractor workflow") == "builderflow-ai"
    assert _stream_for("remote job career vacancy") == "remote-employment"
    assert _stream_for("Shark NeverChange5 air purifier") == "airwise-uk"
    assert _stream_for("SME website marketing automation") == "airwise-agency"

def test_source_rate_cap_is_persisted_and_enforced(tmp_path):
    now = datetime(2026, 12, 27, 9, 0, tzinfo=UTC)
    calls = []

    def fetcher(url: str) -> str:
        calls.append(url)
        return """<rss><channel /></rss>""" if "news.ycombinator.com" in url else json.dumps({"items": []})

    ledger = ExecutionLedger(tmp_path / "ledger.sqlite3")
    db = tmp_path / "opportunities.sqlite3"
    discover_and_allocate(ledger, db, fetcher=fetcher, now=now)
    second = discover_and_allocate(
        ledger, db, fetcher=fetcher, now=now + timedelta(hours=1)
    )

    assert len(calls) == 2
    assert "Client rate cap" in second["source_errors"]["Hacker News"]
    assert "Client rate cap" in second["source_errors"]["GitHub Search"]
