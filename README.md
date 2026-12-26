# lesserpanda-note

백엔드·AI 에이전트 개발자를 위한 기술 뉴스 정적 사이트. Java·Spring·Node·AI 등 15개 카테고리의
RSS를 하루 여러 번 모으고, 매일 아침 그날 꼭 볼 소식만 골라 한국어 다이제스트로 정리한다.

👉 **https://lesserpanda-note.github.io/**

## 구조

```
index.html                            화면 (바닐라 HTML/CSS/JS)
assets/style.css                      스타일 (라이트 기본, 상단 버튼으로 다크 전환·localStorage 저장, 토큰은 design/stitch/DESIGN.md)
assets/logo.svg                       로고·파비콘
assets/app.js                         data/*.json 을 읽어 렌더 (다이제스트·보안 공지·뉴스·아카이브·소스) + 검색 + 내 보관함(localStorage) + J/K·/ 단축키
data/news.json                        RSS 수집 결과 (배치가 생성)
data/digest.json                      오늘의 데일리 다이제스트
data/archive.json                     지난 다이제스트 보관
data/digest-status.json               다이제스트 루틴 실행 heartbeat (마지막 실행 시각)
data/sources.json                     카테고리별 참조 소스 (FEEDS 에서 fetch_news.py 가 생성)
data/security.json                    공식 보안 공지 누적 (1년 보관, fetch_news.py 가 생성)
scripts/fetch_news.py                 RSS → data/news.json + data/sources.json + data/security.json
scripts/test_security.py              보안 공지 파서·병합 단위 테스트
scripts/test_retry.py                 피드 요청 재시도(5xx·429·네트워크 오류)·gzip 해제 단위 테스트
scripts/select_digest.py              다이제스트 선별의 결정론 단계: 후보 창·제외 규칙·tier (candidates), 상한·순서 검사 (check)
scripts/test_select_digest.py         선별 규칙 단위 테스트 (news.json 실제 제목)
scripts/test_reclassify.py            DataScience → AI·Agents 재분류(reclassify) 단위 테스트
scripts/build_digest_mail.py          digest.json → 다이제스트 메일(제목·HTML·텍스트, 카테고리 필터)
scripts/test_build_digest_mail.py     다이제스트 메일 단위 테스트
scripts/feed_body.py                  WebFetch가 못 여는 글(Medium 403 등)의 본문을 그 항목의 피드에서 꺼내 출력
scripts/test_feed_body.py             피드 본문 추출 단위 테스트
scripts/git-hooks/pre-commit          scripts/*.py가 바뀐 로컬 커밋 전에 test_*.py 실행 (설치: git config core.hooksPath scripts/git-hooks)
.github/workflows/deploy.yml          매시간 뉴스 재생성 + 배포
```

## 검색 · 소스 페이지

- **뉴스 검색**: 카테고리 필터와 함께 제목·요약·출처를 즉시 필터링.
- **아카이브 검색**: 검색하면 매칭된 날짜 전체가 아니라 **개별 기사만** 관련도 순으로 나온다.
  키워드+동의어 방식으로, 다국어 동의어 확장 덕에 한글 `예측` 질의가 영어 `prediction`·`forecast` 기사까지
  매칭된다. 사전 기반이라 즉시 동작하고 다운로드가 없다. (브라우저 내 임베딩 기반 시맨틱 검색도 시도했으나,
  모델이 무거워 기기에 따라 페이지가 버벅여 걷어냈다.)
- **카테고리별 소스**: `#sources` 섹션이 `data/sources.json`(FEEDS 에서 생성)을 읽어 각 카테고리가
  어떤 매체(RSS)를 참조하는지 보여준다. FEEDS 를 고치면 소스 목록도 자동으로 따라간다.

## 보안 공지

`#security` 패널이 `data/security.json` 을 읽어 최근 90일 공식 보안 공지를 최신순으로 보여준다
(생태계 필터, Medium·Low 숨기기 토글 — 등급 없는 공지는 남김). 다이제스트는 카테고리당 몇 건만 고르지만 보안 공지는 전부 확인할
대상이라 따로 모은다. 출처는 공식 공지뿐이다: OpenJDK 취약점 공지·Oracle 보안 패치 공지(Java),
spring.io/security(Spring), Node.js 보안 릴리스, vuln.go.dev 의 stdlib·toolchain 항목(Go),
security-announce@python.org(Python), rust-lang/rust·cargo 의 GitHub 보안 공지(Rust).
한 출처가 실패해도 나머지와 뉴스 수집은 계속되고, 저장된 공지는 링크 기준으로 누적돼 365일 뒤 지워진다.

## 뉴스 출처

