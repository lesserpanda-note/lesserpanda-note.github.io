# Project Instructions

## Daily Digest Routine

The cloud routine's steps live in `docs/routine-prompt.md`; its own prompt only points there and gives
the mail recipient. A change to that file on `main` changes the next run, so it goes through a PR like
any rule change.

The digest routine (`chore: update daily digest` / `chore: digest heartbeat`) commits **directly to `main`**, regardless of any session-level designated branch.

Steps 6–11 of the digest routine (archive, write digest.json, write archive.json, write digest-status.json, commit, push) must all target `origin/main`. Do NOT commit to a feature branch for these files.

## Categories

Fifteen, and every one of them is reviewed on its own each day. This list is the source of
truth; the cloud routine's steps (`docs/routine-prompt.md`) and the local backup's SKILL.md repeat
it, so a change here has to be carried into both.

| Category | Scope |
|---|---|
| Java | JDK and JEPs, the runtime, the language and build ecosystem. JVM, not Kotlin. |
| Kotlin | The language, Multiplatform, the toolchain. |
| Spring | Framework and Boot releases, Spring portfolio security advisories. |
| Node | The runtime, npm, release lines, security releases, and JavaScript itself (ECMAScript, V8). |
| Go | The language, the toolchain, release notes, security responses. |
| Rust | The language, the toolchain, release notes, security responses. |
| TypeScript | The language and its compiler. The runtime it targets is Node. |
| AI | Frontier models, LLM research, model releases, the shape of the AI industry. |
| Agents | Claude Code, agent frameworks, MCP, context engineering, LLM app engineering. |
| Architecture | System design and engineering practice, in a backend context. |
| Infra | The databases, broker and orchestrator the services run on: PostgreSQL, MySQL, MongoDB, Redis, ClickHouse, Kafka, Kubernetes — their releases, security fixes and end of life. |
| AIPlatform | The LLM platform tooling the readers operate: Langfuse, agentgateway — releases and security fixes. |
| Python | Python as the agent-development stack: language, packaging, performance, PyPI security. |
| DataScience | Applied predictive modeling. Frontier LLM research belongs in AI, not here. |
| Korea | The Korean IT industry: tech decisions of Korean companies and agencies, incidents, regulation. |

JavaScript has no category of its own: the language ships through the runtime that runs it, so its
news is Node's, as TypeScript's compiler is TypeScript's. Infra is its own category rather than
part of Architecture, which is design practice told in articles: a database release competing with
those for three slots would push them out by tier order. Langfuse and agentgateway are AIPlatform, not
Agents: they are run and upgraded like infrastructure, not built on, and their releases would otherwise
crowd out the Agents articles. The name has no space because the site takes a category's colour from its
first word.

Kotlin, Go, Rust, TypeScript and the Spring security feed are low-volume by design — a
handful of items a month each. They are empty most days, and that is the correct result,
not a gap to fill.

## Item Selection Rules

