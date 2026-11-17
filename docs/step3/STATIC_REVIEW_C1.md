# Step3 candidate1 independent static review — FAIL

- Reviewed baseline `60ab0b1c5b3bdf29f7d3772f07293d4ca423d400`.
- Parent frozen target: `docs/step3/evidence/parent-candidate1.json`, 117 files, tree `185ae68b2954125b57e59f07a601284fd26689d04ebaeb690076d292417848bc`.
- Independent reviewer `deleg_829d2676` returned `passed:false`, no blocking security findings, three logic defects. This is static/component/reducer evidence, not live-provider or whole-product acceptance.
- Producer success replay does not override this FAIL. Candidate1 source and original evidence must remain fixed until current independent QA captures failures and stops. Product repair belongs to original FE owner only, not QA.

## Blocking findings

1. **S3-C1-R1 / P1 — partial-success manual recovery blocked.** `frontend/src/components/plan-panel.tsx:16,33` enables rollback only for fully verified `EXECUTED`. A deterministic partial execution response can be `APPROVED` with one verified successful write and another confirmed failed write. Existing durable backend permits manual rollback of applied changes in ERROR, but UI disables its recovery dialog. Independent reviewer reported actual SSR reproduction. Separate full-success presentation from rollback-review eligibility; preserve uncertainty/conflict/already-attempted-rollback protections. Exercise real backend partial success and restoration, not just an artificial success label. Do not change backend permission/status contracts.
2. **S3-C1-R2 / P2 — incorrect observation timestamp after failed rollback.** `frontend/src/lib/review.ts:35-38` reprocesses historical execution receipts and assigns the latest same-resource audit timestamp, including a later ROLLBACK audit. T1 verified execution followed by T2 unknown rollback retains old actual but labels it execution-verified at T2. Reviewer executed the reducer and reproduced this. Bind observations only to matching operation/audit provenance; absent new verified actual must not advance prior observation time. Preserve UNKNOWN/error warning. If no matching time can be established, display unavailable rather than inventing it.
3. **S3-C1-R3 / P2 — actual approval risk evidence lost.** `frontend/src/lib/review.ts:26-29,41` and `workbench.tsx:58`: plan generated before scan -> matching Quick Scan -> permitted Notion approval uses current scan, but executed UI reads null original `planEvidence` and mislabels MEDIUM as unknown HIGH. Reviewer executed reducer and risk calculation. Preserve exact matching evidence actually used at approval; test plan-before-scan and PENDING re-scan orders without trusting unrelated workspace/diff evidence.

## Nonblocking suggestions (not automatic repair scope)

- Lost/malformed local role PATCH response can leave the UI's old role while server session rotated; reconcile verified session before allowing more operations.
- Client workspace prevalidation currently accepts malformed hyphen positions; backend UUID validation remains authoritative.

## Independent QA addendum

Current QA owner must preserve its existing work and candidate1 hashes. Finish the currently running bounded batch, then add deterministic executable assertions for R1/R2/R3 under its exclusive ignored `docs/step3/evidence/independent-qa1/` directory. Record original failures (including actual assertions and RC), not setup/import failures. Do not weaken tests or alter product source. If real partial-execution setup is unavailable, explicitly distinguish component-level reproduction from unexecuted real-backend partial recovery. Record completed gates, failures, any blocked checks, and candidate1 LOCAL FAIL in `docs/step3/QA_REPORT.md`; clean up owned processes and stop. Do not repair or launch a follow-on candidate. Parent will coordinate the original producer after QA is idle and evidence is preserved.