`scripts/fetch_news.py` 의 `FEEDS` 에서 관리한다.

- **Java** (JVM): Inside Java, InfoQ Java, Foojay, Hibernate
- **Kotlin**: Kotlin (JetBrains 블로그)
- **Spring**: Spring Blog (Spring Boot 릴리스 포함), Spring Boot · Spring Framework (GitHub 릴리스 태그), Spring Security (CVE 권고)
- **Node**: Node.js Blog (릴리스), Node.js Security (보안 릴리스)
- **Go**: Go Blog, Go Releases (golang/go 릴리스 태그)
- **Rust**: Rust Blog, Rust Releases (rust-lang/rust 릴리스 태그)
- **TypeScript**: TypeScript Blog, TypeScript Releases (microsoft/TypeScript 릴리스 태그)
- **AI** (모델·LLM 트렌드 포함): OpenAI, DeepMind, Google AI, Hugging Face, MIT Tech Review, InfoQ AI/ML, Anthropic, Ollama, Ahead of AI, Import AI, Hacker News (Grok / Llama / Anthropic), Transformers (라이브러리 릴리스)
- **Agents**: Anthropic Engineering, Claude Blog, claude.dev, MCP Blog, Simon Willison, Latent Space, Hacker News (Claude Code / 에이전트 / 컨텍스트 엔지니어링 / MCP), 프레임워크 릴리스 (MCP servers · Pydantic AI · LlamaIndex · CrewAI)
- **Architecture**: InfoQ Architecture, Martin Fowler, Cloudflare, GitHub Security, GitHub Engineering, Netflix TechBlog, Meta Engineering, 토스·카카오·NAVER D2·당근 기술블로그
- **Infra** (서비스가 올라가는 DB·브로커·오케스트레이터): PostgreSQL (뉴스), MySQL · MongoDB · Kafka (GitHub 태그), Redis · ClickHouse · Kubernetes (GitHub 릴리스), Kubernetes 공식 CVE 피드
- **AIPlatform** (운영하는 LLM 플랫폼 도구): Langfuse · agentgateway (GitHub 릴리스)
- **Python**: Python Insider, Astral (uv·ruff), PyPI Blog·Socket (공급망·보안)
- **DataScience**: KDnuggets, Towards Data Science, Statistical Modeling, NumPy·pandas (라이브러리 릴리스) — 실무 예측모델(scikit-learn·XGBoost·표 데이터·특성공학·통계기법). LLM·agent·RAG 글은 제목 기준으로 AI·Agents 에 자동 재분류(`reclassify`)한다.
- **Korea** (국내 IT 업계): Byline Network — 국내 기업·기관의 기술 결정, 장애·보안 사고, 규제. `[리뷰]` 글은 선별에서 자동 제외한다.

언어·프레임워크·Infra 제품의 지원 종료(EOL)는 endoflife.date API에서 30일 안에 끝나는 릴리스 라인을 항목으로 만든다(`EOL_PRODUCTS`).

피드를 추가/제거하려면 `FEEDS` 리스트에 `(url, 출처명, 카테고리)` 항목을 넣으면 된다. 카테고리는 페이지 필터·그룹을 결정한다. DataScience 로 들어온 항목 중 제목이 LLM/agent/RAG 류이면 `reclassify` 가 AI·Agents 로 옮긴다(피드 단위 분류의 한계를 글 단위로 보정; 키워드 휴리스틱).

## 갱신은 어디서 도나 (배치)

정적 호스팅(GitHub Pages)이라 페이지가 스스로 갱신하지 못한다. 그래서 **GitHub
Actions**가 배치 역할을 한다. Pages Source는 "GitHub Actions"이고,
`deploy.yml` 한 워크플로가 생성과 배포를 같이 한다:

1. cron(매시 17분) · main push · 수동 실행 시 워크플로 실행. 단 GitHub이 예약 실행을 자주 늦추거나
   건너뛰어 실제로는 하루 1~5번만 돈다(2026-12-09~20 측정)
2. `fetch_news.py` 로 `data/news.json` 재생성
3. 사이트 전체를 아티팩트로 묶어 `deploy-pages` 로 그대로 배포

매 실행이 곧 배포라 데이터를 main에 커밋백할 필요가 없다 — 봇 커밋도, 무한
루프도, 레거시 Jekyll 빌드 실패도 없다. 레포에 커밋된 `data/news.json`은 시드일
뿐이고, 실제 배포본은 매번 새로 생성된다. public 레포라 Actions는 무료다.

## 데일리 다이제스트

