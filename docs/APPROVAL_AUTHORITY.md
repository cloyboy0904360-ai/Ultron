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


## Operational approval path and public-repository boundary

The GitHub Actions worker calls the deterministic authority policy before executing tasks carrying `_authority_action`. The approval ledger stores only the approval ID, action name, expiry, requester and SHA-256 hash of the exact input payload. It does not copy the payload into the approval comment. The authenticated GitHub comment author must match the configured repository owner, and approvals are consumed after successful execution.

**Important repository constraint:** `cloyboy0904360-ai/Ultron` is public. The worker therefore blocks all live legal/financial commitments and all future side-effect handlers on this repository. Only explicitly marked synthetic tests using deterministic read-only handlers can exercise the approval workflow here. Do not put real customer names, contact details, contract terms, payment data, credentials or other confidential information in public GitHub Issues.

For a synthetic test only:
1. Create an ordinary allowlisted read-only task and include `_authority_action` plus `_test_only: true` in its input.
2. The worker records a unique approval request with action, payload hash, owner identity requirement and expiry; it does not copy payload values into the approval record.
3. The configured owner comments on the same Issue with the exact approval marker printed in the request:
   `<!-- ULTRON_APPROVAL_GRANTED {"approval_id":"<exact-id-from-request>"} -->`
4. On the next scheduled/manual worker run, the worker verifies the comment author's authenticated GitHub login, action, exact payload hash and expiry. It records APPROVED and executes only the deterministic read-only test handler.
5. The successful test run consumes the approval once and records VERIFIED. Changed payloads, expired approvals, untrusted grants, missing configuration and unknown actions fail closed.

The workflow defaults the owner login to `github.repository_owner`; the repository Actions variable `ULTRON_OWNER_GITHUB_LOGIN` may override it. The variable does not make the public repository suitable for live contracts.

## Production requirements still outstanding

A private approval store and private task queue must be implemented before real customer contracts or financial commitments can be processed. That private service must show the owner the complete terms securely while storing an exact payload hash, authenticated owner approval, expiry, one-time consumption, idempotency key and protected audit evidence. The GitHub comment chain is tamper-evident but not immutable; production needs access-controlled, retention-protected audit storage.

The current task handlers remain deterministic and side-effect-free. No live email, e-signature, invoicing, payment or banking provider is activated. AI remains disabled by default and no paid provider or fallback is configured.
