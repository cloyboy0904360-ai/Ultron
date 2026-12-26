# ULTRON business authority, approvals and contract workflow

**Status:** Testable policy library added; not connected to a live customer, signature or payment provider.

## Delegated authority

Agents may autonomously research and qualify prospects; draft and send routine factual business emails; prepare proposals and contracts; manage onboarding; schedule and perform delivery within an owner-approved contract; prepare invoices; send payment reminders; update records; and quality-check outputs.

Agents must stop for owner approval before accepting or signing a contract, changing binding terms, terminating a contract, making a legal attestation, giving a guarantee, committing money, executing a payment, issuing a refund, extending credit, creating a subscription, accepting a settlement or incurring spend. Approval is bound to the exact action and exact payload, including counterparty, scope, price, amount, currency and terms. Changed terms require fresh approval.

Agents may prepare legal documents but cannot provide legal advice or represent that a contract is legally enforceable. Owner approval does not replace independent legal review where appropriate. Agents cannot impersonate a person, reveal credentials, disable security controls or delete/rewrite audit records.

## Contract lifecycle

1. DRAFT — agent prepares proposal and contract.
2. READY — factual, scope and price checks completed.
3. AWAITING_APPROVAL — exact legal terms and financial exposure presented to owner.
4. APPROVED — owner approval recorded against the exact action payload hash.
5. EXECUTING — approved operational steps proceed; performance stays within approved scope.
6. VERIFIED — delivery and payment status supported by evidence.
7. BLOCKED, FAILED, CANCELLED or EXPIRED — explicit exception states; no silent progression.

Transitions are enforced by ultron.authority.transition_workflow. VERIFIED and CANCELLED are terminal. Approval is never inferred from an email draft, a verbal assumption, a task label or an agent decision.

## Audit

ultron.authority.AuditLog writes append-only JSON Lines records with event ID, UTC timestamp, actor, workflow ID, event details, previous hash and event hash. File permissions are restricted where supported; writes flush and fsync. The reader verifies the complete hash chain and fails closed on tampering.

A local hash chain is tamper-evident, not immutable. Production must additionally ship logs to access-controlled, retention-protected storage with backups and independent monitoring. Audit events should cover workflow creation, prospect qualification, message dispatch result, contract version hash, approval requested/granted/expired/rejected, signature evidence, delivery milestones, invoice issue, payment reminder, settlement evidence, refund/variation decisions, failure and closeout. Never log credentials, payment card data or unnecessary personal data.

## Security and runtime limits

- This deterministic module does not call an LLM or external service.
- AI remains disabled by default; no provider key, free-tier claim or paid fallback is added.
- Existing GitHub workers still execute only their existing deterministic allowlisted tasks. This change does not enable live email, e-signature, invoicing, payment or banking integrations.
- issue_owner_approval assumes a trusted caller has already authenticated the owner; it is not an authentication system.
- No production deployment, merge, customer contact, signature or financial action is performed by this change.


## Operational approval path (GitHub Actions)

The GitHub Actions worker now calls the authority policy before executing any task that supplies `_authority_action`. The approval request and audit trail are stored as structured comments on the same GitHub Issue as the task. This reuses the existing Issues-backed queue and requires no new paid service or external provider.

1. Configure the repository Actions variable `ULTRON_OWNER_GITHUB_LOGIN` with the exact GitHub login of the business owner. If it is missing, owner approvals cannot be resolved and restricted work remains blocked.
2. A task requiring a legal or financial decision includes `_authority_action` in its task input. The rest of the input is the exact approval payload; amounts should be integer pence and include currency and counterparty identifiers where relevant.
3. The worker creates a unique approval request, records `AWAITING_APPROVAL`, changes the queue label to `status:blocked`, and does not call the task handler.
4. The configured owner reviews the visible action and payload and comments on that same Issue using the exact approval marker printed in the request:
   `<!-- ULTRON_APPROVAL_GRANTED {"approval_id":"<exact-id-from-request>"} -->`
5. On the next scheduled/manual worker run, the worker verifies the authenticated GitHub comment author's login against `ULTRON_OWNER_GITHUB_LOGIN`, checks the exact action/payload hash and expiry, records `APPROVED`, and only then invokes the allowlisted handler.
6. A successful run records evidence, consumes the approval once and records `VERIFIED`. Changed terms, expired approvals, unknown actions, missing owner configuration or an untrusted grant fail closed.

The worker also supports autonomous authority actions such as `message.send_routine` and contract delivery only when an exact owner-approved `contract.accept` record exists. New side-effect handlers must be added to `OPERATION_AUTHORITY_ACTIONS` in `ultron/agents.py`; the worker refuses those handlers if their required authority tag is missing or different.

Example task input for a synthetic test (the handler is still a deterministic margin calculator; this does not execute a payment):

```json
{
  "operation": "calculate_margin",
  "input": {
    "_authority_action": "payment.execute",
    "payment_id": "TEST-PAYMENT-1",
    "amount_pence": 12500,
    "currency": "GBP",
    "revenue_pence": 900,
    "cost_pence": 300,
    "fees_pence": 50
  }
}
```

The GitHub comment audit is hash-chained and detects modified or missing interior events. GitHub comments are not immutable storage: repository administrators can delete comments, and a deleted final event cannot be detected from the remaining chain. Production-grade audit retention still requires a separately protected append-only external sink. The approval mechanism is operational within the GitHub worker, but no email, e-signature, invoicing, payment or banking adapter is activated by this change.
