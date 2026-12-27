"""Free, read-only UK public vacancy discovery for NOVA.

The first adapter uses the GOV.UK Find a job public search and its public
JobPosting detail pages. It never logs in, submits forms, or contacts employers.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections.abc import Callable
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from typing import Any

from ultron.github_queue import GitHubQueue

SOURCE_NAME = "GOV.UK Find a job"
SOURCE_MARKER = "<!-- ULTRON_DISCOVERY_SOURCE: govuk-find-a-job -->"
SEARCH_URLS = (
    "https://www.jobs.service.gov.uk/jobs/search?keywords=remote",
    "https://www.jobs.service.gov.uk/jobs/search?keywords=work%20from%20home",
)
ALLOWED_HOST = "www.jobs.service.gov.uk"
ALLOWED_HOSTS = frozenset({ALLOWED_HOST, "devitjobs.uk", "www.devitjobs.uk"})
RSS_FEED_URL = "https://devitjobs.uk/job_feed.xml"
RSS_SOURCE_NAME = "DevITjobs UK public feed"
RSS_SOURCE_MARKER = "<!-- ULTRON_DISCOVERY_SOURCE: devitjobs-uk -->"
MAX_RESPONSE_BYTES = 2_000_000
MAX_FEED_BYTES = 10_000_000
MAX_DETAIL_PAGES = 8
MAX_NEW_ISSUES = 5
USER_AGENT = "ULTRON-NOVA-public-job-discovery/1.0 (read-only; contact: repository owner)"


class _AnchorParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.hrefs: list[str] = []
        self.input_names: list[str] = []
        self.form_actions: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag.lower() == "a":
            href = values.get("href")
            if href:
                self.hrefs.append(href)
        elif tag.lower() == "input" and values.get("name"):
            self.input_names.append(values["name"])
        elif tag.lower() == "form":
            self.form_actions.append(values.get("action", ""))


class _JsonLdParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._active = False
        self._parts: list[str] = []
        self.blocks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "script":
            values = {key.lower(): value for key, value in attrs}
            if (values.get("type") or "").lower() == "application/ld+json":
                self._active = True
                self._parts = []

    def handle_data(self, data: str) -> None:
        if self._active:
            self._parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "script" and self._active:
            self.blocks.append("".join(self._parts))
            self._active = False
            self._parts = []


class _JobPageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.skip_depth = 0
        self.capture: str | None = None
        self.h1_parts: list[str] = []
        self.title_parts: list[str] = []
        self.paragraphs: list[str] = []
        self._current: list[str] = []
        self.text_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in {"script", "style", "nav", "header", "footer", "noscript"}:
            self.skip_depth += 1
        if self.skip_depth:
            return
        if tag in {"h1", "title", "p", "li"}:
            self.capture = tag
            self._current = []

    def handle_data(self, data: str) -> None:
        if self.skip_depth:
            return
        value = " ".join(data.split())
        if not value:
            return
        self.text_parts.append(value)
        if self.capture:
            self._current.append(value)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in {"script", "style", "nav", "header", "footer", "noscript"} and self.skip_depth:
            self.skip_depth -= 1
            return
        if self.skip_depth:
            return
        if tag == self.capture:
            value = " ".join(self._current).strip()
            if value and tag == "h1":
                self.h1_parts.append(value)
            elif value and tag == "title":
                self.title_parts.append(value)
            elif value and tag == "p":
                self.paragraphs.append(value)
            self.capture = None
            self._current = []


class _TextParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        value = " ".join(data.split())
        if value:
            self.parts.append(value)


def _plain_text(value: Any, limit: int = 12000) -> str:
    parser = _TextParser()
    parser.feed(str(value or ""))
    return " ".join(parser.parts)[:limit]


def _job_postings(value: Any):
    if isinstance(value, list):
        for item in value:
            yield from _job_postings(item)
    elif isinstance(value, dict):
        kind = value.get("@type", [])
        if isinstance(kind, str):
            kind = [kind]
        if "JobPosting" in kind:
            yield value
        graph = value.get("@graph")
        if graph is not None:
            yield from _job_postings(graph)


def extract_job_links(page_html: str, page_url: str) -> list[str]:
    """Return only unique canonical vacancy links on the official GOV.UK host."""
    parser = _AnchorParser()
    parser.feed(page_html)
    found: list[str] = []
    for href in parser.hrefs:
        absolute = urllib.parse.urljoin(page_url, href)
        parsed = urllib.parse.urlsplit(absolute)
        if (
            parsed.scheme != "https"
            or parsed.hostname != ALLOWED_HOST
            or parsed.username
            or parsed.password
            or parsed.path.rstrip("/") == "/jobs/search"
            or not re.fullmatch(r"/jobs/[A-Za-z0-9-]+/?", parsed.path)
        ):
            continue
        canonical = urllib.parse.urlunsplit(("https", ALLOWED_HOST, parsed.path.rstrip("/"), "", ""))
        if canonical not in found:
            found.append(canonical)
    return found[:MAX_DETAIL_PAGES]


def _as_text(value: Any, default: str = "") -> str:
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, dict):
        return str(value.get("name") or value.get("value") or default).strip()
    if isinstance(value, list):
        return "; ".join(filter(None, (_as_text(item) for item in value))).strip()
    return default


def _country_text(value: Any) -> str:
    text = _as_text(value)
    if not text and isinstance(value, dict):
        text = _as_text(value.get("addressCountry"))
    return text


def _money_minor(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    if not amount.is_finite() or amount < 0:
        return None
    return int((amount * 100).quantize(Decimal(1)))


def _salary(posting: dict[str, Any]) -> tuple[str, int | None, int | None, str]:
    salary = posting.get("baseSalary")
    if not isinstance(salary, dict):
        return "GBP", None, None, "Not stated"
    currency = str(salary.get("currency") or "GBP").upper()
    if currency not in {"GBP", "EUR", "USD"}:
        currency = "GBP"
    value = salary.get("value", salary)
    if not isinstance(value, dict):
        value = {"value": value}
    minimum = _money_minor(value.get("minValue", value.get("value")))
    maximum = _money_minor(value.get("maxValue", value.get("value")))
    basis = _as_text(value.get("unitText"), "Not stated")
    return currency, minimum, maximum, basis


def _parse_visible_job_page(
    page_html: str, source_url: str, captured_at: str | None
) -> dict[str, Any] | None:
    parser = _JobPageParser()
    parser.feed(page_html)
    title = (parser.h1_parts or parser.title_parts or [""])[0]
    description = " ".join(parser.paragraphs or parser.text_parts)[:12000]
    if not title or not description:
        return None
    employer = "Employer not stated"
    for paragraph in parser.paragraphs:
        match = re.search(r"(?:employer|organisation|organization|company)\s*[:\-]\s*(.{2,100})", paragraph, re.IGNORECASE)
        if match:
            employer = match.group(1).strip(" .")
            break
    full_text = f"{title} {description}".lower()
    if any(term in full_text for term in ("fully remote", "work from home", "home based", "home-based", "remote working", "remote role", "remote position")):
        remote_status = "remote"
    elif any(term in full_text for term in ("office based", "on-site", "onsite", "must work at")):
        remote_status = "onsite"
    else:
        remote_status = "unknown"
    if "uk applicants" in full_text or "united kingdom" in full_text:
        eligibility = "UK applicants may apply; verify exact eligibility in the advert"
    else:
        eligibility = "Not stated in the public advert"
    amounts = re.findall(r"£\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)", description)
    pay_values = [_money_minor(value.replace(",", "")) for value in amounts[:2]]
    pay_values = [value for value in pay_values if value is not None]
    pay_min = min(pay_values) if pay_values else None
    pay_max = max(pay_values) if pay_values else None
    lower_text = description.lower()
    pay_basis = "HOUR" if "per hour" in lower_text or "hourly" in lower_text else (
        "YEAR" if "per year" in lower_text or "annual" in lower_text else "Not stated"
    )
    identity = hashlib.sha256(source_url.encode("utf-8")).hexdigest()[:20]
    risks = ["PHONE_COMPATIBILITY_NOT_STATED", "PAYOUT_TIMING_NOT_STATED"]
    if not pay_values:
        risks.append("PAY_NOT_STATED")
    if eligibility.startswith("Not stated"):
        risks.append("UK_ELIGIBILITY_NOT_STATED")
    return {
        "opportunity_id": f"govuk-find-a-job-{identity}",
        "source_url": source_url,
        "captured_at": captured_at or dt.datetime.now(dt.UTC).isoformat(),
        "platform": SOURCE_NAME,
        "employer": employer,
        "title": title,
        "description": description,
        "eligibility": eligibility,
        "remote_status": remote_status,
        "device_requirements": "Smartphone compatibility not stated in the public advert; confirm before applying.",
        "pay_currency": "GBP",
        "pay_min_minor": pay_min,
        "pay_max_minor": pay_max,
        "pay_basis": pay_basis,
        "payout_timing": "Not stated in the public advert; confirm before applying",
        "deadline": "Not stated",
        "evidence_excerpt": description[:600],
        "verification_status": "PARTIAL",
        "risk_flags": risks,
    }


def parse_job_posting(
    page_html: str,
    source_url: str,
    captured_at: str | None = None,
) -> dict[str, Any] | None:
    """Convert a trusted GOV.UK JobPosting JSON-LD block to public metadata."""
    parsed_url = urllib.parse.urlsplit(source_url)
    if (
        parsed_url.scheme != "https"
        or parsed_url.hostname != ALLOWED_HOST
        or not re.fullmatch(r"/jobs/[A-Za-z0-9-]+/?", parsed_url.path)
    ):
        return None
    parser = _JsonLdParser()
    parser.feed(page_html)
    posting = None
    for block in parser.blocks:
        try:
            decoded = json.loads(block)
        except (json.JSONDecodeError, TypeError):
            continue
        posting = next(_job_postings(decoded), None)
        if posting is not None:
            break
    if posting is None:
        return _parse_visible_job_page(page_html, source_url, captured_at)

    title = _as_text(posting.get("title"))
    organisation = _as_text(posting.get("hiringOrganization"))
    description = _plain_text(posting.get("description"))
    if not title or not organisation or not description:
        return None

    remote_marker = _as_text(posting.get("jobLocationType")).upper()
    remote_text = f"{title} {description}".lower()
    if "TELECOMMUTE" in remote_marker or any(
        phrase in remote_text for phrase in ("fully remote", "work from home", "home based", "remote working")
    ):
        remote_status = "remote"
    elif any(phrase in remote_text for phrase in ("office based", "on-site", "onsite", "must work at")):
        remote_status = "onsite"
    else:
        remote_status = "unknown"

    eligibility_raw = posting.get("applicantLocationRequirements")
    if isinstance(eligibility_raw, list):
        eligibility_values = [_country_text(item) for item in eligibility_raw]
    else:
        eligibility_values = [_country_text(eligibility_raw)]
    eligibility_values = [item for item in eligibility_values if item]
    eligibility = (
        "Applicants based in the United Kingdom"
        if any(item.lower() in {"united kingdom", "uk", "gb"} for item in eligibility_values)
        else ("Applicants in " + "; ".join(eligibility_values) if eligibility_values
              else "Not stated in the public advert")
    )

    currency, pay_min, pay_max, pay_basis = _salary(posting)
    risk_flags = ["PHONE_COMPATIBILITY_NOT_STATED", "PAYOUT_TIMING_NOT_STATED"]
    if not posting.get("baseSalary"):
        risk_flags.append("PAY_NOT_STATED")
    if not eligibility_values:
        risk_flags.append("UK_ELIGIBILITY_NOT_STATED")
    deadline = _as_text(posting.get("validThrough"), "Not stated")
    excerpt = description[:600]
    identity = hashlib.sha256(source_url.encode("utf-8")).hexdigest()[:20]
    return {
        "opportunity_id": f"govuk-find-a-job-{identity}",
        "source_url": source_url,
        "captured_at": captured_at or dt.datetime.now(dt.UTC).isoformat(),
        "platform": SOURCE_NAME,
        "employer": organisation,
        "title": title,
        "description": description,
        "eligibility": eligibility,
        "remote_status": remote_status,
        "device_requirements": "Smartphone compatibility not stated in the public advert; confirm before applying.",
        "pay_currency": currency,
        "pay_min_minor": pay_min,
        "pay_max_minor": pay_max,
        "pay_basis": pay_basis,
        "payout_timing": "Not stated in the public advert; confirm before applying",
        "deadline": deadline,
        "evidence_excerpt": excerpt,
        "verification_status": "PARTIAL",
        "risk_flags": risk_flags,
    }



def _xml_field(item: ET.Element, *names: str) -> str:
    wanted = {name.lower() for name in names}
    for element in item.iter():
        local = element.tag.rsplit("}", 1)[-1].lower()
        if local in wanted:
            value = (element.attrib.get("href") or " ".join("".join(element.itertext()).split())).strip()
            if value:
                return value
    return ""


def parse_rss_feed(
    feed_xml: str, captured_at: str | None = None, stats: dict[str, Any] | None = None
) -> list[dict[str, Any]]:
    """Parse a public UK jobs RSS/Atom feed into conservative screening records."""
    try:
        root = ET.fromstring(feed_xml)
    except ET.ParseError:
        return []
    records: list[dict[str, Any]] = []
    entries = [item for item in root.iter() if item.tag.rsplit("}", 1)[-1].lower() in {"item", "entry", "job"}]
    if stats is not None:
        stats["rss_entry_count"] = len(entries)
        stats["rss_sample_titles"] = []
    for item in entries:
        if item.tag.rsplit("}", 1)[-1].lower() not in {"item", "entry", "job"}:
            continue
        title = _xml_field(item, "title", "jobtitle")
        link = _xml_field(item, "link", "url", "joburl")
        if stats is not None and title and len(stats["rss_sample_titles"]) < 5:
            stats["rss_sample_titles"].append(title)
        description = _plain_text(_xml_field(item, "description", "jobdescription", "summary", "encoded", "content"))
        if not title or not description or not link:
            continue
        parsed = urllib.parse.urlsplit(link)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            continue
        source_url = urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, "", ""))
        full_text = f"{title} {description}".lower()
        if not any(term in full_text for term in ("remote", "work from home", "home based", "home-based")):
            continue
        employer = _xml_field(item, "company", "hiringOrganization", "employer") or "Employer not stated"
        salary = _xml_field(item, "salary", "baseSalary")
        amounts = re.findall(r"£\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)", salary)
        pay_values = [_money_minor(value.replace(",", "")) for value in amounts[:2]]
        pay_values = [value for value in pay_values if value is not None]
        pay_min = min(pay_values) if pay_values else None
        pay_max = max(pay_values) if pay_values else None
        basis_text = f"{salary} {description}".lower()
        pay_basis = "HOUR" if "per hour" in basis_text or "hourly" in basis_text else (
            "YEAR" if "per year" in basis_text or "annual" in basis_text else "Not stated"
        )
        uk_mentioned = any(term in full_text for term in (" united kingdom", " uk ", "uk-based", "uk based"))
        eligibility = (
            "UK applicants may be eligible; confirm the advertised restrictions"
            if uk_mentioned else "Not stated in the public feed"
        )
        identity = _xml_field(item, "guid", "id") or source_url
        digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
        records.append({
            "opportunity_id": f"devitjobs-uk-{digest}",
            "source_url": source_url,
            "captured_at": captured_at or dt.datetime.now(dt.UTC).isoformat(),
            "platform": RSS_SOURCE_NAME,
            "employer": employer,
            "title": title,
            "description": description[:12000],
            "eligibility": eligibility,
            "remote_status": "remote",
            "device_requirements": "Smartphone compatibility not stated in the public feed; confirm before applying.",
            "pay_currency": "GBP",
            "pay_min_minor": pay_min,
            "pay_max_minor": pay_max,
            "pay_basis": pay_basis,
            "payout_timing": "Not stated in the public feed; confirm before applying",
            "deadline": _xml_field(item, "validThrough", "deadline") or "Not stated",
            "evidence_excerpt": description[:600],
            "verification_status": "PARTIAL",
            "risk_flags": [
                "PHONE_COMPATIBILITY_NOT_STATED",
                "PAYOUT_TIMING_NOT_STATED",
                "SOURCE_IS_THIRD_PARTY_AGGREGATOR",
            ] + ([] if pay_values else ["PAY_NOT_STATED"])
              + ([] if uk_mentioned else ["UK_ELIGIBILITY_NOT_STATED"]),
        })
    return records


def fetch_public_page(url: str) -> str:
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
        raise ValueError("public source URL is outside the allowlisted host")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html, application/rss+xml, application/atom+xml, application/xml"})
    allowed_redirect_hosts = {parsed.hostname}
    if parsed.hostname in {"devitjobs.uk", "www.devitjobs.uk"}:
        allowed_redirect_hosts.update({"devitjobs.uk", "www.devitjobs.uk"})

    class SameHostRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            target = urllib.parse.urlsplit(newurl)
            if target.scheme != "https" or target.hostname not in allowed_redirect_hosts:
                raise urllib.error.HTTPError(newurl, code, "redirect outside allowlisted source", headers, fp)
            return super().redirect_request(req, fp, code, msg, headers, newurl)

    opener = urllib.request.build_opener(SameHostRedirect)
    try:
        with opener.open(request, timeout=12) as response:
            if response.status != 200:
                raise RuntimeError(f"public source returned HTTP {response.status}")
            byte_limit = MAX_FEED_BYTES if parsed.hostname in {"devitjobs.uk", "www.devitjobs.uk"} else MAX_RESPONSE_BYTES
            body = response.read(byte_limit + 1)
            if len(body) > byte_limit:
                raise RuntimeError(f"public source response exceeded the {byte_limit} byte safety limit")
            charset = response.headers.get_content_charset() or "utf-8"
            return body.decode(charset, errors="replace")
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"public source returned HTTP {exc.code}") from None


def discover_records(
    fetcher: Callable[[str], str] = fetch_public_page,
    stats: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Fetch a small bounded set of public search results and structured details."""
    metrics = stats if stats is not None else {}
    metrics.update({"search_pages_succeeded": 0, "job_links_found": 0,
                    "detail_pages_fetched": 0, "job_postings_parsed": 0,
                    "remote_records": 0, "rss_feed_succeeded": 0,
                    "rss_records_parsed": 0, "rss_feed_error": "", "rss_entry_count": 0, "rss_sample_titles": [],
                    "search_input_names": [], "search_form_actions": [],
                    "sample_parsed": []})
    seen: set[str] = set()
    records: list[dict[str, Any]] = []
    successful_searches = 0
    for search_url in SEARCH_URLS:
        try:
            search_html = fetcher(search_url)
            successful_searches += 1
            metrics["search_pages_succeeded"] += 1
            page_parser = _AnchorParser()
            page_parser.feed(search_html)
            metrics["search_input_names"] = sorted(set(metrics["search_input_names"] + page_parser.input_names))
            metrics["search_form_actions"] = sorted(set(metrics["search_form_actions"] + page_parser.form_actions))
        except (OSError, RuntimeError, ValueError):
            continue
        links = extract_job_links(search_html, search_url)
        metrics["job_links_found"] += len(links)
        for detail_url in links:
            if detail_url in seen:
                continue
            seen.add(detail_url)
            try:
                detail_html = fetcher(detail_url)
                metrics["detail_pages_fetched"] += 1
            except (OSError, RuntimeError, ValueError):
                continue
            record = parse_job_posting(detail_html, detail_url)
            if record:
                metrics["job_postings_parsed"] += 1
                if len(metrics["sample_parsed"]) < 8:
                    metrics["sample_parsed"].append({"title": record["title"], "remote_status": record["remote_status"]})
            if record and record["remote_status"] == "remote":
                records.append(record)
                metrics["remote_records"] += 1
    rss_success = False
    try:
        feed_xml = fetcher(RSS_FEED_URL)
        rss_success = True
        if stats is not None:
            stats["rss_feed_succeeded"] = 1
            stats["rss_records_parsed"] = 0
        feed_records = parse_rss_feed(feed_xml, stats=stats)
        records.extend(feed_records)
        if stats is not None:
            stats["rss_records_parsed"] = len(feed_records)
            stats["remote_records"] += len(feed_records)
    except (OSError, RuntimeError, ValueError) as exc:
        if stats is not None:
            stats["rss_feed_succeeded"] = 0
            stats["rss_records_parsed"] = 0
            stats["rss_feed_error"] = f"{type(exc).__name__}: {str(exc)[:160]}"
    if successful_searches == 0 and not rss_success:
        raise RuntimeError("all configured public job sources failed; discovery did not run")
    unique: dict[str, dict[str, Any]] = {}
    for record in records:
        unique.setdefault(record["opportunity_id"], record)
    return list(unique.values())


