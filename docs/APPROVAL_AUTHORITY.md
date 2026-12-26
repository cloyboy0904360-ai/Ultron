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
