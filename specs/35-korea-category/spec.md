# Spec: 국내 IT 업계 카테고리(Korea)            (specs/35-korea-category/spec.md)

이슈 #35. 2026-12-12 master와 합의(카테고리 이름 `Korea`, 피드는 바이라인네트워크 하나, IT조선 보류).

## 1. 의도 (무엇을·왜·누구를 위해)
- 무엇을: 국내 IT 업계 소식을 13번째 카테고리 `Korea`로 매일 검토해 다이제스트·사이트·메일에 싣는다.
- 왜:
  - 지금 국내 소식은 기술 블로그(Toss·카카오·NAVER D2·당근, 모두 Architecture) 엔지니어링 글뿐이고, 업계 뉴스(국내 기업의 기술 결정, 보안 사고, 규제)는 없다.
  - master의 07:00 "Morning tech briefing" 루틴이 웹 검색으로 국내 IT 소식을 다루지만, 검색이 지난 24시간을 정확히 잡지 못한다(12-10 실행이 스스로 "12/7~12/9 발행분을 썼다"고 보고). RSS 수집과 기존 선별 규칙으로 옮기면 기간과 품질이 다른 카테고리와 같아진다.
- 이걸로 master가 할 수 있게 되는 것: 아침 다이제스트 메일 한 통에서 개발 뉴스와 국내 IT 업계 소식을 함께 보고, 아침 브리핑은 일반 뉴스·경제만 맡긴다.

## 2. 인수조건 (AC)
- [ ] AC1 (수집): Given 바이라인네트워크 피드(`https://byline.network/feed/`), When `fetch_news.py`가 돌면, Then 그 글이 `data/news.json`에 `category: "Korea"`, `source: "Byline Network"`로 들어온다. GitHub Actions에서 피드와 기사 본문이 열리는 것은 2026-12-12 probe로 확인했다(피드 20건, 기사 200 OK).
- [ ] AC2 (선별 기준): Given `Korea` 후보, When 루틴이 고를 때, Then 다른 카테고리와 같이 하루 최대 3건·빈 날 허용이고, 다음만 통과한다 — 국내 기업·기관의 기술 결정(수치가 있는 것), 대형 장애·보안 사고, 개발과 서비스 운영에 영향을 주는 국내 규제·정책, 국내 개발 현장의 도구 전환. 인터뷰 속 전망, 의견, 제품 리뷰, 투자·인사·실적·광고 기사는 통과하지 않는다. 국내 관점이 없는 해외 소식(국내 매체가 옮긴 Anthropic 출시 등)은 `Korea`로 싣지 않는다 — 원래 카테고리 출처가 있으면 그쪽, 없으면 싣지 않는다. 기준 확인 사례: 12-11 바이라인 12건 중 "뉴타닉스 AI 토큰비" "중소 금융사 60억원 해킹"은 통과, "에임인텔리전스 2027년 핵심 타깃" "[리뷰] PS5" "틱톡 이커머스"는 탈락.
- [ ] AC3 (스크립트 제외 — 리뷰): Given 바이라인 제목이 `[리뷰]`로 시작, Then `select_digest.py candidates`가 제외 사유와 함께 `excluded`에 넣는다. 실제 제목 "[리뷰] PS5 없이 PS5 게임을 즐기는 방법"이 테스트로 고정된다. `[단독]` 등 다른 머리표는 남는다.
- [ ] AC4 (한 줄 제목 검사): Given 그날 하이라이트 중 `headline`이 없거나 40자를 넘는 것이 있으면, When `check`를 돌리면, Then 그 항목을 짚는 위반 줄을 내고 실패한다. 12-11의 43자·50자 사례가 테스트로 고정된다. 40자 이하는 통과한다. 이미 보관된 날(headline 도입 전)은 검사하지 않는다.
- [ ] AC5 (사이트): Given `Korea` 하이라이트·뉴스, Then 다이제스트·최신 뉴스 필터·아카이브에 다른 카테고리와 겹치지 않는 고유 색으로 라이트·다크 모두에서 보인다.
- [ ] AC6 (메일): Given `Korea` 하이라이트, Then `build_digest_mail.py`가 카테고리 순서 맨 끝(DataScience 다음)에 고유 색으로 싣는다.
- [ ] AC7 (문서 동기화): `CLAUDE.md` 카테고리 표(13개, "Thirteen")와 범위, 로컬 백업 SKILL.md와 클라우드 루틴 지시문의 카테고리 목록·순서, README 소스 목록이 같은 13개를 말한다.
- [ ] AC8 (실행 확인): 머지 후 첫 수집에서 `news.json`에 `Korea` 항목이 생기고, 그다음 07:00 클라우드 실행이 `Korea`를 검토한다 — 실었거나, `passed_over`에 사유가 남는다.
- [ ] AC9 (아침 브리핑 축소): AC8 확인 뒤 "Morning tech briefing" 루틴은 국내 IT·개발 트렌드·Java/Spring을 빼고 일반 뉴스·경제만 다룬다. master 확인 후 바꾼다.

