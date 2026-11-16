# OptiMesh project working context

Before planning or implementing in this repository, read:

1. `docs/PROJECT_DIRECTION.md` — project-operations product + Salesforce extension (1+1), corrected hiring context and submission requirements. `docs/CLI_DESIGN.md` explains the proposed shared-core CLI, not implemented commands.
   `docs/TARGET_ROLES.md` fixes the two analysis targets: the user's Hyundai AutoEver new-graduate Salesforce posting and Clovis's 2026 new-graduate Salesforce posting. The latter is closed; the exact original URL for the user's first image is still a submission prerequisite. Do not substitute the earlier experienced-role posting or merge conditions from different recruitment rounds.
2. `docs/PROMPT2_READINESS.md` — actual pre-Prompt-2 tests, unchanged contracts, current closed/non-archived session state and the receive/reconcile gate. Readiness is not feature acceptance.
3. `STATE.md` and `docs/CONTINUATION_PLAN.md` — actual implementation/QA status and allowed current stage.
4. `CONTRACTS.json` — existing technical/wire/schema contracts. A strategy proposal does not silently migrate these contracts.
5. `docs/CHECKPOINT.md` — source checkpoint, exclusions and known limitations.

## Direction to preserve

- The product anchor remains Jira Cloud + Confluence Cloud: diagnose whether project owners, tasks and document links comply with explicit operational policies, and execute only human-approved bounded changes.
- Preserve the original MeshMesh-inspired Diagnose → Plan → Approve(HITL) → Execute & Verify → Rollback loop. A career target must not silently replace this product identity.
- Salesforce CRM is the +1 application/career-evidence track sharing the same core, not a replacement product. The user targets Hyundai AutoEver new-graduate recruitment; the separate experienced-role posting's 3-year requirement is not their new-graduate requirement.
- **NAVER WORKS integration is a user-required final-submission deliverable**, not an optional item to drop. Account/permission/live verification can be blocked; do not relabel a mock or a bot message as full service administration.
- The Salesforce-first/Jira-Confluence-deferred advice was superseded by the user's explicit 1+1 correction. Preserve existing GitHub/Notion/Supabase code; Supabase/PostgreSQL remains the internal data platform.
- Keep Next.js Web; a future thin CLI must share FastAPI authorization, canonical plans, human approval and audit. Current app.cli only has init/serve. CLI questions/design do not authorize new code or API/schema changes before Prompt 2 is received and reconciled.
- The user approved the 1+1 and Web + CLI direction and requested pre-Prompt-2 preparation. Bounded existing local regression/build checks and readiness documentation are complete; implementation and combined independent QA remain paused. Do not treat a missing Prompt 2 as received or append all future integrations to its scope.
- Python, Supabase and Redshift are not interchangeable analysis methodologies. Redshift is not an MVP prerequisite.

## Scope and evidence discipline

- **Current authorized task (Prompt 2 received):** bounded Step2 adapters/Mock/API compatibility implementation, governed by `docs/step2/IMPLEMENTATION_BRIEF.md`. User explicitly chose GH-02 safe-candidate diagnosis only; block all branch deletion/restoration. No roadmap integrations, business CLI, semantic-AI expansion or old combined browser-QA repair are included. Earlier pre-Prompt-2 records are historical, not evidence that this prompt is still missing.
- Follow the latest explicit user task. Direction documentation alone does not authorize resumed implementation, remote API writes, migrations or deployment.
- Preserve original contracts/migrations and historical evidence. Propose reviewed compatible changes before extending hard-coded provider/permission boundaries.
- Keep implemented code, mocked/local tests, planned capabilities and live acceptance separate. Salesforce/NAVER WORKS are not implemented merely because they appear in the direction document.
- Keep synthetic data distinct from real customer outcomes. Never import experienced-role conditions into a new-graduate posting or infer clipped qualification text.
- If the user changes the direction, update the decision history in `docs/PROJECT_DIRECTION.md` and the entry-point/status links instead of silently following an older recommendation.
