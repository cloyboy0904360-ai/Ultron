# Public ULTRON security boundary audit

Audit date: 2026-12-28
Evidence commit: `3d8a2bd92b59e6577bfaba73adfc0009e9869803`

## Boundary

- Public repository: `cloyboy0904360-ai/Ultron`.
- Private operational repository: `cloyboy0904360-ai/Ultron-2`.
- Public code must contain sanitised core contracts and documentation only. Do not copy operational state, secrets, customer data, approvals, financial records or private task/evidence stores into this repository.
- `.github/CODEOWNERS`, tracked-file scanning and reachable-history scanning are included in this feature branch.
- Private engine modules and private operational records are not part of public PR #192.

## Repository findings

| Control | Evidence | Status |
| --- | --- | --- |
| Public tracked-file boundary | Workflow run 52296449015: tracked public files scan passed | VERIFIED |
| Custom reachable-history scan | Workflow run 52296449015: all reachable Git refs scanned; pass | VERIFIED |
| Independent Gitleaks history scan | Workflow run 52296449029: 1,318 commits scanned, no leaks found | VERIFIED |
| Ruff and unit validation | Workflow run 52296448980: lint, unit tests, finance/publishing dry-run and repository policy validation passed | VERIFIED |
| Approval controls | Workflow run 52296449033: approval/worker/queue test step passed | VERIFIED |
| Public/private source separation | PR #192 file list contains CODEOWNERS, scanner/workflow and architecture/security documentation only; no private engine files | VERIFIED for PR file list |
| Branch protection / push protection | GitHub branch listing reports 85 public branches and 0 protected branches. Branch-protection API access returns 403 Resource not accessible by integration | BLOCKED |
| Secret push protection | Cannot read or change settings with the connected GitHub integration | NOT VERIFIED |

### Historical test-fixture exception

The custom scanner allowlists exactly two historical path/rule pairs:
- `tests/test_secret_scan.py` + `private-key`
- `tests/test_evidence.py` + `openai-secret`

These are synthetic credential-shaped fixtures in historical test files. The independent Gitleaks scan of all 1,318 reachable commits passed with no leaks. The allowlist is narrow to those exact paths and detector labels; other rules still scan those files. Revisit if those fixtures or test paths change.

No production repository settings were changed and no secrets were added.

## Required owner action

In repository Settings → Rules → Rulesets (or Branches → Branch protection rules), protect `main`:
1. Require a pull request before merging.
2. Require CODEOWNERS review.
3. Require the `public-boundary` status check.
4. Block force pushes and branch deletion.
5. Keep administrative bypass disabled unless explicitly needed.
6. Enable secret scanning and push protection where available.

The CODEOWNERS file is advisory until these rules are enabled. Do not claim the repository is protected until GitHub confirms the ruleset is active.

## Status

- Public/private source boundary and public scanner execution: VERIFIED on feature branch.
- Gitleaks reachable-history scan: VERIFIED, no leaks in 1,318 commits.
- Public lint/unit/policy validation: VERIFIED.
- Branch protection and push protection: BLOCKED / NOT VERIFIED.
- PR #192 remains draft and unmerged; main branch settings have not changed.
