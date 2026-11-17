# Step3 구현과 한계

| 항목 | 구현 / 근거 | 한계 |
| --- | --- | --- |
| 3패널 | 1440/1280 실제 동시 배치, source/health/Quick Scan/Mock, 실제 Diff, 관찰 tree/Audit Trail | 390에서는 한 열. 모든 resource JSON을 첫 viewport에 동시에 펼치는 것은 아님 |
| 소스 상태 | Mock GitHub/Supabase/Notion fixture와 관찰 수 표시 | 라이브 connected 상태/전체 inventory 조회 API 없음 |
| Score | 실제 scan의 health/raw/collected_at, 응답 후 재진단 | timer/push/stream/상태 GET 없음; 마지막 서버 수집 시각이 freshness 근거 |
| Diff / 위험도 | 원본 JSON, provider 및 HIGH/MEDIUM/LOW, canonical+matching scan 근거, RLS 항상 HIGH | closed false→true / rls false→true / owner null→비어 있지 않은 string의 기존 REMEDIATE 형태만 known. 다른 변경·근거 부재는 선택 차단 |
| 역할 | 로컬 명시적 Mock만 server-signed 최대300초 동일 owner/workspace role session, 이전 opaque session 삭제 | Production dropdown/PATCH 전환 금지. 실제 Supabase login은 이번에 미검증 |
| 선택 / 권한 | PM notion 및 HIGH 차단, DEV github/supabase, ADMIN known 범위. handler/select-all/count/confirmation에서 재검사 | UI는 authority가 아님. BFF session role injection과 backend 소유권/범위가 최종 판단 |
| Reject | 화면 내 dismissal, 선택 해제, 해당 검토 실행 차단; 서버 PENDING 유지 | durable REJECTED·reject endpoint·가짜 감사 없음 |
| Rollback | verified EXECUTED 후 discoverable control + 명시적 확인, 실제 receipt/scan55 확인 | 무확인 단일 클릭 실행 아님. 부분/UNKNOWN 자동 복구·운영자 재조정 UI 미지원 |
| Metadata | 현재 컨텍스트의 scan issue + verified actual,100 이후 관측5개 보존, unverified 값 덮어쓰기 금지 | 새 컨텍스트에서 모르는 건강한 자원은 만들지 않음 |
| Audit | 서버 ID별 수신 기록 합치기, 원본 actor/time/result와 JSON, 읽기 전용 | 전역 history 목록·암호/관리자 tamper-proof 보장 아님. 컨텍스트 변경 시 UI cache만 비움 |
| 경계 / 접근성 | epoch/context invalidation, single-flight,401, keyboard Escape/취소 exact focus, labels/focus/reduced motion | 네트워크 장애/실제 provider 실패·production 다중 세션은 live 수락 아님 |

실제 로컬 acceptance evidence는 REPORT를 따른다. 외부 Salesforce/Jira/Confluence/NAVER WORKS 통합, 의미 기반 AI, CLI 확장, 원격 migration·실계정 쓰기·배포를 구현하지 않았다. 기존 GitHub/Notion/Supabase/backend 코드는 보존했다. 전체 제품 및 옛 paused StageB QA의 상태는 부모 소유 문서대로 유지된다.