## 3. 범위 & 비목표
- 포함: 피드 1개 추가, `Korea` 카테고리, `[리뷰]` 제외, headline 40자 검사, 사이트 색, 메일 색·순서, 문서·두 루틴 지시문 갱신, 아침 브리핑 지시문 축소.
- 하지 말 것(non-goals):
  - 요즘IT 수집 — Actions에서 405로 막힌다. User-Agent를 바꿔 우회하지 않는다.
  - IT조선 등 종합 매체 — 하루 100건 이상이라 보류. 몇 주 운영 뒤 놓친 소식이 보이면 별도 이슈로.
  - 기존 국내 기술 블로그(Toss·카카오·NAVER D2·당근)의 카테고리 변경 — Architecture 유지.
  - `reclassify()`로 해외 소식을 `Korea`에서 다른 카테고리로 옮기는 자동 재분류 — "피드 카테고리 유지" 규칙대로 모델이 싣지 않는 것으로 처리.
  - 팀원별 카테고리 메일 — 별도 작업.

## 4. 제약
- 스택 / 런타임: Python 3.12(Actions)·표준 라이브러리 + feedparser, 정적 사이트(vanilla JS/CSS).
- 따라야 할 기존 컨벤션: 카테고리 이름은 영문 한 단어, 피드는 `FEEDS` 튜플 `(url, source, category)`, 테스트는 plain assert 스크립트(`scripts/test_*.py`), 다이제스트 한국어는 합쇼체(headline 제외), repo 커밋은 영어.

## 5. 파일/모듈 계약
- 계층: 순수 로직(`select_digest.py` 규칙, `build_digest_mail.py`) → 경계(`fetch_news.py` 수집) → 배선(사이트 CSS, 루틴 지시문).
- 새/수정 파일과 책임:
  - `scripts/fetch_news.py`: `FEEDS`에 바이라인 추가, 상단 카테고리 주석에 `Korea`.
  - `scripts/select_digest.py`: `[리뷰]` 제외(바이라인 한정), `check`에 headline 검사.
  - `scripts/test_select_digest.py`: AC3·AC4 사례.
  - `scripts/build_digest_mail.py`·`test_build_digest_mail.py`: `Korea` 색·순서.
  - `assets/style.css`: `.cat-Korea`.
  - `CLAUDE.md`·`README.md`: 표·소스 목록.
  - repo 밖: 로컬 SKILL.md, 클라우드 루틴 지시문(trig_01Cijh5…), 아침 브리핑 지시문(trig_013k…).

## 6. 자기검증 방법
- 순수 로직: `python3 scripts/test_select_digest.py`, `python3 scripts/test_build_digest_mail.py` green, 나머지 세 테스트(`.venv`) green.
- 경계: 로컬에서 `fetch_news.py` 실행 후 `news.json`에 `Korea` 항목 확인(커밋하지 않음), 머지 후 Actions 실행 결과로 AC8 확인.
- UI: 사이트를 띄워 `Korea` 필터·색을 라이트·다크에서 확인.
- 지시문: 저장된 클라우드 지시문이 보낸 내용과 같은지 비교.

## 7. 리스크
- 바이라인이 Actions IP를 나중에 막을 수 있다(일반 요청 UA는 이미 403). 수집 실패는 기존 재시도·로그로 드러나지만 알림은 없다.
- `Korea` 후보 대부분이 탈락하는 날이 많을 수 있다. 빈 날은 정상이지만 몇 주 동안 0건이면 피드 선택을 다시 본다.
- 아침 브리핑 트리거는 `job_config`가 약 113KB(시스템 프롬프트 포함)라 API로 지시문만 바꾸려면 전체를 다시 보내야 한다. 실수하면 그 루틴 설정이 깨진다 → claude.ai 루틴 화면에서 master가 직접 고치거나, 보내기 전후 전체를 비교한다.
