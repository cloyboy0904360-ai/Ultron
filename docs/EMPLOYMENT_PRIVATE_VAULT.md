# Employment application vault — implementation and release boundary

**Status:** ENCRYPTED LOCAL VAULT LIBRARY IMPLEMENTED IN PR #184; PRIVATE HOST AND LIVE STORAGE NOT VERIFIED.

## Data boundary

The public `Ultron` repository remains a code and public-opportunity-metadata repository. Never put real applicant data, CVs, contact details, identity documents, credentials, private correspondence, completed application forms or payment records in public Issues, comments, logs, workflow artifacts or committed files.

`ultron.employment.vault.EncryptedApplicationVault` stores application payloads as AES-256-GCM ciphertext in SQLite. The database contains only a random record identifier, nonce, ciphertext and creation timestamp. Record identifiers are not derived from applicant details. Authenticated associated data binds ciphertext to its record identifier and vault schema version.

## Key handling

- The vault requires a 32-byte key supplied through `ULTRON_EMPLOYMENT_VAULT_KEY` as base64.
- Generate and inject the key on the eventual private host using its secret manager. Do not generate, print, paste, commit, log or store the key in this repository.
- The vault fails closed when the key is missing, malformed or the wrong length.
- The key must be backed up through a separate secure key-management process. Losing it makes stored records unrecoverable.
- Key rotation, key escrow, multi-user access control and audited approval workflow are not implemented by this library.

Example: generate a candidate key locally with a trusted secret-generation utility, then store it directly in the private host's secret manager. Never put the value in GitHub Issues, workflow YAML, Actions artifacts or chat.

## Filesystem controls

On POSIX hosts, the vault requires a non-symlink private parent directory with mode `0700` and a regular database file with mode `0600`. It rejects unsafe pre-existing permissions rather than silently relaxing them. SQLite WAL mode is not enabled, avoiding unprotected WAL sidecar files.

These local permissions do not replace encrypted disks, host hardening, backups, access controls or a private network boundary.

## Current release status

| Gate | Status | Evidence required |
|---|---|---|
| Authenticated encryption library | IN IMPLEMENTATION | PR #184 tests and current-head CI |
| Ciphertext-only local persistence | IN IMPLEMENTATION | Synthetic round-trip and raw-file inspection tests |
| Secret injection | NOT CONFIGURED | Private host secret manager and controlled key injection |
| Private durable host | BLOCKED | Verified £0 host with persistent volume, access controls and service supervision |
| Encrypted off-host backup | BLOCKED | Encrypted backup, separate key escrow and tested restore |
| Private approval interface | BLOCKED | Authenticated owner-only review, immutable approval receipt and audit trail |
| Application workflow integration | BLOCKED | Worker integration tests; no public data leakage; exact approval required before submission |
| Live application records | PROHIBITED UNTIL ALL GATES PASS | No real records may be stored until the private environment and recovery controls are independently verified |

## Persistent execution service

The SQLite ledger and this vault must not run as production databases on ephemeral GitHub Actions runners. A GitHub Actions job is a bounded execution, not an always-resident service. A viable host must be confirmed as genuinely free for the required persistence, storage, compute and egress limits, with no paid fallback. It must provide a persistent volume, restart supervision, monitoring, private networking, backup/restore and separate approval/AUDITOR secrets. No supported cloud-host provisioning connector or verified host is currently available in this ChatGPT session, so no deployment is attempted.

## Review and activation

PR #184 remains a draft. Independent review must be performed by a separate reviewer with repository access; the connected secondary GitHub identity is read-only and belongs to the same owner, so it is not represented as an independent reviewer. Do not merge or activate this code until an independent review, current-head CI, security checks and all private-host gates pass.

## Candidate persistent service — Cloudflare Workers Free + D1

Official Cloudflare documentation currently lists a $0 Workers Free tier with 100,000 Worker requests per day, and D1 Free allowances of 5 million rows read per day, 100,000 rows written per day and 5 GB total storage. Workers Free also lists up to five Cron Triggers per account. Cron Triggers provide scheduled execution; D1 provides persistent SQL state. A six-hour scheduler is within the documented free-tier request cadence and is a better fit than trying to keep a GitHub Actions runner alive.

This is a **candidate, not an approved or verified deployment**:
- Cloudflare account identity, plan, existing Workers/Cron Trigger usage, D1 quota consumption, billing configuration and access have not been inspected.
- No Cloudflare provisioning connector is available in this session.
- No Worker, D1 database, secret or Cron Trigger has been created.
- The service must remain on the Free plan, with hard quota guards and no automatic paid upgrade/fallback.
- A production design still needs authenticated API boundaries, owner-approval and AUDITOR secrets kept separate, GitHub worker dispatch credentials, encrypted application payloads, health monitoring and tested backup/restore.
- If the account already uses all five free Cron Triggers, or any required feature prompts for a paid plan, stop and keep the service BLOCKED.

Official limits are documented at:
- https://developers.cloudflare.com/workers/platform/pricing/
- https://developers.cloudflare.com/d1/platform/pricing/
- https://developers.cloudflare.com/workers/platform/limits/
- https://developers.cloudflare.com/workers/configuration/cron-triggers/

The free quotas are account-level limits, not a guarantee that this user's existing account has unused capacity. Verify account usage before provisioning.