- **No derivative content**: Do not include quizzes, companion exercises, or any page that is purely a test/supplement for another item already in the digest. Each highlight must stand alone as an independent article.
- **Korea category**: a Korean company's or agency's technical decision backed by numbers, a major outage or security incident, Korean regulation or policy that changes how services are built or run, and a shift in the tools Korean teams use all qualify. Forecasts in interviews, opinion pieces, product reviews, and stories on investment, executive appointments and reorganizations, earnings or advertising do not. Foreign news a Korean outlet relays with no Korean angle (an Anthropic launch, say) is not carried as Korea — take it from its own category's source, or leave it.
- **DataScience category**: Must be genuinely about applied statistics, predictive modeling, causal inference, feature engineering, tabular ML, or data pipelines. Career advice, coding interview prep ("how I mastered X in N weeks"), and general Python programming patterns do NOT qualify — skip them even if filed under DataScience by the feed.
- **Duplicate stories**: If the same announcement appears from multiple sources (e.g., company blog + press coverage), pick one source only.
- **How many**: at most three per category and twenty a day (ten until 2026-12-22), chosen in two stages. First, in each category, take what clears the bar below, up to three: one, or none, is right when that is all that matters. Then, if the categories together come to more than twenty, rank that set across the day — security first, then changes of release line, then the rest, and by importance within a tier — and keep the top twenty. When a backfill writes several days at once, each day gets its own three and twenty. These are ceilings, not targets. Judge importance the way a backend engineer, an AI-agent developer and a senior engineer or software CTO would: releases and version news that change what you build on, security advisories, language and API changes, architecture decisions backed by real numbers, and shifts in tooling. Every item must clear that bar on its own — never pad a category or the day to reach the cap. The test for each item: after reading it, would one of those readers upgrade, patch, change a design, change a tool, or learn a decision backed by numbers they can reuse? "Interesting, but nothing changes for me" is out. After choosing, rank the day's picks and ask of each of the bottom three whether the reader would miss it if it were gone; remove every one where the answer is no.
- **Read before you choose**: in each category with candidates, set aside on title alone only what plainly fails (podcasts, comics, event recaps, career advice, opinion pieces, year-in-review lists, promotions of end-user products). Read the body of every remaining candidate — at most eight per category and fifty a day, the most promising first — asking what changed or was decided, who is affected and what they have to do, and which versions, dates, numbers and limits it states. Choose only after comparing what you read, and keep a one-line reason for each item read and not picked.
- **Company announcements**: a post from Anthropic and the Claude Blog, Google, OpenAI, Microsoft, Meta or any other company qualifies only when it ships something developers build on — a model or API, an SDK, a protocol, a developer-facing auth or integration surface, a price, a limit, a policy or a contract term. End-user product features (an Office add-in, a consumer or finance app), research showcases that ship nothing to build on, grants, programs and events are out. Anthropic's announcements are held to exactly the same bar as every other vendor's.
- **Security write-ups from blogs**: a CVE post that is not the vendor's own advisory (Foojay, Cloudflare and other blogs writing up a vulnerability) qualifies only when the affected software is widely used — a major runtime, framework, library, cloud service or protocol — or the severity is CRITICAL. A vulnerability in a niche project is out, even when the write-up teaches a general lesson.
- **These bar rules are the model's call, and the tier order still binds**: the script tiers a blog's CVE post and a company's `x.0` release by title alone. When one of the rules above would leave out such a higher-tier candidate in a category with more eligible candidates than its cap, `check` still fails the day and neither skip reason covers it, so carry the higher-tier candidate and say so in the run report.
- **Order inside a category**: when a category has more eligible candidates than its cap, fill it with security first (tier 0: an advisory — a Spring Security advisory gets this far only when rated CRITICAL or HIGH — or a final release that fixes a CVE), then changes of release line (tier 1), then the rest (tier 2). Tier 1 is a release titled `x.0` or `x.0.0` from any feed; from the project's own feed of a language, runtime or framework (`FEATURE_RELEASE_FEEDS` in the script: the Spring Blog and Spring release tags, Hibernate, Inside Java, Kotlin, Go, Rust, TypeScript, Python Insider, the Node.js Blog, the Infra products, endoflife.date) also a feature release (`Spring Boot 4.3.0`, `Go 1.28`, `TypeScript 7.1`, `Python 3.15.0`, a JDK GA, `PostgreSQL 19`, `mysql-9.6.0`, `r8.3.0`, ClickHouse's monthly `v25.12.1.x-stable`, `Kubernetes v1.36.0`), a Node line's first LTS release, and a notice of an LTS or an end of life or support. A library feed's minor, a Langfuse or agentgateway minor and Node's routine `x.y.0` stay tier 2. Security and release-line items count toward the cap. Which item to take within one tier is the model's call. A higher-tier candidate may be left out for a lower one only for a stated reason: the same story is already carried from another source (`duplicate`), or its body could not be read (`unreadable`). Pass it to `check` as `--skip URL duplicate|unreadable` and record it in `data/digest-status.json` under `skipped`. An advisory pushed out by the cap or left out for its severity still shows in the security panel when `data/security.json` collects its source (Spring Security, Node.js Security and the other vendor feeds in `fetch_news.py`); a CVE post from a blog such as Cloudflare or Foojay does not.
- **An empty category is a valid result**: the digest is a daily increment, so a category with no news worth carrying that day stays empty. Never substitute a weaker article, and never reach further back in time, just to avoid a gap.
- **Releases and advisories clear the bar on their own**: a language, runtime or framework release that changes what you build on, and a security advisory, qualifies even when the announcement itself is three lines long — the value is the version number and what it breaks, not the prose. This is what Spring, Node, Go and Kotlin are here for. For the stacks the readers run — Java (and Hibernate), Spring, Kotlin, Go, Node and JavaScript, TypeScript, Python, Rust, the Infra and AIPlatform products — three kinds always qualify: a patch release that fixes a CVE, since it is the version to upgrade to; a GA that opens a feature line or an LTS (a JDK GA, a Node line entering LTS); and an end of life or support, since it sets a date to migrate by. Go supports its two newest releases, so a Go `1.N` GA ends support for `1.(N-2)`, and Kubernetes its three newest, so `1.N` ends `1.(N-3)`: say so in the `detail`. End-of-life dates come from endoflife.date (`EOL_PRODUCTS` in `fetch_news.py`), as an item for each release line that ends within 30 days; Langfuse and agentgateway publish no support policy, so they get releases and security only. The script reads a release's CVEs from its title, its summary, the CVE ids `fetch_news.py` found anywhere in the feed entry (`cves`; the stored summary stops at 220 characters, past which Spring Boot 4.2.1 listed its four), the Spring advisories of the same day that name its project, and, for a MySQL tag, Oracle's Critical Patch Update of the same day, which carries MySQL's security fixes (`advisories`). A release that fixes a CVE qualifies whatever the severity of its advisories: a Spring Security advisory rated MEDIUM or LOW stays out on its own, but the release that fixes it is the upgrade, carried as one highlight whose `detail` names the CVEs it fixes and their severity. The release and an advisory it fixes are one story: carry one, the release when it names the version to upgrade to, and pass the other as `duplicate` if it is the higher tier. When a release day lands several at once (Spring shipped six on 2026-10-23 and the digest took one), take them, up to the three-per-category cap. A Spring Security advisory qualifies only when rated CRITICAL or HIGH; one rated MEDIUM or LOW stays in the security panel alone. The severity is the current one in `data/security.json`, since Spring revises it after the feed has stored the title; without one there, the title's; an advisory rated in neither place stays a candidate. Node's security notices are not filtered by severity; a CVE post from a blog follows **Security write-ups from blogs** above. From the seven library release feeds listed next, only a major release (`x.0` or `x.0.0`) or a security fix qualifies: a minor release is out, breaking changes or not, and since the script drops only their patch bumps, leaving out a minor one is the model's call. Still excluded: patch bumps (`x.y.z` with z ≥ 1) from the seven library release feeds — Transformers, MCP servers, Pydantic AI, LlamaIndex, CrewAI, NumPy and pandas — and from the release-tag feeds of Spring Boot, Spring Framework and the Infra and AIPlatform products, unless the title or summary says CVE, security or vulnerability or the item has `cves` or `advisories`; any release whose title marks it alpha, beta, rc, milestone (`-M1`), nightly or canary, unless the same title also ships a final; and Node.js point releases (`x.y.z` with z ≥ 1) — except a Node release within 24 hours of a Node "Security Releases" advisory in `data/security.json`, which is that security release and counts as tier 0 (the Node.js Blog feed has no summary to say so). A new major line, an LTS transition and a security release are never patch bumps. Node `x.y.0` stays; its title does not tell an LTS transition from a minor release, so `candidates` marks the first `(LTS)` release of a line it has seen as `(Current)` with `lts_transition`, which makes it tier 1.
- **One release on several lines is one highlight**: Node ships a security release on its 26, 24 and 22 lines at once, and Go on its two supported lines. Carry the newest line and cover the other lines in its `detail` — three highlights for one release take the slots of two other stories. `check` fails a day that carries more than one line of the same release; candidates mark the siblings under `same_release`.
- **What people say counts only when it decides something**: a statement from an industry figure (a CEO keynote, an interview, a research lead's proposal) qualifies when it carries a concrete decision — a product, a roadmap date, a price, a policy, a contract term — and its text can be read through the original or a reputable report. Opinions and forecasts in general, and posts on X, do not.
- **Account for an empty category**: for every category that had eligible candidates and got no pick, write one line in `data/digest-status.json` under `passed_over` (`{"<category>": "<why none cleared the bar>"}`). Before writing it, look again for language and API changes reported in an article rather than a release feed (an accepted PEP or JEP, a new operator, a deprecation) — those are "language and API changes" and clear the bar.
- **Link-roundup newsletters are not articles**: a weekly page that is only a list of links out to other writing ("This Week in Spring") is not independent content — skip it, and take the underlying item instead if that item matters. Latent Space's daily `[AINews]` digest is the same kind. A roundup that carries the substance itself, like InfoQ's Java News Roundup, does qualify.
- **The feed's category stands**: file each highlight under the category its feed assigned, even when the subject would sit just as well elsewhere — an agent-architecture piece from the InfoQ Architecture feed is Architecture, not Agents. The only re-filing is `reclassify()` in `scripts/fetch_news.py`, which moves LLM and agent items out of DataScience. `check` fails a feed item filed under a category other than its candidate's, and that holds for another source too when its link is itself in the feed. A source that is not in `news.json` at all (**Say nothing you could not read**) keeps the category of the feed item it stands in for; `check` cannot see that one, since the link has no candidate to compare with.
- **Say nothing you could not read**: if the body is unreachable (403, paywall, a link to a filing or an X post), do not carry the item on its headline alone. When its title shows it would clear the bar — a release, an advisory, a language or API change, a decision backed by numbers — look for the same story elsewhere before leaving it out: the project's own release notes or changelog (its GitHub releases, a What's New page in its docs), or a report from another outlet. For a release, try its GitHub releases page first (`github.com/<org>/<repo>/releases`; search for the repository when the feed does not name it), and do not stop after one other site fails — on 2026-12-19 a trial run lost CmdStanR 1.0 by trying only mc-stan.org, while its GitHub release page was readable. Carry what you read there, with that page's link, title and source; `check` accepts it as another source for the same story. Drop the item only when that fails too, and if its category then ends up empty, say in `passed_over` where you looked. A `detail` that opens by saying the article could not be read is not a highlight.
- **The script judges what a title can decide**: `scripts/select_digest.py` holds the caps, the tiers and the exclusions above — quizzes (`Quiz:`), link roundups (`[AINews]`, `This Week in …`), Byline Network product reviews (`[리뷰]`), library and Spring-tag patch bumps, prereleases, Node point releases and Spring Security advisories rated MEDIUM or LOW — and one release across lines, with the numbers and feed lists at the top of the file. Both routines run `candidates` before choosing, which lists the window's candidates by category and tier along with the excluded items and why, and `check --candidates FILE` before committing. A digest that fails `check` is not committed. Fix each line it prints and check again: remove an excluded item, a link another day already carried, or a feed item from outside the window (another source for the same story, which is not in the feed, is allowed); move a feed item filed under another category back to its feed's category; for the day over twenty, remove the weakest lowest-tier items across the day (the second stage of **How many**); for a category over three, remove the weakest lowest-tier item in it; for a tier-order violation, swap a lower-tier pick for the higher-tier candidate it names, or pass that candidate with `--skip` if a stated reason applies — never empty the category to make the line go away. Record each removed item in `data/digest-status.json` under `dropped`. A backfill runs `candidates --since/--until` and `check --date` for each day. Choosing within a tier and writing every `summary` and `detail` stay with the model.

