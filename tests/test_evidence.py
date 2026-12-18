import pytest


def test_evidence_encoder_accepts_structured_safe_result():
    from ultron.evidence import encode_evidence

    evidence = {
        "evidence_schema_version": 1,
        "agent": "FINANCE_CONTROL",
        "issue": 42,
        "status": "COMPLETED",
        "output": {"gross_profit_pence": 550},
    }
    encoded = encode_evidence(evidence)
    assert '"gross_profit_pence":550' in encoded


@pytest.mark.parametrize(
    "value",
    [
        {"output": {"api_key": "sk" + "-" + "abcdefghijklmnopqrstuvwxyz"}},
        {"output": {"password": "password=secret-value"}},
        {"output": {"contact": "person@example.com"}},
        {"output": {"contact": "+447700900123"}},
    ],
)
def test_evidence_encoder_rejects_secrets_and_direct_contact_data(value):
    from ultron.evidence import encode_evidence

    with pytest.raises(ValueError, match="sensitive"):
        encode_evidence(value)


def test_evidence_encoder_rejects_oversized_and_non_object_records():
    from ultron.evidence import encode_evidence

    with pytest.raises(ValueError, match="size limit"):
        encode_evidence({"output": "x" * 100}, max_chars=30)
    with pytest.raises(TypeError, match="object"):
        encode_evidence(["not", "an", "object"])


@pytest.mark.parametrize("value", [
    {"output": {"API Key": "example-secret"}},
    {"output": {"delivery-address": "10 Example Street"}},
    {"output": {"customer_name": "Example Person"}},
])
def test_evidence_encoder_rejects_sensitive_normalised_keys(value):
    from ultron.evidence import encode_evidence

    with pytest.raises(ValueError, match="sensitive"):
        encode_evidence(value)


def test_evidence_encoder_rejects_non_finite_numbers():
    from ultron.evidence import encode_evidence

    with pytest.raises(TypeError, match="JSON-serializable"):
        encode_evidence({"metric": float("nan")})
