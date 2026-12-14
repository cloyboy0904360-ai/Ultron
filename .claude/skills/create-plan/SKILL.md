---
name: create-plan
description: Create a repository-grounded implementation plan for multi-step engineering tasks, with interfaces, ordered changes, tests, edge cases and acceptance criteria.
---

# Create Plan

## Purpose
Produce an actionable implementation plan grounded in the current repository. Planning is separate from execution; do not change files unless the user explicitly asks to implement.

## Workflow
1. Read the repository README, relevant architecture documents and the files most likely to change.
2. Confirm the requested outcome, constraints, existing interfaces and test commands.
3. Break work into independently reviewable deliverables. Prefer the smallest useful change and preserve existing patterns.
4. For each deliverable, name exact files, consumed and produced interfaces, ordered steps, failure cases and focused tests.
5. Include the exact verification commands and expected outcomes.
6. Identify dependencies, access requirements, approval gates, rollback and unresolved decisions.
7. Review the plan for missing interfaces, unsupported assumptions and scope creep.

## Output
Return:
- Goal and scope
- Architecture summary
- Ordered tasks with files and interfaces
- Tests and commands for each task
- Security, failure and recovery cases
- Acceptance criteria
- Explicit external blockers and approvals

## Safety
- Do not invent repository files, APIs, test results, credentials or integration status.
- Do not include paid services or spending unless the user expressly approves them.
- Do not plan autonomous purchases, external messages, publishing, payments, merges or deployments without explicit approval.
- Distinguish deterministic automation from model reasoning.
- Do not label a task complete without observable verification evidence.
