# ULTRON Employment Department — Design Specification

**Date:** 27 December 2026  
**Repository:** `cloyboy0904360-ai/Ultron`  
**Status:** DESIGN FOR OWNER REVIEW — NOT IMPLEMENTED  
**Target:** First £100 of legitimately earned, cleared income, with £0 upfront spend.

## 1. Purpose and scope

Create a GitHub-native employment department inside the existing ULTRON control plane. Its purpose is to discover legitimate UK remote paid-work opportunities, qualify them against the owner's skills and constraints, prepare truthful applications, support accepted assignments, verify delivery evidence, and track payment through cleared receipt.

The department is one workstream in ULTRON's existing five-stream portfolio. It must not replace, disable, or silently modify AIRWISE UK, Trucks AI, AIRWISE Agency, or BuilderFlow AI. The initial focus is remote, phone-accessible work; do not assume a laptop is available. Rank opportunities by legitimacy, eligibility, realistic net pay, time to first payment, device compatibility, effort, and risk. Do not guarantee work or income.

**Success target:** £100 in cleared receipts, not merely applications, invoices, pending balances, commissions, forecasts, or promised payments. Milestones may be reported at £10, £50 and £100. The ledger must separately show pending and cleared amounts.

## 2. Architecture

Use Approach A: the existing canonical `cloyboy0904360-ai/Ultron` repository, GitHub Issues as the task queue, the existing four bounded workers, and GitHub Actions for event-driven and scheduled execution.

- **ULTRON CORE:** owns prioritisation, task lifecycle, policy enforcement, approvals, recovery and status reporting.
- **REVENUE / NOVA:** discovers opportunities, records source evidence, checks eligibility and ranks opportunities.
- **SALES:** prepares factual, tailored application and proposal drafts; it does not submit them without approval.
- **OPERATIONS:** sequences accepted work, deadlines, checklists, evidence capture, retries and recovery.
- **FINANCE_CONTROL:** validates pay calculations, records fees and payment states, and reconciles receipts against provider evidence.

These are responsibilities mapped onto existing workers and capabilities, not a claim that new independent LLM agents have been deployed. The deterministic handlers currently documented by ULTRON remain the baseline. LLM-assisted analysis may be used only if the existing opt-in provider controls independently verify a genuinely free tier, model eligibility, request limits and zero-cost configuration. It must remain disabled otherwise.

### Execution model

1. A scheduled workflow scans eligible sources at a bounded interval and an authorised issue event can trigger a bounded task.
2. The worker claims one eligible task, records an attempt/lease, performs the allowlisted operation and writes evidence-backed status.
3. Successful verification automatically queues the next eligible internal stage; independent opportunities may proceed concurrently within configured worker limits.
4. Failed tasks use bounded retries and backoff. Stale work is recovered only through tested lease rules. Unresolved work becomes `BLOCKED`, `FAILED` or `AWAITING_APPROVAL`, never silently marked complete.
5. GitHub Actions is not an always-resident 24/7 service. Actual schedule execution, runner availability, concurrency, quotas and recovery must be measured. If runners are unavailable or free limits are exceeded, report the blocker; do not switch to paid infrastructure.

## 3. Opportunity lifecycle and data flow

Each opportunity follows:

`DISCOVERED → SCREENED → QUALIFIED → DRAFT_READY → AWAITING_OWNER_APPROVAL → APPLIED → RESPONSE_RECEIVED → OFFERED → ACCEPTED → IN_PROGRESS → QA_READY → DELIVERY_AWAITING_APPROVAL → DELIVERED → PAYMENT_PENDING → CLEARED`

Alternative terminal or hold states include `REJECTED`, `EXPIRED`, `BLOCKED`, `WITHDRAWN` and `DISPUTED`. Transitions require defined evidence; no state may be inferred from an unverified message or assumption.

### Opportunity record

Store, at minimum:
- stable opportunity ID, platform/employer/client name and original source URL;
- source capture date, listing status and evidence excerpt;
- role/task description, eligibility, UK/location restrictions and device requirements;
- pay basis, currency, stated range, payment method description, payment timing and fees where known;
- estimated effort, deadline, risk flags and qualification/rejection rationale;
- current lifecycle state, assigned worker, timestamps and linked task/run IDs.

Do not copy unnecessary personal data or credentials into issue bodies, comments, logs or artifacts.

### Application and assignment records

Keep application drafts separate from opportunity facts. Drafts must use only owner-confirmed skills and experience; identify unknown details with placeholders or request clarification. Preserve the exact text presented for approval and the approval decision. Once work is accepted, record the agreed scope, deliverables, deadline, acceptance criteria and stated payment terms. Never treat an offer as accepted unless the owner has confirmed it.

### Payment ledger

Track expected, invoiced (if applicable), pending, disputed and cleared values separately. A receipt becomes cleared only when independently supported by a platform/provider settlement record or other owner-verified evidence. Record the evidence reference, date, gross amount, fees, net amount and currency. Do not request, store or enter bank details.

## 4. Source discovery and legitimacy checks

Use official platform pages, permitted APIs, connected services or user-provided listing links. Respect platform terms, robots/access restrictions and rate limits. Do not scrape, automate browser actions, create accounts, or submit applications where platform rules prohibit it. If a source cannot be accessed through a permitted route, record it as unavailable rather than bypassing the restriction.

