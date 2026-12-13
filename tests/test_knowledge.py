from ultron.knowledge import KnowledgeStore


RUN_ID = "12345678-1234-1234-1234-123456789abc"


def handover_payload(source_issue=99, operation="break_down_objective"):
    return {
        "source_issue": source_issue,
        "operation": operation,
        "status": "COMPLETED",
        "run_id": RUN_ID,
    }


class Queue:
    def __init__(self):
        self.records = {}

    def comments(self, issue_number):
        return list(self.records.get(issue_number, []))

    def add_comment(self, issue_number, body):
        self.records.setdefault(issue_number, []).append({
            "body": body,
            "user": {"login": "github-actions[bot]"},
            "author_association": "NONE",
        })


def test_append_writes_versioned_handover_and_read_returns_it():
    queue = Queue()
    store = KnowledgeStore(queue)

    written = store.append(42, "NOVA", "handover", handover_payload())
    found = store.read(42)

    assert written["schema_version"] == 1
    assert written["agent"] == "NOVA"
    assert written["kind"] == "handover"
    assert written["payload"]["source_issue"] == 99
    assert len(written["record_id"]) > 10
    assert found == [written]


def test_read_filters_by_kind_and_ignores_unrelated_or_malformed_comments():
    queue = Queue()
    store = KnowledgeStore(queue)
    store.append(42, "NOVA", "handover", handover_payload())
    store.append(42, "PRODUCT", "research", handover_payload(100, "product_quality_check"))
    queue.add_comment(42, "ordinary issue discussion")
    queue.add_comment(42, "<!-- ULTRON_KNOWLEDGE {not-json} -->")

    found = store.read(42, kind="research")

    assert len(found) == 1
    assert found[0]["agent"] == "PRODUCT"
    assert found[0]["kind"] == "research"


def test_read_never_returns_records_from_a_different_issue():
    queue = Queue()
    store = KnowledgeStore(queue)
    store.append(42, "NOVA", "handover", handover_payload(42))
    store.append(43, "SALES", "handover", handover_payload(43))

    found = store.read(42)

    assert len(found) == 1
    assert found[0]["payload"]["source_issue"] == 42


def test_append_rejects_unknown_agent_without_writing():
    queue = Queue()
    store = KnowledgeStore(queue)

    try:
        store.append(42, "UNKNOWN", "handover", handover_payload())
    except ValueError as exc:
        assert "unknown agent" in str(exc).lower()
    else:
        raise AssertionError("unknown agent must be rejected")

    assert queue.records == {}


def test_append_rejects_personal_or_unapproved_payload_fields():
    queue = Queue()
    store = KnowledgeStore(queue)

    try:
        store.append(42, "NOVA", "handover", {
            **handover_payload(),
            "customer_email": "person@example.com",
        })
    except ValueError as exc:
        assert "payload fields" in str(exc).lower()
    else:
        raise AssertionError("unapproved payload fields must be rejected")

    assert queue.records == {}


def test_read_ignores_untrusted_public_comments():
    queue = Queue()
    store = KnowledgeStore(queue)
    store.append(42, "NOVA", "handover", handover_payload())
    trusted_body = queue.records[42][0]["body"]
    queue.records[42].append({
        "body": trusted_body,
        "user": {"login": "untrusted-user"},
        "author_association": "NONE",
    })

    found = store.read(42)

    assert len(found) == 1
    assert found[0]["agent"] == "NOVA"