## Writing Style

The Korean text in `data/digest.json` and `data/archive.json` — every `summary`,
every `detail`, and the day's overall `summary` — is written in 합쇼체: each
sentence ends in `~습니다`, `~합니다` or `~입니다`. The plain declarative
(`~다`, `~한다`, `~했다`, `~이다`) is not used. Article titles and quoted source
text stay verbatim and are never restyled.

Write each highlight from what was read, for the reader in **How many**:
- `summary`: one or two sentences on what happened and who it matters to. When the
  announcement came out before the previous digest — a story carried late, often through a
  second outlet — say when it was announced ("12월 7일 전 플랜에 정식 출시된 …"), so it
  does not read as today's news. On 2026-12-21 the digest carried GitHub's Copilot Fusion,
  generally available since 12-07, through InfoQ two weeks later with no date.
- A figure in a `summary` or `detail` says what it is measured against when the source says
  so — a saving at API list prices, a score on one benchmark — and what it leaves out when
  the source does (subscription plans, say). "67% 비용 절감" alone reads as a saving for
  everyone.
- `detail`: 300 to 700 characters, never more than 700, in this order: what changed or was
  decided; who is affected and what they should do (upgrade, migrate, check a setting, or
  ignore it unless a stated condition holds); the two to four numbers or facts that matter
  most. Write those three parts as two or three short paragraphs separated by a blank line
  (`\n\n` in the JSON string), each of two or three sentences; the site shows them apart, and
  one block of 600 characters is hard to read. Do not list every feature, and never write
  about the process (what could or could not be read, which tool was used).
