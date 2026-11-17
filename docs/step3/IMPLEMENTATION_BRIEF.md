# Step3 — frontend 3-panel dashboard / multi-SaaS Diff UI

2026-11-17 KST. Latest user explicitly authorizes Step3, not roadmap integration/live rollout. Root `/home/jhheo51/projects/optimesh`; host `127.0.0.1:6768`; existing frontend owner `8937f1ba-9d70-4893-b110-49068ebbb377`, project `prj_96ed1d6510c3048f`, workspace `wks_e619415517da936f`. Reuse this persistent owner/runtime unchanged. Baseline HEAD `60ab0b1c5b3bdf29f7d3772f07293d4ca423d400`; clean observed before dispatch.

Read AGENTS/STATE, docs/step2/ACCEPTANCE, frontend README/source/tests and this latest scope. Older AGENTS/preflight references to Prompt2 waiting are historical; parent final-status AGENTS edit was blocked and is not permission to retry that protected write. Preserve 1+1/Web+CLI/NAVERWORKS roadmap; do not implement it here.

## Ownership / safety

Write frontend/** and new sanitized docs/step3/producer/** only. Parent owns root/shared docs, contracts, backend, Git and QA. Do not modify backend, contracts/DDL, dependencies/lockfiles or old tests/reports/evidence merely to force green. Add focused tests and preserve existing assertions; if an old UI-specific locator genuinely changes, document exact justified test diff instead of weakening behavior. No install/upgrade, system changes, actual credentials, SaaS writes, deployment, git commit/push or another project phase. Reuse installed Chromium/project browser runtime; do not download if already available. Existing theme is Supabase-like dark/emerald; preserve tokens and components. Mira's actual handle is not identified in team-control, so do not invent a design approval or new designer session. User explicitly specifies new layout; retain existing visual language, no unrelated redesign.

## User requirements and reconciled behavior

1. Desktop three actual simultaneous panels: left connected SaaS/source status + 55->100 health gauge + Quick Scan + Mock Sandbox toggle; center natural-language command + actual ExecutionPlanCard; right metadata tree + Audit Trail timeline. Responsive 390px/keyboard/accessibility/reduced motion; data readability at desktop1440/1280, no horizontal body overflow.
2. Each item: provider badge GitHub/Supabase/Notion, HIGH/MEDIUM/LOW risk badge, red Before/green After JSON diff (text labels, not color alone), individually selectable, Approve & Execute(selected count), Reject, verified execution then 1-Click Rollback. Use existing shadcn/Radix components; do not build a separate fake dashboard or generic sample data.
3. Header PM/DEV/ADMIN switch. HIGH RLS cannot be selected/approved by PM; enforce UI handler/button/checkbox/select-all and existing BFF/backend role policy, not merely CSS. DEV may act only on its existing github/supabase scope, PM notion only, ADMIN all. Clear incompatible selections and pending confirmation on identity/context changes. Never accept browser actor_role as authority.

### Genuine API fork: safe default fixed

Current backend contract has only scan/plan/approve/rollback. Parent asked structured choice: local review rejection preserving4POST vs explicit fifth reject API for durable REJECTED. Clarify timed out, so **no contract expansion is authorized**. Implement Reject as explicit **'이 화면에서 검토 거절 — 서버 계획은 PENDING 유지'**. Clear selection, prevent execution of that dismissed review in the current UI, no fake REJECTED backend state, no invented server audit/no network mutation. Explain it visibly, not just in docs. Do not add reject endpoint or encode rejection as approve([]). Report durable rejection unsupported.

### Role/session and mode boundaries

Role switching is actual server-verified **explicit local Mock demo only**; production role cannot be changed by a dropdown. Existing local BFF has trusted server-only admin fixture/secret and strict loopback/Origin/Host/CSRF. If minting per-role local tokens for the SAME local demo owner/workspace, do so only behind all existing explicit local-mode checks, short fixed expiry and strict PM/DEV/ADMIN input, secure verification of source admin fixture. Rotate opaque sessions, invalidate prior session, never return JWT/key or let browser pick owner/path/backend URL. Production role-change requests must be refused; production header shows verified role and explains lock. Preserve login/logout/expiry/CSRF/body-role injection protection.

Mock mode toggle must not connect real SaaS, reset DB or make a privileged backend/config switch. It may enter/leave the explicitly configured local sandbox session, clearing UI/cache/selection/dialog and invalidating session as appropriate. Disabled/unconfigured/production state must be honest and explain why. Provider icons in Mock are simulated source fixtures, NOT live connected services.

### Honest data / risk / audit

Use actual four-API responses. Health updates from completed scan after approved execution/rollback, no hardcoded timer/score or fictitious push. No state GET/stream API exists; refresh is manual/read-only plus response-driven updates. Natural-language input invokes existing planner; local mode explicitly says rules, not live AI.

Plan wire has no risk field. Derive risk from canonical supported changes and matching scan severity, fail closed for unknown changes; Critical->HIGH, Medium->MEDIUM, Low->LOW. RLS HIGH regardless of missing/stale scan. Do not extend backend response or infer safe risk from prompt text. Existing RBAC remains ultimate enforcement.

Scan only supplies observed issues, not a full provider inventory. Tree must accurately show observed resource metadata plus verified actual receipts/rollback results; update confirmed values after100/55 without inventing unknown healthy resources. Label observed coverage and last server collection time. Clear cross-workspace/identity/mode state, handle scan/plan races and stale responses.

Audit timeline displays actual server append-only records and original timestamps/actors/results, read-only. Can merge observed plan audits by ID in current context; no fake client audits, global-history claims or cryptographic/admin-tamper-proof guarantee. Keep attempted/verified/unknown/error distinction and no automatic write retries. Error/disconnect/stale responses never fabricate100, successful rollback or mutation.

Approval and rollback retain explicit review/confirmation and anti-double-submit. User's '1-Click Rollback' means discoverable rollback control after verified EXECUTED, not removal of safeguards. Fix keyboard close/focus restoration in the newly touched Step3 dialog flow and test it under this new gate; don't overwrite/clear old paused StageB gate.

## TDD / delivery gates

Use test-driven-development. Preserve actual behavioral RED/GREEN logs; setup/import failures are not behavioral RED. Unit: risk and role scope, mixed/select-all/count, UI-local rejection no backend transition, source/context invalidation, post-action metadata/audit, session switch and production denial, malformed role, no token/path/body-role leakage and old auth/security tests. Run full frontend unit/type/build with installed dependencies.

Run actual uvicorn+Next+Chromium fresh local fixture and actual BFF/backend, not browser API route mocks: scan55, plan5, PMHIGH disabled (backend forged bypass403), permitted PM subset60->55, DEV scope and ADMIN full100->55, exact nonselected preservation/audits/idempotency, Reject nonmutation, sandbox toggle/context clearing, session expiry/401, keyboard Dialog Escape+focus, narrow390 and desktop screenshots. Keep dedicated fixture and owned process cleanup; never touch user .data.

Use one fresh ignored evidence run under docs/step3/producer/evidence/run-<unique>/, verify git check-ignore first, and bound TMPDIR/HOME/cache/DB outputs to authorized owned storage compatible with host policy. Batch execution/capture/aggregation to avoid per-file outside-workspace permission prompts. Never widen runtime mode. Raw evidence and private identity files remain ignored/local only. Preserve every child RC/stdout/stderr; aggregate unique counts programmatically, do not sum retries as new coverage.

Deliver sanitized docs/step3/producer/REPORT.md, SETUP.md, CAPABILITIES.md, file/hash manifest in ignored evidence, exact actual tests/screenshots/known limitations and cleanup. No fabricated Mira approval, LLM/live provider/production audit immutability or whole-product acceptance. Stop after delivery for parent freeze+independent QA; do not commit/push.