Reject or flag:
- application, registration, training, equipment or access fees;
- requests to buy a kit, pay a deposit, pre-fund work or receive/forward money;
- suspicious payment arrangements, unrealistic earnings, unverifiable employers or pressure tactics;
- roles requiring in-person attendance, incompatible equipment, or unavailable eligibility;
- opportunities that require prohibited AI use, undisclosed AI assistance, fake reviews, spam, impersonation or fabricated credentials.

Rank suitable work by expected time to first cleared payment and realistic net return, not headline pay alone. Where pay or employer legitimacy cannot be verified, mark it `NOT VERIFIED` and do not present it as a safe recommendation.

## 5. Approval, privacy and security boundaries

The following remain owner-controlled and require explicit approval for the exact action and content before execution:
- submitting each application, proposal, reply, message or other external communication;
- creating an account or profile, accepting platform terms, or changing connected accounts;
- accepting an offer, agreeing to scope or contract terms, making legal attestations, or committing to deadlines or guarantees;
- identity verification, disclosure of sensitive information, publishing, spending, subscriptions, payments or financial commitments;
- sending final work to a client where that constitutes an external communication or binding delivery.

Never ask for or store bank details, passport details, National Insurance number, passwords or authentication codes. If a form requests these, stop and alert the owner. No application or profile may claim unverified qualifications, employment history, availability, identity details or results.

**Public repository restriction:** the canonical repository is documented as public. Until a separately reviewed private data store and private approval interface are implemented and verified, GitHub Issues, comments, logs and committed files may contain only synthetic test data and non-sensitive public opportunity metadata. Do not place real applications, personal information, client confidential material, contracts, private correspondence or payment records in the public repository. Live external actions remain blocked until a secure private approval and evidence path is verified.

## 6. Notifications and owner experience

GitHub is the system of record. Use the existing Slack connection only for internal notifications, subject to verification of the intended workspace/channel. Notify the owner when:
- exact approval or a decision is required;
- a legitimate opportunity is qualified and a draft is ready;
- a response, offer, deadline, delivery acceptance or payment issue needs attention;
- a blocker, failed run or runner/usage limit prevents progress;
- a payment is independently evidenced as cleared.

Routine progress should be available in a concise dashboard and daily summary. Distinguish `READY`, `RUNNING`, `VERIFIED`, `BLOCKED`, `AWAITING APPROVAL`, `FAILED` and `NOT VERIFIED`. Do not claim background execution while no verified workflow run is occurring.

## 7. Failure handling and auditability

Every run records a correlation ID, task/opportunity ID, worker, source references, start/end time, attempt count, result, evidence references and failure reason. Use bounded retries for transient errors, idempotency for repeatable internal operations, and fail-closed handling for unknown operations or missing evidence. Do not retry external submissions automatically. A task that needs owner input remains awaiting approval rather than being repeatedly resubmitted.

Maintain an auditable history of state changes and approvals. Do not log secrets or sensitive application data. A successful CI run proves code quality only; it does not prove that an employer was contacted, work was delivered, or money was received.

## 8. Testing and acceptance gates

Implementation must be split into reviewable changes and must not alter unrelated workstreams. Before any live use, verify:

1. Existing ULTRON tests, repository validation and security checks still pass.
2. Opportunity records reject missing sources, invalid pay data and duplicate listings safely.
3. Legitimacy and zero-upfront filters block fee-based and suspicious offers.
4. Eligibility ranking correctly handles UK location, remote-only and phone-compatible constraints.
5. Draft generation cannot introduce unsupported personal claims.
6. Approval gates block application, communication, account, contract, identity and payment actions without a matching owner approval.
7. Public-repository controls prevent personal, confidential and payment data from being written to GitHub.
8. Queue concurrency, lease expiry, retries, duplicate events and recovery are tested.
9. Scheduled/event-driven workflow execution is evidenced with actual run IDs and timestamps; do not infer continuous availability from workflow definitions.
10. Ledger tests distinguish pending amounts from cleared receipts and require settlement evidence.
11. A controlled end-to-end test uses synthetic data first. Live external tests require a separate exact approval and verified private storage/approval controls.

Release statuses must use ULTRON's existing vocabulary. The department is not `LIVE` until all relevant gates have passed independently.

## 9. Explicit exclusions

This design does not authorise or implement:
- paid hosting, paid API credits, subscriptions, borrowing or any upfront spend;
- account creation, profile publication, application submission or external messaging without the exact owner approval;
- automated mass applications, spam, fake reviews, invented experience or policy evasion;
- collection or storage of bank, passport, National Insurance, password or authentication data;
- live contracts, legal commitments, payments or financial transactions;
- modification of Make scenarios, other income streams, legacy repositories or existing production workflows;
- claims of 24/7 availability, autonomous LLM operation, job placement or earnings without independent evidence.

## 10. Definition of done for the design

The design is ready for implementation planning when the owner approves this document. Implementation is a separate approval stage. The first release should be limited to safe opportunity discovery, qualification, evidence-backed drafting and approval requests; accepted-work execution and payment reconciliation should follow only after the private-data and approval prerequisites are met.