- The day's `summary`: two or three sentences on what matters most that day and why, not a
  list of every pick.

Each highlight also carries a `headline`: one Korean line of at most 40 characters that
names what happened ("Claude Tag, Slack에서 정식 출시", "Node.js 26.15.0 보안 릴리스, CVE 15건 수정").
It is a title, not a sentence, so it takes no sentence ending and the 합쇼체 rule does not
apply to it. The digest mail shows it as each item's line with the `summary` under it, and
never the `detail`; without a headline, the mail's line is the summary's first sentence and
the rest of the summary goes under it. `select_digest.py check` fails a day whose highlight
has no headline or one over 40 characters, from 2026-12-14 on (`HEADLINE_SINCE`), backfill
days included; earlier archived days are not held to it.

This holds for both digest paths (the cloud 07:00 KST routine and the local
09:39 KST backup) and for anything written back into `archive.json`.

## Digest Mail

After the cloud routine pushes a new digest, it runs `scripts/build_digest_mail.py` and sends
the result through its Gmail connector. Recipients and their categories live only in the
routine's own prompt, not in `docs/routine-prompt.md`: the repo is public, so no mail address is written into it. A run that only
writes a heartbeat sends nothing, and neither does one whose chosen categories have no
highlight (`count` 0). The local backup does not send mail.
