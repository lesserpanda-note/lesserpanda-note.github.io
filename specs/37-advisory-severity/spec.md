# Spec: 보안 권고는 CRITICAL·HIGH만 다이제스트에 싣기            (specs/37-advisory-severity/spec.md)

이슈 #37. 2026-12-13 master와 합의(Q1·Q2 추천안 수용).

## 1. 의도 (무엇을·왜·누구를 위해)
- 무엇을: 다이제스트에 오르는 보안 권고를 심각도 등급으로 거른다. CRITICAL·HIGH는 지금처럼 최우선으로 싣고, MEDIUM·LOW는 보안 패널에만 남긴다.
- 왜:
  - 지금은 보안 권고가 등급과 무관하게 모두 최우선(tier 0)이라, LOW 권고도 메이저 릴리스보다 먼저 자리를 차지한다.
  - `data/security.json` 157건(2026-01-13~12-11) 중 다이제스트 후보가 되는 Spring Security 권고는 56건이고, 그중 40건이 MEDIUM·LOW다(CRITICAL 1, HIGH 15).
- 이걸로 master가 할 수 있게 되는 것: 다이제스트에 보안 권고가 실렸다면 바로 확인할 만한 것이라고 믿을 수 있다. 나머지는 필요할 때 보안 패널에서 본다.

## 2. 인수조건 (AC)
- [ ] AC1 (낮은 등급 제외): Given 등급이 MEDIUM 또는 LOW인 Spring Security 권고, When 후보를 뽑으면, Then 고를 수 있는 후보에 오르지 않고, 제외 목록에 등급을 알 수 있는 사유와 함께 남는다.
- [ ] AC2 (높은 등급 유지): Given 등급이 CRITICAL 또는 HIGH인 Spring Security 권고, Then 후보에 오르고 tier 0이다. 하루 10건·카테고리당 3건 상한은 그대로 적용된다.
- [ ] AC3 (현재 등급 기준): Given 제목에 적힌 등급과 보안 패널의 등급이 다른 권고, Then 패널의 등급으로 판정한다. 실제 사례: cve-2026-59273은 제목이 CRITICAL, 패널이 MEDIUM이라 제외된다. cve-2026-59349는 제목이 HIGH, 패널이 MEDIUM이라 제외된다.
- [ ] AC4 (등급을 찾는 순서): Given 패널에 없거나 패널에 등급이 없는 Spring Security 권고, Then 제목의 등급으로 판정한다. 제목에도 등급이 없으면 후보에 남기고 tier 0으로 둔다(등급을 모르는 권고를 조용히 버리지 않는다).
- [ ] AC5 (Node 보안 릴리스 유지): Given 등급이 없는 Node.js Security 공지, 또는 그 공지와 24시간 이내에 나온 Node 릴리스, Then 지금처럼 후보에 남고 tier 0이다.
- [ ] AC6 (등급 없는 CVE 글 유지): Given 제목에 CVE 번호가 있는 다른 출처의 글(예: Foojay·Cloudflare의 Java4Shell 글), Then 지금처럼 후보에 남고 tier 0이다.
- [ ] AC7 (커밋 전 검사): Given 다이제스트에 AC1로 제외된 권고가 실려 있으면, When `check`를 돌리면, Then 실패하고 그 항목을 가리킨다. 후보를 뽑은 뒤 패널의 등급이 바뀌어도 `check`는 후보를 뽑을 때의 등급으로 판정한다. 여러 날을 보충할 때의 날짜별 검사도 같다.
- [ ] AC8 (패널 불변): Given 어떤 등급의 권고든, Then `data/security.json`과 사이트의 보안 패널에는 지금과 똑같이 나온다.
- [ ] AC9 (문서 동기화): `CLAUDE.md`의 선택 규칙, 로컬 백업 SKILL.md, 클라우드 루틴 지시문이 같은 기준을 말한다. "모든 보안 권고가 기준을 넘는다"는 문장은 어디에도 남지 않는다.

