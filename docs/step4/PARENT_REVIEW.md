# Step4 parent verification — candidate1

Status: producer delivery and parent replay verified; independent final acceptance pending. Baseline HEAD `73711326e64c649724864d29bec48ea9931475bd`. Frozen `evidence/parent-candidate1.json` contains124 artifacts including the requested test and portfolio README. No production/backend/frontend/contracts/migrations/dependency/lock/original-test changes.

## Requested backend results actually replayed by parent

New file `backend/tests/test_governance_scenarios.py` has exactly5 collected functions:

| Case | Parent actual result |
| --- | --- |
| 1 full diagnose/approve | PASS:55→100,5 verified receipts/5 correct audits |
| 2 select3 of5 | PASS:page-1/pr-1/table-1 only,2 unchanged,80/2 remaining issues |
| 3 revised scoped plan | PASS:old PENDING unchanged/new PENDING2 different ID/no resource or audit change; API seam only |
| 4 rollback | PASS:100→55,exact original resource rows/metadata,5 appended rollback audits/10 total,repeat no extra effect |
| 5 valid PM HIGH RLS denial | PASS:403 Forbidden/scope_forbidden,all stored rows unchanged; forged body role also refused |

Parent focused5/13 dependency warnings RC0; full452/13warnings RC0; isolated SQL14 RC0. Full452 includes focused5, not457 unique tests. Original94 producer-protected hashes and3 delivered artifacts matched. Actual fresh argv/cwd/raw stdout/stderr/childRC are local at `/home/jhheo51/.hermes/cache/scratch/optimesh-step4-20261117/parent-tests-1/`. This is not a live Supabase/production test.

## Native browser complement / actual QuickStart

Parent used actual installed Chromium + Next+BFF+uvicorn +fresh private SQLite, real pointer/checkbox/textarea/dialog interactions, no business route mocks. Read-only DB snapshots compare actual resources/plans/audits.

- UI-Case2: three selected native checkboxes/count3/confirmationIDs → only selected3 changed,2 unchanged,real receipts/audits3 → explicit UI rollback55/exact original resources.
- UI-Case3: native local Reject clears selection/disables that review/no new POST/exact DB unchanged; revised supported explicit command `fix ids: pr-1,page-1` creates different PENDING2 with saved prompt,old plan PENDING/no new resource or audit effect. Arbitrary semantic feedback/live AI or durable REJECTED is not claimed.
- Actual screenshots were opened by parent:score80/selected3 audit and revised prompt/PENDING2/score55. Screenshot alone is not the earlier action proof; event/DB assertions supply that.

Original runtime attempts remain separate:

1. `parent-browser-1`: initially documented dev --webpack actually failed hydration because current CSP forbids unsafe-eval. This is a QuickStart documentation mismatch. Root README now uses existing `npm run build` + `npm start`, explicit `OPTIMESH_ALLOW_LOCAL_PRODUCTION_BUILD=1` only loopback. App/CSP not relaxed. All original logs retained.
2. `parent-browser-2`: production build RC0 and both actual functional UI rows PASS; final auxiliary all-console-zero assertion caused native/outer RC1 because a missing favicon logs404. Do not call wrapper RC0.
3. `parent-browser-3`: same2 functional rows PASS and pageErrors0; enhanced diagnostic linked404 console.location to `/favicon.ico`. Auxiliary expectation of a Playwright response event failed because automatic favicon did not emit that page event. Do not count replay as2 more cases or call aggregate RC0.
4. `favicon-probe`: real GET `/favicon.ico` confirmed404 with0 business requests. Missing icon is a declared nonblocking asset finding, subject to independent review; not an unexplained console error suppressed by editing product code. Its raw metadata and intentional server143 shutdown remain preserved.

All source120 stayed unchanged. Two fresh production runs followed the portfolio QuickStart with prepared installed dependencies, byte-identical FE47 input copies, fresh private paths and substituted free loopback ports. No clean-machine pip/npm installation is claimed. Every owned server was terminated and waited; private fixtures remain local.

## Pending / remaining limits

Independent QA is evaluating the five assertions, README accuracy/QuickStart, native evidence and favicon classification. Final README status/results may be updated only after verdict; no product feature changes while frozen. Existing Step3/Step2 failures and whole-product PARTIAL/PAUSED remain. Live SaaS/Auth/JWKS/TLS/LLM/remote migration/deployment/roadmap are outside Step4. Old frontend development-guide examples do not override the newly exercised root README production-demo QuickStart.
