# Tasks: 국내 IT 업계 카테고리(Korea)           (specs/35-korea-category/tasks.md)

spec: `specs/35-korea-category/spec.md` (2026-12-13 master 합의).

## 검증 계약 (AC → 이걸로 증명)
| AC  | 증명 테스트 / 검증 | 계층 |
|-----|------------------|------|
| AC1 | 로컬 `fetch_news.py` 1회 실행 후 `data/news.json`에 `category=="Korea"`·`source=="Byline Network"` 항목 확인(결과는 커밋하지 않음). 머지 후 Actions 수집 로그·`news.json`으로 재확인 | edge |
| AC2 | `CLAUDE.md` Korea 범위·선별 규칙 문단 + 두 루틴 지시문에 같은 기준이 들어갔는지 diff 확인. 실제 판단은 AC8 실행의 picks·`passed_over`로 관찰 | glue |
| AC3 | `scripts/test_select_digest.py`: "[리뷰] PS5 없이 PS5 게임을 즐기는 방법"(Byline)은 excluded, "[단독] …"(Byline)은 남음, 다른 피드의 "[리뷰]" 제목은 남음 | pure |
| AC4 | `scripts/test_select_digest.py`: headline 없음·41자 이상(12-11의 43자·50자 사례) → 위반 줄, 40자 → 통과, `--date`로 보관일 검사 시 headline 미검사 | pure |
| AC5 | `/verify`: 로컬 서버로 사이트를 띄워 `Korea` 칩·필터 색을 라이트·다크에서 확인, 기존 12색과 겹치지 않음 | glue |
| AC6 | `scripts/test_build_digest_mail.py`: Korea가 DataScience 다음에 오고 `--categories Korea`가 허용됨 | pure |
| AC7 | `grep`으로 CLAUDE.md·README·SKILL.md·클라우드 지시문에 13개 목록·"Thirteen"/"thirteen" 확인, 클라우드 지시문은 저장본과 보낸 본 비교 | glue |
| AC8 | 머지 후 첫 수집 커밋의 `news.json`에 Korea 항목, 다음 07:00 실행의 `digest.json` 또는 `digest-status.json.passed_over`에 Korea | glue |
| AC9 | master가 브리핑 지시문을 고친 뒤 다음 07:00 브리핑 초안(Gmail draft)에 국내 IT·개발 트렌드가 없음 | glue |

## 마일스톤
현재: M3. 바꿀 브리핑 지시문 전문을 master에게 전달함(2026-12-20), master가 claude.ai 루틴 화면에서 붙여 넣기 대기
다음: 붙여 넣은 다음 날 07:00 브리핑 초안에 경제·일반 뉴스만 있는지 관찰(AC9) → master 확인 → DoD

### M1: repo 변경 (PR 하나)
- 다룸: Byline 피드, `[리뷰]` 제외, headline 40자 검사, `.cat-Korea`, 메일 색·순서, CLAUDE.md·README 13개 동기화 · 관련 AC: AC1, AC3, AC4, AC5, AC6, AC7(repo 부분), AC2(CLAUDE.md 부분)
- 병렬: 없음(파일이 겹치고 분량이 작음)
- 시작 커밋: 350a0e1
- [x] 게이트 M1: AC3·AC4·AC6 테스트 green + 나머지 세 테스트 green + AC1 로컬 수집 + AC5 화면 확인 → /gate-review → PR 머지(이 repo는 자동 머지 허용)
- 수정 기록:
  - `1 | Opus 5.5 | 커밋 분리, docstring·긴 줄, "인사" 번역, 백필 날 headline 검사(HEADLINE_SINCE) | 해소`
  - `2 | Opus 5.5 | /code-review: 한국어 제목의 tier 1 오분류, digest.json headline 검사의 날짜 무시 | 해소. NFC 정규화·[단독][리뷰] 겹침은 후속`

### M2: 루틴 지시문 + 실행 확인
- 다룸: 클라우드 지시문(trig_01Cijh5…)·로컬 SKILL.md에 Korea 목록·순서·선별 기준, 다음 실행 관찰 · 관련 AC: AC2, AC7(repo 밖), AC8
- 시작 커밋: —
- 관찰(2026-12-14 07:00): `digest-status.json`의 `passed_over`에 Korea가 있어 AC8 충족. 다만 Korea 후보 19건이 모두 `byline.network` 글이고, 클라우드 환경이 이 도메인을 차단해(`ENOTFOUND`) 본문을 읽지 못했음. 허용하기 전에는 클라우드 실행에서 Korea가 계속 빔
- 조치(2026-12-14): master가 클라우드 환경의 허용 도메인에 `byline.network`를 추가함. 실제로 읽히는지는 12-15 07:00 실행에서 확인
- 관찰(2026-12-15 07:00, `c433d0a`): `byline.network` 본문을 읽었고 Korea 후보 13건 중 1건(과기정통부 '모두의 AI' 정식 출시)을 실음. headline 28자, `check` 통과
- 관찰(12-20): Korea는 12-20 다이제스트에 1건(카카오 에이전트 마켓)이 실렸고, 후보가 게임 행사·인터뷰 위주라 출처 넓히기를 #52로 분리함
- [x] 게이트 M2: 지시문 저장본 비교 일치 → 다음 07:00 실행에서 AC8 관찰 → master 확인 (2026-12-20 master 확인. 같은 날 클라우드 지시문에 "Thirteen" 계열 3건·Korea 45건 확인)

### M3: 아침 브리핑 축소
- 다룸: 브리핑 지시문에서 국내 IT·개발 트렌드·Java/Spring 제거. Thanos가 바꿀 문장을 준비하고 master가 claude.ai 루틴 화면에서 붙여 넣음 · 관련 AC: AC9
- 시작 커밋: —
- 진행(2026-12-20): 현재 브리핑 지시문(`trig_013kEesSagyd8r68FUbjjLDi`, 1192자)은 Java/Spring·개발/IT 트렌드·국내 IT·주요 뉴스 네 섹션. 바꿀 전문은 경제·주요 뉴스 두 섹션만 남기고 개발자용 마지막 한 줄을 뺌. 수신 주소가 들어 있어 repo에는 싣지 않음
- [ ] 게이트 M3: AC8 확인 후 master가 적용 → 다음 브리핑 초안 관찰 → master 확인

## 완료 정의 (DoD)
- 전체 AC 검증 통과 · /verify 통과 · 영향받은 문서 갱신 · /gate-review · /code-review
