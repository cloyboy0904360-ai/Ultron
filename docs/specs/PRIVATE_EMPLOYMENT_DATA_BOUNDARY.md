# Private Employment Application Data Boundary

**Status:** BLOCKED — implementation must not store real applicant data yet.

## Decision

Use a dedicated, separately permissioned **private GitHub repository** as the first zero-upfront storage candidate for employment application records. Do not store applicant data in the public `cloyboy0904360-ai/Ultron` repository, its Issues, comments, workflow logs, artifacts, or public CI.

The private repository must be created specifically for this purpose and must not be reused as a general operations repository. It must have:
- Private visibility verified through the GitHub API.
- Access limited to the owner and the minimum required automation identity.
- Branch protection and required review for schema or workflow changes.
- GitHub Actions permissions set to read-only by default.
- No secrets or personal data printed to logs or included in artifacts.
- Encrypted-at-rest storage provided by the platform, with no plaintext credentials committed.
- Explicit retention, deletion, backup and recovery procedures.
- A separately authenticated owner approval flow bound to the exact application draft, destination, and content hash.

## Existing repository assessment

`cloyboy0904360-ai/Ultron` is public and is unsuitable for personal application records.

`cloyboy0904360-ai/Ultron-2` is private, but it is an existing separate operational project with previously reported runner failures. Reusing it would couple employment data to unrelated operations and would not establish a verified execution or access boundary. It is therefore **not selected**.

## Current implementation boundary

Until a dedicated private repository and its access controls are independently verified:
- Only public job-listing metadata and synthetic test data may be stored in ULTRON.
- No personal CV, contact details, application answers, private correspondence, identity data, or payment evidence may be written to GitHub.
- No real application submission, external message, account creation, contract acceptance, identity check, or payment action may run.
- The application-store adapter must fail closed when no verified private backend is configured.

## Remaining infrastructure blocker

The currently available GitHub connector can read and write files and branches, but does not expose repository creation, repository secret management, or a workflow-dispatch operation. The available runtime has not returned a CI workflow run for the employment branch or its pull request. Therefore this session cannot independently provision and verify the private repository or prove the Actions execution path.

This is an explicit blocker, not a completed storage deployment. Do not work around it by placing a personal access token or other credential in source code, an issue, or a public workflow.

## Release gate

Private storage becomes eligible for use only after the dedicated repository exists, visibility and access are verified, workflow permissions and branch protections are inspected, a private test record can be written/read/deleted without logging its contents, and the owner approval mechanism passes replay, expiry, content-change and destination-change tests.
