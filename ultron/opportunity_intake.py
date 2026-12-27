"""Evidence-backed, no-cost opportunity intake and idempotent ledger allocation.

This module only reads public source feeds and creates internal research tasks.
It never contacts prospects, submits applications, spends money or publishes.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import xml.etree.ElementTree as ET
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen

from ultron.execution import ExecutionLedger
from ultron.market_intelligence import _parse_rss

USER_AGENT = "ULTRON-Opportunity-Intake/1.0 (+https://github.com/cloyboy0904360-ai/Ultron)"


@dataclass(frozen=True)
class SourceContract:
    name: str
    url: str
    terms_url: str
    usage_notes: str
    max_requests_per_run: int = 1
    minimum_interval_hours: int = 6
    freshness_hours: int = 72


SOURCE_CONTRACTS = {
    "Hacker News": SourceContract(
        name="Hacker News",
        url="https://news.ycombinator.com/rss",
        terms_url="https://news.ycombinator.com/newsguidelines",
        usage_notes=(
            "Public RSS feed. ULTRON client cap: one GET per run, one run per six hours, "
            "20-second timeout, no feed mirroring or bulk crawling. Hacker News does "
            "not publish a numeric RSS rate limit; this is a conservative client cap."
        ),
    ),
    "GitHub Search": SourceContract(
        name="GitHub Search",
        url=(
            "https://api.github.com/search/repositories?"
            + urlencode({"q": "AI automation business", "sort": "updated", "order": "desc", "per_page": 20})
        ),
        terms_url="https://docs.github.com/en/rest/search/search#search-repositories",
        usage_notes=(
            "Public GitHub REST Search API; one unauthenticated search request per run, "
            "20-second timeout. Respect GitHub's published search rate limit and response "
            "headers; stop on 403/429 rather than retrying in a loop. No scraping of the "
            "GitHub Trending HTML page."
        ),
    ),
}


def _connect(database: str | Path) -> sqlite3.Connection:
    path = Path(database)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(path), timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode = WAL")
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS opportunities (
            source_url TEXT PRIMARY KEY,
            source_name TEXT NOT NULL,
            source_terms_url TEXT NOT NULL,
            observed_at TEXT NOT NULL,
            published_at TEXT,
            title TEXT NOT NULL,
            evidence_json TEXT NOT NULL,
            eligibility TEXT NOT NULL,
            confidence REAL NOT NULL,
            estimated_effort REAL NOT NULL,
            risk TEXT NOT NULL,
            owner_stream TEXT NOT NULL,
            score REAL NOT NULL,
            allocated_pipeline_id TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    connection.execute(
        "CREATE TABLE IF NOT EXISTS source_fetch_log ("
        "source_name TEXT PRIMARY KEY,last_attempt_at TEXT NOT NULL)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS opportunities_allocation_idx "
        "ON opportunities(eligibility, allocated_pipeline_id)"
    )
    return connection


def _fetch(url: str) -> str:
    request = Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/rss+xml, application/atom+xml, application/json",
        },
    )
    try:
        with urlopen(request, timeout=20) as response:
            return response.read().decode(
                response.headers.get_content_charset() or "utf-8",
                errors="replace",
            )
    except (HTTPError, URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"Source request failed: {type(exc).__name__}") from exc


def _canonical_url(url: str) -> str:
    parts = urlsplit(url.strip())
    if parts.scheme != "https" or not parts.netloc:
        raise ValueError("Opportunity evidence URL must be an absolute HTTPS URL")
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/"), "", ""))


def _parse_published(value: str | None, *, iso: bool = False) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value) if iso else parsedate_to_datetime(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _stream_for(text: str) -> str:
    value = text.casefold()
    rules = (
        ("trucks-ai", ("trucking", "truck", "fleet", "logistics", "haulage", "transport")),
        ("builderflow-ai", ("construction", "builder", "building", "contractor", "site management")),
        ("remote-employment", ("remote job", "remote work", "employment", "hiring", "career", "vacancy")),
        ("airwise-uk", ("shark neverchange", "air purifier", "airwise uk", "affiliate product")),
        ("airwise-agency", ("sme", "small business", "workflow", "automation", "marketing", "website", "crm")),
    )
    for stream, terms in rules:
        if any(term in value for term in terms):
            return stream
    return "airwise-agency"


def _assess(item: dict[str, Any], source: SourceContract, now: datetime) -> dict[str, Any]:
    title = str(item.get("title", "")).strip()
    url = _canonical_url(str(item.get("url", "")))
    summary = str(item.get("summary", "")).strip()
    published = _parse_published(str(item.get("published", "")) or None)
    if item.get("updated_at"):
        published = _parse_published(str(item["updated_at"]), iso=True)
    evidence = {
        "source": source.name,
        "source_terms_url": source.terms_url,
        "source_usage_notes": source.usage_notes,
        "title": title,
        "summary": summary[:2000],
        "url": url,
        "published_at": published.isoformat() if published else None,
    }
    age = now - published if published else None
    if not title or not summary and len(title) < 8:
        eligibility = "INELIGIBLE_INSUFFICIENT_EVIDENCE"
    elif age is None:
        eligibility = "INELIGIBLE_UNKNOWN_DATE"
    elif age < timedelta(minutes=-5):
        eligibility = "INELIGIBLE_FUTURE_DATE"
    elif age > timedelta(hours=source.freshness_hours):
        eligibility = "INELIGIBLE_STALE"
    else:
        eligibility = "ELIGIBLE_RESEARCH"
    text = f"{title} {summary}"
    owner_stream = _stream_for(text)
    keywords = (
        "ai", "automation", "workflow", "business", "construction",
        "trucking", "logistics", "remote", "marketing", "website",
    )
    matched = sorted(term for term in keywords if term in text.casefold())
    confidence = round(min(0.95, 0.35 + 0.12 * len(matched)), 2)
    effort = 1.0 if len(matched) >= 3 else 2.0 if matched else 3.0
    risk = (
        "MEDIUM — public-source relevance and buyer intent require human validation; "
        "no outreach or application is authorised."
    )
    score = round(min(100.0, 25 + len(matched) * 10 + confidence * 20), 1)
    evidence["matched_terms"] = matched
    evidence["assessment_method"] = "deterministic_keyword_rules"
    return {
        "source_url": url,
        "source_name": source.name,
        "source_terms_url": source.terms_url,
        "observed_at": now.isoformat(),
        "published_at": published.isoformat() if published else None,
        "title": title,
        "evidence": evidence,
        "eligibility": eligibility,
        "confidence": confidence,
        "estimated_effort": effort,
        "risk": risk,
        "owner_stream": owner_stream,
        "score": score,
    }


def _reserve_source_fetch(
    connection: sqlite3.Connection,
    source: SourceContract,
    observed: datetime,
) -> bool:
    """Atomically enforce a six-hour per-source client request interval."""
    connection.execute("BEGIN IMMEDIATE")
    row = connection.execute(
        "SELECT last_attempt_at FROM source_fetch_log WHERE source_name=?",
        (source.name,),
    ).fetchone()
    if row is not None:
        previous = datetime.fromisoformat(row["last_attempt_at"])
        if observed - previous < timedelta(hours=source.minimum_interval_hours):
            connection.rollback()
            return False
        connection.execute(
            "UPDATE source_fetch_log SET last_attempt_at=? WHERE source_name=?",
            (observed.isoformat(), source.name),
        )
    else:
        connection.execute(
            "INSERT INTO source_fetch_log(source_name,last_attempt_at) VALUES(?,?)",
            (source.name, observed.isoformat()),
        )
    connection.commit()
    return True


def _read_source(
    source: SourceContract,
    body: str,
) -> list[dict[str, Any]]:
    if source.name == "Hacker News":
        return _parse_rss(body, source.name, 20)
    if source.name == "GitHub Search":
        payload = json.loads(body)
        items = payload.get("items", [])
        if not isinstance(items, list):
            raise ValueError("GitHub Search response items must be a list")
        return [
            {
                "source": source.name,
                "title": item.get("full_name", ""),
                "url": item.get("html_url", ""),
                "summary": item.get("description") or "",
                "updated_at": item.get("updated_at", ""),
            }
            for item in items
            if isinstance(item, dict) and item.get("html_url")
        ]
    raise ValueError(f"Unregistered opportunity source: {source.name}")


def _allocate(ledger: ExecutionLedger, record: dict[str, Any]) -> str:
    digest = hashlib.sha256(record["source_url"].encode()).hexdigest()[:20]
    pipeline_name = f"opportunity-{digest}"
    existing = next(
        (item for item in ledger.list_pipelines() if item["name"] == pipeline_name),
        None,
    )
    if existing:
        return str(existing["pipeline_id"])
    try:
        pipeline = ledger.create_pipeline(
            pipeline_name,
            (
                f"Research opportunity for {record['owner_stream']}: "
                f"{record['title']}. Validate source evidence and relevance only."
            ),
            [
                {
                    "department_id": "nova",
                    "objective": (
                        f"Independently validate opportunity for {record['owner_stream']}: "
                        f"{record['title']}. Do not contact anyone or make commitments."
                    ),
                    "inputs": {
                        "owner_stream": record["owner_stream"],
                        "source_url": record["source_url"],
                        "source_name": record["source_name"],
                        "evidence": record["evidence"],
                        "eligibility": record["eligibility"],
                        "confidence": record["confidence"],
                        "estimated_effort": record["estimated_effort"],
                        "risk": record["risk"],
                        "score": record["score"],
                    },
                    "required_evidence": [
                        "source_url_verified",
                        "relevance_assessment",
                        "eligibility_decision",
                        "risk_review",
                    ],
                    "external_action": False,
                }
            ],
        )
        return str(pipeline["pipeline_id"])
    except sqlite3.IntegrityError:
        # A concurrent intake run may have won the unique pipeline-name insert.
        existing = next(
            (item for item in ledger.list_pipelines() if item["name"] == pipeline_name),
            None,
        )
        if existing is None:
            raise
        return str(existing["pipeline_id"])


def discover_and_allocate(
    ledger: ExecutionLedger,
    database: str | Path,
    *,
    fetcher: Callable[[str], str] = _fetch,
    now: datetime | None = None,
    sources: dict[str, SourceContract] | None = None,
) -> dict[str, Any]:
    """Collect two permitted public sources, persist evidence and enqueue once.

    Source failures are returned per source; one failing source does not stop the
    other. A repeat run is idempotent by canonical source URL and deterministic
    pipeline name. All created tasks are internal research-only tasks.
    """
    observed = (now or datetime.now(UTC)).astimezone(UTC)
    selected = sources or SOURCE_CONTRACTS
    if len(selected) < 2:
        raise ValueError("At least two independent source adapters are required")
    result: dict[str, Any] = {
        "observed_at": observed.isoformat(),
        "sources_checked": len(selected),
        "signals_seen": 0,
        "new_opportunities": 0,
        "duplicates": 0,
        "allocated": 0,
        "source_errors": {},
    }
    connection = _connect(database)
    try:
        for name, source in selected.items():
            if source.max_requests_per_run != 1:
                raise ValueError("Each source adapter must enforce one request per run")
            if not _reserve_source_fetch(connection, source, observed):
                result["source_errors"][name] = (
                    f"Client rate cap: next request allowed after "
                    f"{source.minimum_interval_hours} hours"
                )
                continue
            try:
                raw = fetcher(source.url)
                items = _read_source(source, raw)
            except (RuntimeError, ValueError, ET.ParseError) as exc:
                result["source_errors"][name] = f"{type(exc).__name__}: {exc}"
                continue
            result["signals_seen"] += len(items)
            for item in items:
                try:
                    record = _assess(item, source, observed)
                except (TypeError, ValueError) as exc:
                    result["source_errors"].setdefault(name, f"Invalid source item: {exc}")
                    continue
                now_text = observed.isoformat()
                cursor = connection.execute(
                    """
                    INSERT OR IGNORE INTO opportunities (
                        source_url,source_name,source_terms_url,observed_at,published_at,
                        title,evidence_json,eligibility,confidence,estimated_effort,risk,
                        owner_stream,score,allocated_pipeline_id,created_at,updated_at
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        record["source_url"], record["source_name"], record["source_terms_url"],
                        record["observed_at"], record["published_at"], record["title"],
                        json.dumps(record["evidence"], sort_keys=True),
                        record["eligibility"], record["confidence"], record["estimated_effort"],
                        record["risk"], record["owner_stream"], record["score"],
                        None, now_text, now_text,
                    ),
                )
                if cursor.rowcount == 1:
                    result["new_opportunities"] += 1
                else:
                    result["duplicates"] += 1
            connection.commit()

        # Recover a prior run that persisted an eligible record but stopped before
        # recording its pipeline ID. Existing deterministic pipeline names prevent
        # duplicate ledger pipelines after a process restart.
        pending = connection.execute(
            "SELECT * FROM opportunities WHERE eligibility='ELIGIBLE_RESEARCH' "
            "AND allocated_pipeline_id IS NULL ORDER BY score DESC,source_url"
        ).fetchall()
        for row in pending:
            record = dict(row)
            record["evidence"] = json.loads(record.pop("evidence_json"))
            pipeline_id = _allocate(ledger, record)
            connection.execute(
                "UPDATE opportunities SET allocated_pipeline_id=?,updated_at=? "
                "WHERE source_url=? AND allocated_pipeline_id IS NULL",
                (pipeline_id, observed.isoformat(), record["source_url"]),
            )
            connection.commit()
            result["allocated"] += 1
    finally:
        connection.close()
    result["stored_opportunities"] = len(list_opportunities(database))
    return result


def list_opportunities(database: str | Path) -> list[dict[str, Any]]:
    connection = _connect(database)
    try:
        rows = connection.execute(
            "SELECT * FROM opportunities ORDER BY score DESC,source_url"
        ).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["evidence"] = json.loads(item.pop("evidence_json"))
            result.append(item)
        return result
    finally:
        connection.close()