매일 07:00 KST에 claude.ai 클라우드 루틴이 최근 뉴스에서 카테고리별 하이라이트를 골라
`data/digest.json`(오늘) · `data/archive.json`(보관) · `data/digest-status.json`
(실행 heartbeat)을 만들고 main에 직접 push한다. 그 push가 `deploy.yml`을 트리거해 바로 배포된다.
맥이 꺼져 있어도 돈다. 위의 예약 수집이 드물어 07:00에 `data/news.json`이 2~16시간 묵어
있었으므로, 루틴은 고르기 전에 `fetch_news.py`로 한 번 더 모으고 그 결과를 다이제스트 커밋에
함께 넣는다(#20).

다음 날의 후보 구간은 `digest.json`의 `updated`(다이제스트를 쓴 시각)가 아니라 `cutoff`
(그 다이제스트가 읽은 `news.json`의 가장 늦은 `collected_at`, `select_digest.py candidates`가
알려 준다)부터 시작한다. 루틴이 도는 몇 분 사이에 Actions가 수집한 글이 `updated`보다 앞서
영영 후보가 되지 못하는 일을 막는다(#19). `updated`는 그날의 날짜와 화면 표시에만 쓴다.

09:39 KST에는 로컬 맥의 예약 작업이 백업으로 돈다. 그날 다이제스트가 이미 있거나 클라우드가
그날 후보를 심사해 "실을 글 없음"으로 판정했으면 같은 날 가드에 걸려 아무것도 하지 않으므로,
클라우드 실행이 실패한 날에만 실제로 만든다.
2026-12-08~10 클라우드 다이제스트의 `detail`은 평균 600~700자로 브라우저를 쓰는 로컬과
차이가 없어 이 순서로 바꿨다(그 전에는 로컬 09:39가 1차, 클라우드 12:27이 백업).

클라우드 루틴은 새 다이제스트를 push한 뒤 `scripts/build_digest_mail.py`로 요약형 메일
(카테고리별 기사마다 한국어 한 줄(headline), 그 아래 1~2문장 요약(summary), 원문 링크 — 긴
`detail`은 싣지 않는다)을 만들어 Gmail 커넥터로 보낸다. 받는 사람과
카테고리는 루틴 지시문에만 있다 — repo가 공개라 메일 주소를 여기 두지 않는다. 후보를
심사했지만 실을 글이 없던 날에는 `--empty`로 만든 한 줄 메일(후보 수와 읽지 못한 호스트)을
보낸다 — 메일이 없는 아침은 루틴이 돌지 않은 날뿐이다. 고른 카테고리에 기사가 없는 날에는
보내지 않는다. 로컬 백업은 메일을 보내지 않고, 클라우드가 그날 "실을 글 없음"으로 판정했으면
다시 만들지 않는다.

선별에서 제목만으로 판단할 수 있는 부분(후보 기간, 퀴즈·링크 모음·패치 릴리스 같은 제외 규칙,
tier, 카테고리당 3건을 먼저 고른 뒤 하루 20건 상한)은 `scripts/select_digest.py`의 `candidates`·`check`가 맡고,
같은 tier 안에서 무엇을 고를지와 `summary`·`detail` 작성은 모델이 한다. 규칙 원문은 `CLAUDE.md`에 있다.

모델은 제목만으로 분명히 탈락하는 글을 뺀 뒤 남은 후보의 본문을 먼저 읽고(카테고리당 6건,
하루 30건까지) 비교해서 고른다. 기준은 "읽은 사람이 업그레이드·패치·설계나 도구를 바꾸거나
다시 쓸 수 있는 수치 근거를 얻는가"다. 회사 발표는 개발자가 그 위에 만들 것을 내놓을 때만,
블로그의 CVE 글은 널리 쓰이는 소프트웨어이거나 CRITICAL일 때만, 라이브러리 릴리스 피드는
메이저 릴리스나 보안 수정만 싣는다. 건수 목표는 없다. `detail`은 300~700자로
"무엇이 바뀌었나 → 누가 무엇을 해야 하나 → 핵심 수치 2~4개" 순서로 쓰고, 이 세 부분을 빈 줄로
나눈 2~3문단으로 둔다(사이트가 문단을 떼어 보여 준다, 2026-12-20부터). 이 기준은
2026-12-17~19 다이제스트를 바뀐 지시문으로 다시 골라 게시본과 비교한 뒤 2026-12-20부터
적용했다(이슈 #45).

heartbeat는 실행마다 갱신되므로 루틴이 멈추면 사이트의 "마지막 실행" 시각이 오래된 채로 남아
바로 눈에 띈다.

## 로컬에서 미리보기

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/fetch_news.py
python3 -m http.server 8000      # http://localhost:8000
```
