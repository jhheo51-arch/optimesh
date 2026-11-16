# OptiMesh project working context

Before planning or implementing in this repository, read:

1. `docs/PROJECT_DIRECTION.md` — current career/product direction and submission requirements.
2. `STATE.md` and `docs/CONTINUATION_PLAN.md` — actual implementation/QA status and allowed current stage.
3. `CONTRACTS.json` — existing technical/wire/schema contracts. A strategy proposal does not silently migrate these contracts.
4. `docs/CHECKPOINT.md` — source checkpoint, exclusions and known limitations.

## Direction to preserve

- The user targets Hyundai AutoEver's Salesforce CRM development/operations role, not a generic Python-only data analyst role.
- The recommended product anchor is Salesforce CRM, initially a bounded automotive A/S/support Case scenario with native Salesforce development, SQL/SOQL analysis and governed execution.
- **NAVER WORKS integration is a user-required final-submission deliverable**, not an optional item to drop. Account/permission/live verification can be blocked; do not relabel a mock or a bot message as full service administration.
- The earlier Jira/Confluence-first recommendation predates the specific career target and is deferred. Preserve existing GitHub/Notion/Supabase code; Supabase/PostgreSQL remains the internal data platform.
- Python, Supabase and Redshift are not interchangeable analysis methodologies. Redshift is not an MVP prerequisite.

## Scope and evidence discipline

- Follow the latest explicit user task. Direction documentation alone does not authorize resumed implementation, remote API writes, migrations or deployment.
- Preserve original contracts/migrations and historical evidence. Propose reviewed compatible changes before extending hard-coded provider/permission boundaries.
- Keep implemented code, mocked/local tests, planned capabilities and live acceptance separate. Salesforce/NAVER WORKS are not implemented merely because they appear in the direction document.
- Keep synthetic customer data distinct from real customer outcomes and do not imply a portfolio project satisfies professional-experience hiring requirements.
- If the user changes the direction, update the decision history in `docs/PROJECT_DIRECTION.md` and the entry-point/status links instead of silently following an older recommendation.
