from ultron.employment.discovery import discover_records, extract_job_links, parse_job_posting


def test_extract_job_links_only_accepts_canonical_gov_job_detail_urls():
    html = """
    <a href="/jobs/abc-123">Remote Analyst</a>
    <a href="https://www.jobs.service.gov.uk/jobs/def-456">Support Officer</a>
    <a href="https://evil.example/jobs/steal">Ignore me</a>
    <a href="/jobs/search">Not a vacancy</a>
    <a href="/jobs/abc-123">Duplicate</a>
    """
    assert extract_job_links(html, "https://www.jobs.service.gov.uk/jobs/search") == [
        "https://www.jobs.service.gov.uk/jobs/abc-123",
        "https://www.jobs.service.gov.uk/jobs/def-456",
    ]


def test_parse_job_posting_extracts_only_public_structured_vacancy_facts():
    html = """
    <script type="application/ld+json">
    {
      "@context": "https://schema.org",
      "@type": "JobPosting",
      "title": "Remote Customer Support Adviser",
      "description": "<p>Work from home supporting UK customers.</p>",
      "datePosted": "2026-12-20",
      "validThrough": "2027-01-20T23:59:00Z",
      "hiringOrganization": {"name": "Example Services"},
      "jobLocationType": "TELECOMMUTE",
      "applicantLocationRequirements": {"@type": "Country", "name": "United Kingdom"},
      "baseSalary": {"currency": "GBP", "value": {"minValue": 12.5, "maxValue": 14.0, "unitText": "HOUR"}}
    }
    </script>
    """
    record = parse_job_posting(
        html,
        "https://www.jobs.service.gov.uk/jobs/abc-123",
        captured_at="2026-12-27T16:00:00+00:00",
    )
    assert record["title"] == "Remote Customer Support Adviser"
    assert record["employer"] == "Example Services"
    assert record["remote_status"] == "remote"
    assert record["eligibility"] == "Applicants based in the United Kingdom"
    assert record["pay_currency"] == "GBP"
    assert record["pay_min_minor"] == 1250
    assert record["pay_max_minor"] == 1400
    assert record["pay_basis"] == "HOUR"
    assert record["payout_timing"].startswith("Not stated")
    assert record["verification_status"] == "PARTIAL"
    assert "smartphone compatibility" in record["device_requirements"].lower()


def test_parse_job_posting_does_not_assume_remote_or_uk_eligibility():
    html = """
    <script type="application/ld+json">
    {"@type":"JobPosting","title":"Office Clerk","description":"Role details are not stated",
     "hiringOrganization":{"name":"Example"}}
    </script>
    """
    record = parse_job_posting(
        html, "https://www.jobs.service.gov.uk/jobs/office-1",
        captured_at="2026-12-27T16:00:00+00:00",
    )
    assert record["remote_status"] == "unknown"
    assert record["eligibility"] == "Not stated in the public advert"
    assert record["pay_min_minor"] is None
    assert record["verification_status"] == "PARTIAL"


def test_parse_job_posting_rejects_non_jobposting_and_unsafe_url():
    assert parse_job_posting("<html></html>", "https://www.jobs.service.gov.uk/jobs/x") is None
    assert parse_job_posting(
        '<script type="application/ld+json">{"@type":"JobPosting"}</script>',
        "https://evil.example/jobs/x",
    ) is None

def test_parse_job_posting_falls_back_to_visible_public_job_page_when_jsonld_is_absent():
    html = """
    <html><head><title>Remote Customer Adviser</title></head>
    <body><main>
      <h1>Remote Customer Adviser</h1>
      <p>Employer: Example Services</p>
      <p>Remote role. UK applicants may apply. Salary £12.50 per hour.</p>
      <p>Support customers by phone and web chat from home.</p>
    </main></body></html>
    """
    record = parse_job_posting(
        html, "https://www.jobs.service.gov.uk/jobs/remote-adviser",
        captured_at="2026-12-27T16:00:00+00:00",
    )
    assert record is not None
    assert record["title"] == "Remote Customer Adviser"
    assert record["employer"] == "Example Services"
    assert record["remote_status"] == "remote"
    assert record["eligibility"].startswith("UK applicants")
    assert record["pay_min_minor"] == 1250
    assert record["verification_status"] == "PARTIAL"

def test_remote_in_title_without_explicit_remote_details_is_not_promoted():
    remote_html = """
    <script type="application/ld+json">
    {"@type":"JobPosting","title":"Finance Assistant (Remote)",
     "description":"Manage invoices and supplier records.",
     "hiringOrganization":{"name":"Example Finance"}}
    </script>
    """
    remote = parse_job_posting(
        remote_html, "https://www.jobs.service.gov.uk/jobs/remote-finance",
        captured_at="2026-12-27T16:00:00+00:00",
    )
    assert remote["remote_status"] == "unknown"

    hybrid_html = """
    <script type="application/ld+json">
    {"@type":"JobPosting","title":"Finance Assistant (Remote)",
     "description":"Hybrid role: two days per week in the office.",
     "hiringOrganization":{"name":"Example Finance"}}
    </script>
    """
    hybrid = parse_job_posting(
        hybrid_html, "https://www.jobs.service.gov.uk/jobs/hybrid-finance",
        captured_at="2026-12-27T16:00:00+00:00",
    )
    assert hybrid["remote_status"] == "unknown"



def test_discovery_queues_only_explicitly_remote_govuk_vacancies_and_reports_counts():
    search = '<a href="/jobs/remote-1">Remote</a><a href="/jobs/office-1">Office</a>'
    remote = """
    <script type="application/ld+json">
    {"@type":"JobPosting","title":"Remote Support Adviser",
     "description":"Work from home in the UK.",
     "hiringOrganization":{"name":"Example"},
     "jobLocationType":"TELECOMMUTE",
     "applicantLocationRequirements":{"@type":"Country","name":"United Kingdom"}}
    </script>
    """
    office = """
    <script type="application/ld+json">
    {"@type":"JobPosting","title":"Office Clerk",
     "description":"Office based role.",
     "hiringOrganization":{"name":"Example"}}
    </script>
    """
    pages = {
        "https://www.jobs.service.gov.uk/jobs/search?keywords=remote": search,
        "https://www.jobs.service.gov.uk/jobs/search?keywords=work%20from%20home": search,
        "https://www.jobs.service.gov.uk/jobs/remote-1": remote,
        "https://www.jobs.service.gov.uk/jobs/office-1": office,
    }
    metrics = {}
    records = discover_records(fetcher=lambda url: pages[url], stats=metrics)
    assert len(records) == 1
    assert records[0]["title"] == "Remote Support Adviser"
    assert metrics["search_pages_succeeded"] == 2
    assert metrics["job_links_found"] == 4
    assert metrics["detail_pages_fetched"] == 2
    assert metrics["job_postings_parsed"] == 2
    assert metrics["remote_records"] == 1


def test_discovery_fails_closed_when_all_govuk_search_pages_fail():
    def unavailable(_url):
        raise RuntimeError("source unavailable")

    import pytest

    with pytest.raises(RuntimeError, match="all GOV.UK public search pages failed"):
        discover_records(fetcher=unavailable)

def test_discovery_entrypoint_fails_closed_without_shared_protocol():
    import pytest
    from unittest.mock import patch

    with (
        patch("ultron.employment.discovery.load_core_protocol", side_effect=RuntimeError("protocol unavailable")),
        patch("sys.argv", ["ultron-discovery", "--dry-run"]),
        pytest.raises(RuntimeError, match="protocol unavailable"),
    ):
        from ultron.employment.discovery import main
        main()
