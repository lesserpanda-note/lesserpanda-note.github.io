# Tasks: 보안 권고는 CRITICAL·HIGH만 다이제스트에 싣기           (specs/37-advisory-severity/tasks.md)

spec: `specs/37-advisory-severity/spec.md` (2026-12-13 master 합의).

## 검증 계약 (AC → 이걸로 증명)
| AC  | 증명 테스트 / 검증 | 계층 |
|-----|------------------|------|
| AC1 | `scripts/test_select_digest.py`: MEDIUM·LOW Spring Security 권고(cve-2026-59329 LOW 등) → 제외 사유에 등급이 드러남. 실데이터 `candidates` 출력의 `excluded`에서 같은 사유 확인 | pure, edge |
| AC2 | `scripts/test_select_digest.py`: CRITICAL·HIGH 권고(cve-2026-59367·cve-2026-59330) → 제외되지 않고 tier 0. 기존 상한 사례가 그대로 통과 | pure |
| AC3 | `scripts/test_select_digest.py`: 제목 CRITICAL·패널 MEDIUM(cve-2026-59273), 제목 HIGH·패널 MEDIUM(cve-2026-59349) → 제외. 반대 방향(제목 MEDIUM·패널 HIGH, 합성) → 후보, tier 0 | pure |
| AC4 | `scripts/test_select_digest.py`: 패널에 없음 / 패널 등급이 null → 제목 등급으로 판정(HIGH는 남고 LOW는 제외). 둘 다 없음 → 후보, tier 0 | pure |
| AC5 | `scripts/test_select_digest.py`: 기존 `NODE_SECURITY_CASES`와 Node.js Security tier 사례가 수정 없이 통과 | pure |
| AC6 | `scripts/test_select_digest.py`: Foojay Java4Shell·Cloudflare ruby2shell → 제외되지 않고 tier 0 | pure |
| AC7 | `scripts/test_select_digest.py`의 `check` CLI 사례: MEDIUM 권고가 실린 날 → exit 1과 그 링크. 후보를 저장한 뒤 `security.json`의 등급을 바꿔도 결과가 같음. `--date` 검사도 같음 | pure, edge |
| AC8 | `git diff --stat origin/main...HEAD -- data scripts/fetch_news.py assets index.html`이 비어 있음. `scripts/test_security.py` 통과 | edge |
| AC9 | `CLAUDE.md`·README·SKILL.md·클라우드 지시문에서 "any security advisory"·"모든 보안 권고"가 0건이고 CRITICAL·HIGH 기준이 있음을 `grep`으로 확인. 클라우드 지시문은 저장본과 보낸 본 비교 | glue |

## 마일스톤
현재: 완료(2026-12-20). M2 게이트 master 확인, DoD 충족, 이슈 닫음
다음: 없음

### M1: 스크립트·테스트·CLAUDE.md (PR 하나)
- 다룸: 등급에 따른 제외와 tier, `candidates` 출력에 판정 등급 기록, `check`의 같은 등급 사용, `CLAUDE.md` 세 문단(README는 문구가 어긋날 때만) · 관련 AC: AC1~AC8, AC9(repo 부분)
- 병렬: 없음(파일이 겹치고 분량이 작음)
- 시작 커밋: 8dcd2c8
- [x] 게이트 M1: AC1~AC7 테스트 green + 나머지 `scripts/test_*.py` green + 11-20 수집분 실데이터 관찰(Spring 권고가 패널 등급 CRITICAL·HIGH만 후보에 남음) + AC8 diff 확인 → /gate-review → /code-review → PR 생성까지 (2026-12-13: 테스트 5개 파일 통과, 11-20 수집분에서 Spring 권고 15건 유지·37건 제외, AC8 diff 없음, /gate-review 지적 해소, /code-review 지적 0건, PR #38)
- 수정 기록:
  - `1 | Opus 5.5 | cve-2026-59349 테스트 제목을 news.json 원본으로 정정·현재/다음 갱신·AC5/AC6 제외 여부 사례 3건 추가·exclude_reason/check docstring에 severity 설명 | 해소(두 축 재리뷰 지적 없음)`
- [x] 머지: #35 M2의 12-14 07:00 실행 관찰이 끝난 뒤(그 전에는 PR을 열어 두기만 한다) — 2026-12-14 관찰 후 머지(`0c558a3`), 배포 성공

### M2: 루틴 지시문 + 실행 확인
- 다룸: 클라우드 지시문·로컬 SKILL.md의 "릴리스·보안 권고"와 "카테고리 안 순서" 문단, 제외 규칙 목록, 다음 실행 관찰 · 관련 AC: AC9(repo 밖)
- 선행: M1 머지, #35 M2 게이트 통과
- 병렬: 없음(두 지시문은 같은 문구를 써야 한다)
- 시작 커밋: 0c558a3
- 진행: 2026-12-14 클라우드 지시문(19550자) 저장본이 보낸 본과 일치하고 다른 설정은 그대로임. SKILL.md 세 문단 반영. AC9 grep: 두 지시문과 `CLAUDE.md`에 "모든 보안 권고" 0건, CRITICAL·HIGH 기준 있음
- [x] 게이트 M2: 두 지시문의 기준 일치, 클라우드 저장본 비교 일치 → 반영 후 첫 07:00 실행에서 `check` 통과와 `digest-status.json` 확인 → master 확인 (2026-12-20 master 확인. 같은 날 AC9 grep 재확인: 클라우드 지시문 24532자와 로컬 SKILL.md 모두 "any security advisory"·"모든 보안 권고" 0건, CRITICAL 기준 있음)
- 참고: Spring 권고는 드물게 나오므로 첫 실행에 MEDIUM·LOW 권고가 없을 수 있다. 그때는 실제 제외를 관찰하지 못했다고 적고, M1의 실데이터 관찰을 근거로 삼는다.
- 관찰(2026-12-15 07:00, `c433d0a`): 후보 69건·선별 7건, 실행 안의 `check`가 `ok: 7 highlights`. 직전 커밋으로 `candidates`를 다시 만들어 돌린 `check`도 같은 결과. 창 안에 Spring 권고가 없어 MEDIUM·LOW 제외는 관찰하지 못함(제외는 `quiz` 2건뿐) — M1의 11-20 실데이터 관찰(15건 유지·37건 제외)을 근거로 삼음. `digest-status.json`의 `dropped`·`skipped` 비어 있음

## 완료 정의 (DoD)
- [x] 전체 AC 검증 통과 · /verify 통과 · 영향받은 문서 갱신 · /gate-review · /code-review
  - 2026-12-20: `scripts/test_*.py` 다섯 개가 main 기준으로 모두 통과(select_digest 181건 포함). 이 이슈의 repo 코드 변경은 M1의 PR #38뿐이고 M2는 repo 밖 지시문만 바꿨으므로, /gate-review와 /code-review는 M1에서 같은 diff에 대해 통과한 결과(지적 해소, 0건)를 DoD로 삼고 다시 돌리지 않음
