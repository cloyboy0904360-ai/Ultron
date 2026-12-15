from scripts.secret_scan import PATTERNS


def test_secret_scanner_detects_high_confidence_credentials():
    samples = {
        "private key": "-" * 5 + "BEGIN RSA PRIVATE KEY" + "-" * 5,
        "GitHub token": "ghp_" + "A" * 36,
        "AWS access key": "AKIA" + "A" * 16,
        "OpenAI-style API key": "sk-" + "A" * 30,
    }
    for label, sample in samples.items():
        assert PATTERNS[label].search(sample)


def test_secret_scanner_does_not_flag_safe_placeholders():
    samples = [
        "ghp_REPLACE_WITH_TOKEN",
        "sk-your-key-goes-here",
        "AKIAEXAMPLE",
        "-" * 5 + "BEGIN PRIVATE KEY" + "-" * 5 + " is documentation text",
    ]
    for sample in samples:
        assert not any(pattern.search(sample) for pattern in PATTERNS.values())