def _task_body(record: dict[str, Any]) -> str:
    task = {"operation": "screen_employment_opportunity", "input": {"record": record}}
    fence = chr(96) * 3
    is_rss = record["platform"] == RSS_SOURCE_NAME
    source_marker = RSS_SOURCE_MARKER if is_rss else SOURCE_MARKER
    source_description = (
        "Public vacancy metadata collected from the DevITjobs UK public XML feed. "
        if is_rss else "Public vacancy metadata collected from the official GOV.UK Find a job service. "
    )
    return (
        source_marker + "\n"
        + "<!-- NOVA_OPPORTUNITY_ID: " + record["opportunity_id"] + " -->\n"
        + source_description
        + "This is a screening record only; no application or employer contact is authorised.\n\n"
        + fence + "ultron-task\n"
        + json.dumps(task, ensure_ascii=False, separators=(",", ":"))
        + "\n" + fence
    )

def queue_and_screen(records: list[dict[str, Any]], queue: GitHubQueue, limit: int = MAX_NEW_ISSUES) -> dict[str, Any]:
    """Create deduplicated public dashboard issues and run NOVA's safe screen."""
    from ultron.worker import AgentWorker

    if type(limit) is not int or not 1 <= limit <= MAX_NEW_ISSUES:
        raise ValueError(f"limit must be between 1 and {MAX_NEW_ISSUES}")
    created = 0
    duplicates = 0
    outcomes: list[dict[str, Any]] = []
    for record in records:
        if created >= limit:
            break
        issue = queue.find_opportunity_issue(record["opportunity_id"])
        if issue:
            duplicates += 1
            continue
        title = f"[NOVA] {record['title'][:150]} — {record['opportunity_id']}"
        issue = queue.create_issue(
            title=title,
            body=_task_body(record),
            labels=["agent:nova", "status:ready"],
        )
        created += 1
        result = AgentWorker("REVENUE", queue).run_once(
            dry_run=False, issue_number=issue["number"]
        )
        outcomes.append({"issue": issue["number"], **result})
    return {"created": created, "duplicates": duplicates, "outcomes": outcomes}


