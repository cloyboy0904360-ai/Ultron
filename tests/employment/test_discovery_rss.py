
def test_parse_public_uk_rss_feed_keeps_remote_candidate_unverified():
    from ultron.employment.discovery import parse_rss_feed

    feed = """<?xml version="1.0"?>
    <rss version="2.0"><channel><item>
      <title>Remote Support Engineer</title>
      <link>https://devitjobs.uk/jobs/remote-support-1</link>
      <guid>remote-support-1</guid>
      <company>Example Tech</company>
      <salary>£30,000 - £35,000 per year</salary>
      <description><![CDATA[Remote UK role supporting customers from home.]]></description>
    </item></channel></rss>"""
    records = parse_rss_feed(feed, captured_at="2026-12-27T16:00:00+00:00")
    assert len(records) == 1
    record = records[0]
    assert record["platform"] == "DevITjobs UK public feed"
    assert record["employer"] == "Example Tech"
    assert record["remote_status"] == "remote"
    assert record["eligibility"].startswith("UK applicants")
    assert record["pay_min_minor"] == 3000000
    assert record["pay_max_minor"] == 3500000
    assert record["verification_status"] == "PARTIAL"
    assert "smartphone compatibility" in record["device_requirements"].lower()
    assert record["payout_timing"].startswith("Not stated")


def test_parse_public_uk_rss_feed_skips_non_remote_or_unsafe_links():
    from ultron.employment.discovery import parse_rss_feed

    feed = """<rss><channel>
    <item><title>Office Clerk</title><link>https://devitjobs.uk/jobs/office-1</link>
    <description>Office-based UK role.</description></item>
    <item><title>Remote Clerk</title><link>http://devitjobs.uk/jobs/insecure</link>
    <description>Remote UK role.</description></item>
    </channel></rss>"""
    assert parse_rss_feed(feed) == []
