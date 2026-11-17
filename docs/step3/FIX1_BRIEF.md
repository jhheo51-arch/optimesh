# Step3 bounded FIX1 — original FE owner only

## Target / prerequisites

Host `127.0.0.1:6768`, root `/home/jhheo51/projects/optimesh`, original FE owner `8937f1ba-9d70-4893-b110-49068ebbb377`, unchanged provider/model/mode. Candidate1 baseline HEAD `60ab0b1c5b3bdf29f7d3772f07293d4ca423d400`, tree `185ae68b2954125b57e59f07a601284fd26689d04ebaeb690076d292417848bc`, 117 files. Independent QA is now idle with no pending permissions; source and old1327 evidence files checked by parent. Candidate1's frontend44 files copied read-only to ignored `docs/step3/evidence/parent-candidate1-source/`. Original candidate and failure logs must remain intact.

Read `docs/step3/STATIC_REVIEW_C1.md`, `docs/step3/QA_REPORT.md` and original IMPLEMENTATION_BRIEF. Independent five assertions ran with4 behavioral FAIL/1PASS, and actual browser R1/R3 failed. Actual backend permits R1 manual restoration ERROR/APPROVED60→ROLLED_BACK55. This is not a hypothetical bug list.

## Allowed writes / preservation

- Only bounded changes under `frontend/**` needed for R1/R2/R3, new focused tests/helpers if necessary, and **new** `docs/step3/producer/FIX1_REPORT.md` plus a fresh ignored producer evidence run directory. Verify ignore before runtime files. Source-owned TMPDIR/HOME/cache/DB inside new ignored run; installed browser/runtime only.
- Do not alter backend/contracts/migrations, dependencies/lockfiles, original tests/assertions, old producer reports/evidence, any QA scripts/evidence/report, parent manifests/briefs, root/shared docs/AGENTS, Git index/commits/remotes, profiles/runtime/settings or other projects. No installs/downloads/live SaaS/LLM/deployment.
- Read-only independent repro: `docs/step3/evidence/independent-qa1/findings.test.ts`, `browser-findings.mjs`, `partial_server.py`, `bounded.py`. If replay requires new paths/runner, copy into your new run and document only setup/path corrections; do not weaken assertions or rewrite old files. Your replay is producer verification, not independent acceptance.

## Required repairs — no unrelated refactor

1. **R1 / partial recovery.** Separate verified full execution presentation from manual rollback-review eligibility. A confirmed partial success (`APPROVED`, ERROR, some verified written receipts and known failed receipts) must permit explicit recovery review and guarded confirmation. Keep unknown/conflict/blocked results fail-closed; no automatic retry, no duplicate recovery after rollback attempted/completed, no permission expansion. Backend remains final authority. Assert the actual rendered button, dialog/handler path, and actual local partial55→60→UI rollback55 with exact state/audit. Keep successful100→55 and uncertain/failed rollback regressions.
2. **R2 / provenance.** Reprocessing original execution receipts during later rollback must not attach ROLLBACK timestamps to execution observations. Bind operation kind and matching actual audit provenance; new unverified/error/UNKNOWN receipt preserves prior confirmed value and observation time plus explicit warning. No fabricated timestamp when matching provenance absent. Test T1 confirmed execution +T2 unknown rollback, repeated responses, mixed success/failure resources, successful rollback advancing to the correct time. Preserve current observed-only/deduplicated audit semantics.
3. **R3 / risk evidence.** Freeze exact matching evidence actually used for approval of this plan. Handle plan-before-scan and PENDING re-scan (Low→Medium) so executed cards retain correct approval-time MEDIUM rather than unknown HIGH or old LOW. Do not trust stale/foreign workspace/diff evidence, alter canonical RLS HIGH or widen PM/DEV/ADMIN scopes. Avoid using a later post-write empty scan as approval evidence.

Nonblocking role-PATCH reconciliation and client UUID-format suggestions are NOT automatically included; no unrelated UX expansion.

## TDD / delivery gates

Load applicable test-driven-development/systematic-debugging skills. Before each production repair, preserve exact RED assertion for that behavior (existing independent failures may be replayed read-only into fresh output; new tests must reach behavioral assertions, not missing-export/import failures). Fix one defect at a time and prove GREEN; keep independent original assertions unchanged. Add durable regression coverage under frontend/tests without altering original10 or old assertions.

After all three: run full frontend unit/typecheck/build; rebuild after source edits before real browser validation; actual Next+BFF+backend+Chromium full roles PM55→60→55/DEV55→95→55/ADMIN55→100→55, local Reject/PENDING nonmutation, role switching/expiry/focus and metadata/audit regressions, plus actual R1 partial and R3 order variants. Report each unique count separately, raw child argv/cwd/stdout/stderr/RC, matching source/build hashes and owned-process cleanup. Preserve any setup failure and correction instead of overwriting it. Generated secrets/cookies must not be printed or copied to public deliverables. Keep runtime DB/keys/session/cache/raw/screenshots ignored.

Deliver NEW FIX1_REPORT with exact files changed, minimal cause/fix per finding, RED/GREEN evidence, original independent assertions' replay outcomes (not independent PASS), baseline invariance, actual results and limitations, manifest for repaired source, process cleanup. Stop idle after delivery. Do not commit/push or dispatch QA. Parent will freeze candidate2 and independently re-review/re-test all required gates. Earlier full producer checks do not automatically cover the repaired source.