def main() -> int:
    parser = argparse.ArgumentParser(description="Discover and screen free public UK vacancies.")
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--execute", action="store_true", help="create dashboard issues and screen them")
    modes.add_argument("--dry-run", action="store_true", help="fetch public listings without creating issues")
    parser.add_argument("--limit", type=int, default=MAX_NEW_ISSUES)
    parser.add_argument("--require-results", action="store_true", help="fail a dry-run smoke test if no remote records are found")
    args = parser.parse_args()
    try:
        metrics: dict[str, Any] = {}
        records = discover_records(stats=metrics)
        if args.dry_run:
            print(json.dumps({"status": "DRY_RUN" if records else "NO_RESULTS", "source": "GOV.UK Find a job + DevITjobs UK public feed",
                              "discovered": len(records), **metrics,
                              "sample_titles": [item["title"] for item in records[:5]]}, ensure_ascii=False))
            return 1 if args.require_results and not records else 0
        queue = GitHubQueue.from_environment()
        result = queue_and_screen(records, queue, limit=args.limit)
    except (OSError, RuntimeError, ValueError, PermissionError) as exc:
        print(json.dumps({"status": "FAILED", "error": str(exc)[:500]}))
        return 1
    print(json.dumps({"status": "COMPLETED", "source": SOURCE_NAME,
                      "discovered": len(records), **metrics, **result}, ensure_ascii=False))
    return 0 if all(item.get("status") == "COMPLETED" for item in result["outcomes"]) else 1


if __name__ == "__main__":
    sys.exit(main())
