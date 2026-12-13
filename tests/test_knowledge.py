from ultron.knowledge import KnowledgeStore


class Queue:
    def __init__(self):
        self.records = {}

    def comments(self, issue_number):
        return list(self.records.get(issue_number, []))

    def add_comment(self, issue_number, body):
        self.records.setdefault(issue_number, []).append({"body": body})


def test_append_writes_versioned_handover_and_read_returns_it():
    queue = Queue()
    store = KnowledgeStore(queue)

    written = store.append(42, "NOVA", "handover", {"opportunity": "test", "evidence_ref": "issue-99"})
    found = store.read(42)

    assert written["schema_version"] == 1
    assert written["agent"] == "NOVA"
    assert written["kind"] == "handover"
    assert written["payload"]["opportunity"] == "test"
    assert len(written["record_id"]) > 10
    assert found == [written]


def test_read_filters_by_kind_and_ignores_unrelated_or_malformed_comments():
    queue = Queue()
    store = KnowledgeStore(queue)
    store.append(42, "NOVA", "handover", {"next": "PRODUCT"})
    store.append(42, "PRODUCT", "research", {"source_count": 3})
    queue.add_comment(42, "ordinary issue discussion")
    queue.add_comment(42, "<!-- ULTRON_KNOWLEDGE {not-json} -->")

    found = store.read(42, kind="research")

    assert len(found) == 1
    assert found[0]["agent"] == "PRODUCT"
    assert found[0]["kind"] == "research"


def test_read_never_returns_records_from_a_different_issue():
    queue = Queue()
    store = KnowledgeStore(queue)
    store.append(42, "NOVA", "handover", {"topic": "alpha"})
    store.append(43, "SALES", "handover", {"topic": "beta"})

    found = store.read(42)

    assert len(found) == 1
    assert found[0]["payload"]["topic"] == "alpha"


def test_append_rejects_unknown_agent_without_writing():
    queue = Queue()
    store = KnowledgeStore(queue)

    try:
        store.append(42, "UNKNOWN", "handover", {"topic": "alpha"})
    except ValueError as exc:
        assert "unknown agent" in str(exc).lower()
    else:
        raise AssertionError("unknown agent must be rejected")

    assert queue.records == {}
