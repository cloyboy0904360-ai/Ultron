from ultron.employment.discovery import extract_job_links, parse_job_posting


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

def test_remote_in_job_title_is_detected_but_hybrid_is_not_promoted():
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
    assert remote["remote_status"] == "remote"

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