## 3. 범위 & 비목표
- 포함: 보안 권고의 등급 판정, 후보 제외, 커밋 전 검사, 세 문서의 규칙 갱신.
- 하지 말 것(non-goals):
  - 이미 발행된 다이제스트(`digest.json`·`archive.json`의 과거 날짜) 수정
  - 패널 전용 출처(Go Vulnerability DB·Oracle·OpenJDK·Python Security·rust-lang)를 다이제스트 후보로 올리는 것
  - 나중에 MEDIUM에서 HIGH로 올라간 권고를 다시 후보로 올리는 것(§7)
  - 제목만으로 등급을 알 수 없는 글의 심각도 추정
  - tier 1 오분류(#25), Go RC 제외(#26), 중요도 점수화(#22)
  - 피드 추가·삭제
  - 요청 안 한 리팩터·헬퍼·추상화
  - 손대지 말 것: `scripts/fetch_news.py`의 수집·등급 산정, `data/news.json`·`data/security.json`의 형식, 사이트 화면

## 4. 제약
- 스택: Python 3.12(Actions)와 로컬 루틴의 python3. 의존성은 추가하지 않는다.
- 컨벤션: `scripts/`의 기존 형식, 영어 코드 주석·커밋 요약. 코드 변경은 `feature/37-advisory-severity` 브랜치와 PR로.
- 순서: 두 루틴 지시문은 #35 M2의 12-14 07:00 실행 관찰이 끝난 뒤에 바꾼다. 같은 지시문을 고치는 작업이라 관찰 결과가 섞이지 않게 한다. 코드와 `CLAUDE.md`도 그 관찰 뒤에 머지한다(루틴이 main의 스크립트를 쓰기 때문).

## 5. 파일/모듈 계약
- 계층: 순수 판정(권고 + 등급 → 제외/tier) → 경계(`news.json`·`security.json` 읽기, `candidates` 출력과 `check` 입력) → 배선(두 루틴 지시문).
- 수정 파일:
  - `scripts/select_digest.py`: 등급에 따른 제외와 tier 판정. `check`가 같은 등급으로 판정하도록 `candidates` 출력에 등급을 남긴다.
  - `scripts/test_select_digest.py`: AC1~AC7 사례. LOW 권고를 tier 0으로 기대하는 기존 사례(cve-2026-59329)는 새 규칙에 맞게 바꾼다.
  - `CLAUDE.md`: "Order inside a category", "Releases and advisories clear the bar on their own", "The script judges what a title can decide"
  - `~/.claude/scheduled-tasks/lesserpanda-digest-fallback/SKILL.md` (repo 밖)
  - 클라우드 루틴 지시문 (repo 밖)

## 6. 자기검증 방법
- 순수 로직: `python scripts/test_select_digest.py` 통과(AC1~AC7). 나머지 `scripts/test_*.py`도 그대로 통과.
- 경계: 실제 `news.json`·`security.json`으로 11-20 수집분의 후보를 뽑아, Spring Security 권고가 패널 등급의 CRITICAL·HIGH만 남는지 관찰(AC1~AC3). 작업 전후 `data/security.json`에 변경이 없는지 확인(AC8).
- 배선: 세 문서의 문구 대조(AC9)와, 지시문 반영 후 첫 클라우드 실행의 `digest-status.json` 확인.
- spec 대비 교차 확인은 /gate-review.

## 7. 리스크
- 발행처가 처음에 MEDIUM으로 냈다가 나중에 HIGH로 올린 권고는 다이제스트에 실리지 않는다. 후보는 수집 시각으로 한 번만 심사하기 때문이다. 보안 패널에는 올라간 등급으로 보인다.
- MEDIUM 중에도 우리 환경에서는 중요한 것이 있을 수 있다(cve-2026-59273은 제목에 원격 코드 실행이 있지만 현재 MEDIUM이다). 발행처의 등급을 따르기로 한 결과이며, 패널에서 확인할 수 있다.
- 스크립트와 루틴 지시문의 반영 시점이 어긋나면 지시문은 "모든 권고"라고 하고 스크립트는 제외하는 상태가 생긴다. 이때도 `check`가 스크립트 기준으로 막으므로 잘못 실리지는 않는다.
