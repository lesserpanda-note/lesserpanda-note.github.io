#!/usr/bin/env python3
"""Unit tests for the digest selection rules in select_digest.py.

Run: python scripts/test_select_digest.py   (plain asserts, no pytest dependency)

The exclude_reason() and tier() cases use real titles from data/news.json as of
2026-11-27 (collection date in the trailing comment where it matters), so the rules are
pinned to the feeds as they actually write. Three cases come from elsewhere and say so
in their comment: one Node.js Security title from data/security.json, one Spring Blog
title that has aged out of news.json but is still in data/archive.json, and the cases
marked "shape": a branch no real title in the 30-day window reaches (a Node major line,
a library major, a Spring milestone, a patch kept by "vulnerability"), written in the
title format that feed already uses. Nightly and canary releases have no case because
no feed here has shown their title format yet. The check() cases are synthetic: they test the caps and
tier order, which do not depend on wording.
"""
from __future__ import annotations

import importlib.util
from datetime import datetime, timedelta, timezone
from pathlib import Path

_spec = importlib.util.spec_from_file_location("select_digest", Path(__file__).with_name("select_digest.py"))
_select = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_select)
exclude_reason = _select.exclude_reason
tier = _select.tier
check = _select.check
select_candidates = _select.select_candidates


def item(source: str, title: str, category: str = "", summary: str = "", link: str = "") -> dict:
    return {"source": source, "title": title, "category": category, "summary": summary,
            "link": link or f"https://example.test/{source}/{title}"}


# (source, title, summary) -> expected exclude_reason
EXCLUDE_CASES = [
    # AC3 quizzes
    ("Real Python", "Quiz: LLM Evaluation in Python: Build an Eval Harness From Scratch", "", "quiz"),  # 11-25
    ("Real Python", "Quiz: Understanding Python Namespace Packages", "", "quiz"),
    ("Real Python", "Python 3.15 Ships and Other Python News for November 2026", "", None),
    # AC4 link roundups out, roundups that carry the substance in
    ("Latent Space", "[AINews] Gemini 4 Neon marks GDM's full return as a Frontier Lab", "", "roundup"),  # 11-25
    ("Latent Space", "[AINews] Math Proofs Are Landing Faster Than We Can Read Them", "", "roundup"),  # 11-26
    ("Spring Blog", "This Week in Spring - November 24th, 2026", "", "roundup"),
    ("InfoQ Java", "Java News Roundup: Java4Shell, Oracle CSPUs, OpenJDK, Azul Payara, BellSoft, Helidon, LangChain4j", "", None),
    ("InfoQ Java", "Spring News Roundup: First Release Candidates of Boot, Framework, Data, Security, Modulith, AI", "", None),
    ("Latent Space", "The Revolution vs The Renaissance — Thariq Shihipar, OpenAI", "", None),  # 11-26
    ("Latent Space", "[One Million AI Engineer Special] How Stanford Teaches AI-Native Engineering — Mihail Eric, Monaco", "", None),
    # #35 AC3 Byline Network product reviews out, its other tags and other feeds' [리뷰] in
    ("Byline Network", "[리뷰] PS5 없이 PS5 게임을 즐기는 방법", "", "review"),  # 12-11
    ("Byline Network", "[단독] 중소 금융사 60억원 해킹", "", None),
    ("Byline Network", "뉴타닉스가 말하는 AI 토큰비", "", None),
    ("Toss Tech", "[리뷰] 사내 코드 리뷰 문화", "", None),
    # AC5 patch bumps from library release feeds
    ("CrewAI", "1.15.45", "What's Changed Features Add ability to save HTML or markdown output as a PDF artifact.", "patch_bump"),  # 11-24
    ("Transformers", "Patch release v5.24.1", "Patch release v5.24.1 A patch to fix a bunch of stuff for vLLM", "patch_bump"),  # 11-25
    ("Transformers", "v5.22.1", "v5.22.1", "patch_bump"),
    ("NumPy", "v2.5.5", "NumPy 2.5.5 release", "patch_bump"),
    ("pandas", "pandas 3.1.1", "This is a patch release in the 3.1.x series and includes some regression fixes", "patch_bump"),
    # ... unless the title or the stored summary carries security wording
    ("Pydantic AI", "v1.107.11 (2026-11-24)", "What's Changed 🛡️ Security GHSA-7xcv-6766-v6v5 (medium, CVE-2026-136643)", None),
    ("Transformers", "Patch release v5.22.2", "Some in between patch for security and distributed fixes.", None),
    ("LlamaIndex", "v0.14.26", "Release Notes [2026-11-13] llama-index-agent-agentmesh [0.3.0] Python security relock: all integration uv.lock files (lock files only, no Python floor changes) ( #24039 ) BREAKING: raise requires-python for security fix…", None),
    # ... and minor or major releases are not patch bumps
    ("Transformers", "Release v5.24.0", "Release v5.24.0 New Model additions Inkling 2 Mini", None),
    ("Pydantic AI", "v2.75.0 (2026-11-25)", "What's Changed ⚠️ Compatibility Notes", None),
    ("MCP servers", "v2.5.0", "Security fixes v2.5.0 fixes eight vulnerabilities in three servers.", None),
    ("Transformers", "Release v6.0.0", "Release v6.0.0 New Model additions", None),  # shape: a library major
    # "vulnerability" alone decides it: the stored summary of 1.15.31 says "vulnerable", which does not count
    ("CrewAI", "1.15.31", "What's Changed Bug Fixes Fix a path traversal vulnerability in file tools.", None),  # shape
    ("CrewAI", "1.15.31", "What's Changed Features Support conversational flow context compaction. Bug Fixes Update vulnerable audit dependencies.", "patch_bump"),
    # the rule is scoped to library feeds: a Go point release is left to selection
    ("Go Releases", "[release-branch.go1.27] go1.27.4", "", None),
    # #26 Go's own prerelease spelling, which the version token does not read
    ("Go Releases", "[release-branch.go1.28] go1.28rc1", "", "prerelease"),  # 12-17
    ("Go Releases", "[release-branch.go1.28] go1.28rc2", "", "prerelease"),  # shape
    ("Go Releases", "[release-branch.go1.29] go1.29beta1", "", "prerelease"),  # shape
    ("Go Releases", "[release-branch.go1.28] go1.28.0", "", None),  # shape: the final
    # the Spring release-tag feeds drop patch tags like the library feeds, minors stay
    ("Spring Boot", "v4.2.1", "", "patch_bump"),  # shape: GitHub's spring-boot tag name
    ("Spring Framework", "v7.0.3", "", "patch_bump"),  # shape
    ("Spring Boot", "v4.3.0", "", None),  # shape
    ("Spring Framework", "v7.1.0-M1", "", "prerelease"),  # shape
    # #63 the infrastructure and LLM-tool tag feeds, each in its own spelling (all shape:
    # the feeds were added on 2026-12-22 and have no item in news.json yet)
    ("MySQL", "mysql-8.4.8", "", "patch_bump"),
    ("MySQL", "mysql-9.6.0", "", None),
    ("MySQL", "mysql-cluster-9.6.0", "", "mysql_cluster"),
    ("MongoDB", "r8.2.4", "", "patch_bump"),
    ("MongoDB", "r8.3.0", "", None),
    ("MongoDB", "r8.3.0-rc1", "", "prerelease"),
    ("Redis", "8.4.1", "Update urgency: SECURITY. Security fixes: CVE-2026-1 Lua use-after-free", None),
    ("Redis", "8.4.1", "Update urgency: MODERATE. Bug fixes", "patch_bump"),
    ("ClickHouse", "v25.12.1.649-stable", "", None),
    ("ClickHouse", "v25.12.2.31-stable", "", "patch_bump"),
    ("ClickHouse", "v25.8.14.4-lts", "", "patch_bump"),
    ("ClickHouse", "v26.1.1.120-prestable", "", "prerelease"),
    ("Kafka", "4.2.0", "", None),
    ("Kafka", "4.1.2", "", "patch_bump"),
    ("Kafka", "4.2.0-rc1", "", "prerelease"),
    ("Kubernetes", "Kubernetes v1.36.0", "", None),
    ("Kubernetes", "Kubernetes v1.35.3", "", "patch_bump"),
    ("Kubernetes", "Kubernetes v1.36.0-alpha.2", "", "prerelease"),
    ("PostgreSQL", "PostgreSQL 19 Beta 1 Released!", "", "prerelease"),
    ("PostgreSQL", "PostgreSQL 18.2, 17.8, 16.12, 15.16, and 14.21 Released!", "", None),
    ("PostgreSQL", "pgBackRest 2.58.0 Released", "", None),
    ("Langfuse", "v3.131.1", "", "patch_bump"),
    ("agentgateway", "v0.10.2", "Security: fixes GHSA-xxxx-yyyy-zzzz", None),
    # AC6 Node alpha and point releases out; new lines, minor/LTS releases and security in
    ("Node.js Blog", "Node.js 27.0.0-alpha.0.1.1 (Alpha)", "", "prerelease"),  # 11-17
    ("Node.js Blog", "Node.js 27.0.0-alpha.0.0.0 (Alpha)", "", "prerelease"),
    ("Node.js Blog", "Node.js 26.13.1 (LTS)", "", "node_point"),  # 11-12
    ("Node.js Blog", "Node.js 22.23.5 (LTS)", "", "node_point"),
    ("Node.js Blog", "Node.js 26.13.0 (LTS)", "", None),  # 11-03, minor on the LTS line
    ("Node.js Blog", "Node.js 27.0.0 (Current)", "", None),  # shape: a new major line
    ("Node.js Blog", "Wednesday, November 11, 2026 Security Releases", "", None),  # 11-04
    ("Node.js Blog", "Notable V8 changes from Node.js 26 to 27 (Alpha)", "", None),  # an article, not a release
    # AC6 prerelease markers on any release-shaped title
    ("Spring Blog", "Spring AI 2.1.0-RC2 Available Now", "", "prerelease"),
    ("Spring Blog", "Spring Boot 4.2.0-RC2 available now", "", "prerelease"),
    ("Spring Blog", "Spring Cloud 2026.0.0-RC2 (aka Paddington) Has Been Released", "", "prerelease"),
    ("Spring Blog", "Spring Boot 4.3.0-M1 available now", "", "prerelease"),  # shape: a milestone
    ("Hibernate", "Hibernate 8.0.0.CR1", "", "prerelease"),
    ("Hibernate", "Hibernate 8.0.0.Beta4", "", "prerelease"),
    ("Hibernate", "Hibernate Reactive 5.1.0.Beta1 and 5.0.0.Beta3 released", "", "prerelease"),
    ("Python Insider", "Python 3.16.0 alpha 2 is now available", "", "prerelease"),
    ("Simon Willison", "datasette-charts 0.3a0", "", "prerelease"),
    # a final release announced alongside a candidate stays
    ("Hibernate", "Hibernate Reactive 5.1.0.CR3 and 5.0.0.Final released", "", None),  # 11-26
    ("Spring Blog", "Spring Batch 6.1.0-RC1 and 6.0.6 available now!", "", None),  # archive.json 10-23
    ("Spring Blog", "Spring Boot 4.2.0 available now", "", None),
    # articles that merely mention a prerelease are not releases
    ("Kotlin", "Kodee’s Kotlin Roundup: Shipaton 2026 Winners, Kotlin 2.5.0-Beta2, and KotlinConf 2027", "", None),
    ("Simon Willison", "Ladybird's first alpha release", "", None),
    ("Rust Blog", "Enabling the parallel frontend on nightly", "", None),
    ("Cloudflare", "Quad9’s withdrawal from France: A canary in the coal mine", "", None),
    # AC7 security advisories stay
    ("Spring Security", "cve-2026-59273 - CRITICAL - Spring Security ELRequestMatcher allows Remote Code Execution via unrestricted SpEL evaluation", "", None),  # 11-20
    # #37 AC5 AC6 the severity rule is Spring Security's alone: unrated notices and CVE posts stay
    ("Node.js Security", "Wednesday, November 11, 2026 Security Releases", "", None),  # security.json
    ("Foojay", "Java4Shell (CVE-2026-114938): What It Is, Who Is Affected, and What to Do Now", "", None),  # 11-19
    ("Cloudflare", "How Cloudflare WAF protects against ruby2shell (CVE-2026-132825)", "", None),  # 11-21
]

# The feed's category, which tier() reads for the stack rules (fetch_news.py FEEDS).
SOURCE_CATEGORY = {
    "Byline Network": "Korea", "Spring Security": "Spring", "Spring Blog": "Spring", "Spring Boot": "Spring",
    "Node.js Security": "Node", "Node.js Blog": "Node", "Foojay": "Java", "Cloudflare": "Architecture",
    "Hibernate": "Java", "InfoQ AI/ML": "AI", "Transformers": "AI", "Rust Blog": "Rust",
    "Towards Data Science": "DataScience", "Kotlin": "Kotlin", "InfoQ Java": "Java", "Python Insider": "Python",
    "Simon Willison": "Agents", "Go Blog": "Go", "Go Releases": "Go", "TypeScript Blog": "TypeScript",
    "TypeScript Releases": "TypeScript", "Inside Java": "Java", "Google AI": "AI", "Pydantic AI": "Agents",
    "PostgreSQL": "Infra", "MySQL": "Infra", "MongoDB": "Infra", "Redis": "Infra", "ClickHouse": "Infra",
    "Kafka": "Infra", "Kubernetes": "Infra", "Kubernetes CVE": "Infra", "Langfuse": "AIPlatform",
    "agentgateway": "AIPlatform", "endoflife.date": "Spring",
}

# (source, title) -> expected tier
TIER_CASES = [
    # #35 Korean words after a version are not release words: these are news, tier 2
    ("Byline Network", "네이버, 하이퍼클로바X 2.0 공개", 2),
    ("Byline Network", "토스, 3.0 베타 출시", 2),
    ("Spring Security", "cve-2026-59330 - HIGH - WebAuthn Signature Counter Check Fails to Detect Cloned Authenticators", 0),
    ("Node.js Security", "Wednesday, November 11, 2026 Security Releases", 0),  # security.json
    ("Node.js Blog", "Wednesday, November 11, 2026 Security Releases", 0),
    ("Foojay", "Java4Shell (CVE-2026-114938): What It Is, Who Is Affected, and What to Do Now", 0),  # 11-19
    ("Cloudflare", "How Cloudflare WAF protects against ruby2shell (CVE-2026-132825)", 0),  # 11-21
    ("Spring Blog", "Spring Cloud 2026.0.0 (aka Paddington) Has Been Released", 1),
    ("Hibernate", "Hibernate Reactive 5.1.0.CR3 and 5.0.0.Final released", 1),
    ("InfoQ AI/ML", "Open Source DocumentDB 1.0 Reaches General Availability", 1),
    ("Node.js Blog", "Node.js 27.0.0 (Current)", 1),  # shape
    ("Transformers", "Release v6.0.0", 1),  # shape
    # on the stack categories a feature GA is a new line too (until 12-22 only x.0 was)
    ("Spring Blog", "Spring Boot 4.2.0 available now", 1),
    ("Rust Blog", "Announcing Rust 1.100.0", 1),
    ("Spring Blog", "Spring Batch 6.1 is now GA!", 1),
    ("TypeScript Blog", "Announcing TypeScript 7.1", 1),  # 12-17
    ("Go Blog", "Go 1.28 is released", 1),  # shape
    ("Go Releases", "[release-branch.go1.28] go1.28.0", 1),  # shape
    ("Kotlin", "Kotlin 2.4.0 Released", 1),  # shape
    ("Python Insider", "Python 3.15.0 is now available", 1),  # shape
    ("Inside Java", "JDK 28 Is Now Generally Available", 1),  # shape
    ("Spring Boot", "v4.3.0", 1),  # shape
    # ... but not a patch, a library's minor, or the Node.js Blog's routine x.y.0
    ("TypeScript Releases", "TypeScript 7.1.2", 2),  # 12-17
    ("Go Releases", "[release-branch.go1.27] go1.27.5", 2),  # 12-08
    ("Transformers", "Release v5.24.0", 2),
    ("Node.js Blog", "Node.js 26.13.0 (LTS)", 2),
    ("Spring Blog", "Spring Cloud 2026.0.1 (aka Paddington) Has Been Released", 2),  # 12-18, no CVE in its summary
    # LTS and end of life on the stack categories; Node's "(LTS)" line marker is neither
    ("Kotlin", "Kotlin Long-Term Security Support", 1),  # 12-17
    ("Python Insider", "Python 3.10 has reached end of life", 1),  # shape
    ("Node.js Blog", "Node.js 22 End-of-Life", 1),  # shape
    ("Spring Blog", "Spring Boot 3.5 OSS support ends", 1),  # shape
    ("InfoQ Java", "Java News Roundup: JDK 25 LTS Update, Helidon, Quarkus", 2),  # shape: a roundup
    ("Google AI", "Gemini 2.0 Flash reaches end of life", 2),  # shape: not a stack feed
    ("Foojay", "more-log4j2-2.2.0 has been released", 2),  # 12-18: a blog, not the vendor's feed
    ("TypeScript Releases", "vscode-typescript/v1.1.0", 2),  # 12-17: the VS Code extension's tag
    ("Hibernate", "Hibernate ORM 7.3.0.Final released", 1),  # shape
    ("Node.js Blog", "Node.js 26.15.1 (LTS)", 2),
    # #63 the infrastructure feeds: GA and line changes in each feed's own spelling
    ("PostgreSQL", "PostgreSQL 19 Released!", 1),  # shape
    ("PostgreSQL", "PostgreSQL 18.2, 17.8, 16.12, 15.16, and 14.21 Released!", 2),  # shape, no CVE in summary
    ("PostgreSQL", "PostgreSQL 14 reaches end of life", 1),  # shape
    ("PostgreSQL", "pgBackRest 2.58.0 Released", 2),  # shape: an ecosystem release is not PostgreSQL's GA
    ("MySQL", "mysql-9.6.0", 1),  # shape
    ("MongoDB", "r8.3.0", 1),  # shape
    ("Redis", "8.4.0", 1),  # shape
    ("ClickHouse", "v25.12.1.649-stable", 1),  # shape: the month's first build
    ("Kafka", "4.2.0", 1),  # shape
    ("Kubernetes", "Kubernetes v1.36.0", 1),  # shape
    ("Kubernetes CVE", "CVE-2026-1974: ingress-nginx admission controller RCE", 0),  # shape
    ("Langfuse", "v3.131.0", 2),  # shape: a tool's minor is not a line change
    ("Langfuse", "v4.0.0", 1),  # shape
    ("endoflife.date", "Spring Boot 3.5 reaches end of life on 2026-06-30", 1),  # fetch_news.eol_items
    # a release that names a CVE in title or summary is a security release
    ("Spring Blog", "Spring AMQP 4.2.1, 4.1.4 and 4.0.8 Available", 0),  # 12-18, summary below
    ("Pydantic AI", "v1.107.11 (2026-11-24)", 0),  # summary below
    ("Redis", "8.2.4", 0),  # shape, summary below
    ("PostgreSQL", "PostgreSQL 18.3, 17.9 Released!", 0),  # shape, summary below
    ("Towards Data Science", "DuckDB 2.0 vs Polars 2.0 in Five Real-World Tests and One 14x Gap", 2),
    ("Kotlin", "Kotlin Benchmark 2.0: How AI Coding Agents Handle Harder Tasks and Closed-Source Code", 2),
    ("InfoQ Java", "Java News Roundup: Java4Shell, Oracle CSPUs, OpenJDK, Azul Payara, BellSoft, Helidon, LangChain4j", 2),
    # #25 an article that names an x.0 version is not a major release
    ("Python Insider", "What's New in Rust 2.0", 2),  # shape
    ("Simon Willison", "Quoting Anthropic on Claude 6.0", 2),  # shape
]

# #25 title -> whether it reads as a release announcement. The two article titles are
# real; the x.0 forms that would reach tier 1 are in TIER_CASES.
RELEASE_SHAPE_CASES = [
    ("What's New in Python 3.15", False),  # archive.json 09-30, the docs page
    ("What’s New in Python 3.15", False),  # the same with a typographic apostrophe
    ("Quoting Prompting Claude Fable 5.2", False),  # Simon Willison, news.json before 12-21
    ("Announcing Rust 1.100.0", True),
    ("Kotlin 2.5.0 Released", True),
    ("ty 1.0", True),  # Astral, news.json 12-21
    ("Python 3.15.3 and 3.14.11 are out", True),  # Python Insider, 12-08
]

# The feed summaries some TIER_CASES are judged with.
TIER_SUMMARIES = {
    "Spring AMQP 4.2.1, 4.1.4 and 4.0.8 Available": "On behalf of the team and everyone who contributed, I am pleased to "
    "announce that Spring AMQP 4.2.1 , 4.1.4 and 4.0.8 with bug & CVE fixes and dependency upgrades are available",
    "v1.107.11 (2026-11-24)": "What's Changed 🛡️ Security GHSA-7xcv-6766-v6v5 (medium, CVE-2026-136643)",
    "8.2.4": "Update urgency: SECURITY. Security fixes: (CVE-2026-1) Lua scripts can trigger a use-after-free",
    "PostgreSQL 18.3, 17.9 Released!": "This release fixes 2 security vulnerabilities (CVE-2026-2, CVE-2026-3)",
}

# (label, item, expected exclude_reason, expected tier): the `cves` fetch_news.py reads from
# the whole feed entry, and `candidates` adds from same-day Spring advisories.
BOOT_421 = ("Spring Boot 4.2.1 available now", "On behalf of the team and everyone who has contributed, I'm happy to "
            "announce that Spring Boot 4.2.1 has been released and is now available from Maven Central. This release "
            "includes 78 bug fixes, documentation improvements, and dependency upgrades…")  # page, 12-17
CVES = ["CVE-2026-59463", "CVE-2026-59464"]
CVE_CASES = [
    ("a patch whose cut summary hides its CVEs is tier 2",
     item("Spring Blog", *BOOT_421[:1], "Spring", BOOT_421[1]), None, 2),
    ("with its cves it is tier 0",
     {**item("Spring Blog", *BOOT_421[:1], "Spring", BOOT_421[1]), "cves": CVES}, None, 0),
    ("a patch tag with cves stays, tier 0", {**item("Spring Boot", "v4.2.1", "Spring"), "cves": CVES}, None, 0),
    ("a library patch with cves stays, tier 0", {**item("NumPy", "v2.5.6", "DataScience"), "cves": CVES}, None, 0),
    ("a Python bugfix pair with cves is tier 0",
     {**item("Python Insider", "Python 3.15.3 and 3.14.11 are out", "Python"), "cves": CVES}, None, 0),
    ("... and tier 2 without", item("Python Insider", "Python 3.15.3 and 3.14.11 are out", "Python"), None, 2),
    ("a prerelease with cves stays a prerelease",
     {**item("Spring Blog", "Spring Boot 4.3.0-RC1 available now", "Spring"), "cves": CVES}, "prerelease", 2),
    ("an article that names CVEs in its body is not a release",
     {**item("Spring Blog", "The X-Forwarded-* vs Forwarded Header Conundrum", "Spring"), "cves": CVES}, None, 2),
    ("a Node point release whose entry names a CVE stays",
     {**item("Node.js Blog", "Node.js 24.24.1 (LTS)", "Node"), "cves": CVES}, None, 0),
    ("a Node line's first LTS release is tier 1",
     {**item("Node.js Blog", "Node.js 26.10.0 (LTS)", "Node"), "lts_transition": True}, None, 1),
]


# AC6 security releases on the Node.js Blog: its feed has no summary, so a point release is
# told apart by a "Security Releases" advisory in data/security.json within 24 hours of it
# (PR #24 review). Advisory times as in security.json on 2026-11-28.
NODE_ADVISORIES = [datetime(2026, 11, 11, tzinfo=timezone.utc), datetime(2026, 10, 21, 22, tzinfo=timezone.utc)]
SECURITY_JSON = {"items": [
    {"source": "Node.js Security", "title": "Wednesday, November 11, 2026 Security Releases",
     "published": "2026-11-11T00:00:00+00:00"},
    {"source": "Node.js Security", "title": "Developing a minimally HashDoS resistant, yet quickly reversible integer hash for V8",
     "published": "2026-03-24T20:50:00+00:00"},  # an explainer, not a release
    {"source": "Spring Security", "title": "CVE-2026-59401: Spring Security Releases", "published": "2026-11-19T00:00:00+00:00"},
    {"source": "Node.js Security", "title": "Wednesday, October 21, 2026 Security Releases",
     "published": "2026-10-21T22:00:00+00:00"},
]}


def _node_release(title: str, published: str) -> dict:
    return {**item("Node.js Blog", title, "Node"), "published": published}


# (label, item, advisory dates, expected exclude_reason, expected tier)
NODE_SECURITY_CASES = [
    ("point release on an advisory day stays as tier 0",
     _node_release("Node.js 26.13.1 (LTS)", "2026-11-11T16:45:20+00:00"), NODE_ADVISORIES, None, 0),
    ("its sibling line on the same day too",
     _node_release("Node.js 22.23.5 (LTS)", "2026-11-11T16:44:58+00:00"), NODE_ADVISORIES, None, 0),
    ("11 hours after a late-evening advisory counts",  # shape: 10-21 22:00Z advisory
     _node_release("Node.js 24.22.2 (LTS)", "2026-10-22T09:00:00+00:00"), NODE_ADVISORIES, None, 0),
    ("27 hours after the advisory is out",  # shape
     _node_release("Node.js 24.22.2 (LTS)", "2026-10-23T01:00:00+00:00"), NODE_ADVISORIES, "node_point", 2),
    ("45 hours before the advisory is out",  # shape
     _node_release("Node.js 24.22.2 (LTS)", "2026-10-20T00:30:00+00:00"), NODE_ADVISORIES, "node_point", 2),
    ("point release a week after the advisory is out",  # news.json 10-28
     _node_release("Node.js 24.22.2 (LTS)", "2026-10-28T12:00:00+00:00"), NODE_ADVISORIES, "node_point", 2),
    ("point release with no advisory list is out",
     _node_release("Node.js 26.13.1 (LTS)", "2026-11-11T16:45:20+00:00"), [], "node_point", 2),
    ("an alpha on an advisory day stays a prerelease",
     _node_release("Node.js 27.0.0-alpha.0.1.0 (Alpha)", "2026-11-11T13:36:10+00:00"), NODE_ADVISORIES, "prerelease", 2),
    ("an article on an advisory day is not a release",
     _node_release("Notable V8 changes from Node.js 26 to 27 (Alpha)", "2026-11-11T08:00:00+00:00"), NODE_ADVISORIES, None, 2),
]


# #37 (label, title, severity on the security panel, expected exclude_reason). Titles as in
# news.json on 2026-12-13, the panel's severity as in security.json that day. Whatever is
# not excluded is tier 0.
SEVERITY_CASES = [
    ("AC1 LOW is out", "cve-2026-59329 - LOW - Spring Security Reactive Authentication Timing Attack Enables Username Enumeration",
     "LOW", "severity_low"),
    ("AC1 MEDIUM is out", "cve-2026-59340 - MEDIUM - Denial of Service via crafted PDF in PagePdfDocumentReader",
     "MEDIUM", "severity_medium"),
    ("AC2 CRITICAL stays", "cve-2026-59367 - CRITICAL - Embedded Test LDAP Server Binds to All Network Interfaces with a "
     "Hardcoded Administrative Credential in Spring LDAP", "CRITICAL", None),
    ("AC2 HIGH stays", "cve-2026-59330 - HIGH - WebAuthn Signature Counter Check Fails to Detect Cloned Authenticators",
     "HIGH", None),
    ("AC3 CRITICAL title rated MEDIUM since is out", "cve-2026-59273 - CRITICAL - Spring Security ELRequestMatcher allows "
     "Remote Code Execution via unrestricted SpEL evaluation", "MEDIUM", "severity_medium"),
    ("AC3 HIGH title rated MEDIUM since is out", "cve-2026-59349 - HIGH - Spring Web Services Denial of Service via "
     "Unbounded Incoming Message Size", "MEDIUM", "severity_medium"),
    ("AC3 MEDIUM title rated HIGH since stays", "cve-2026-1 - MEDIUM - Spring advisory", "HIGH", None),  # shape
    ("AC4 no panel severity, HIGH title stays", "cve-2026-1 - HIGH - Spring advisory", None, None),  # shape
    ("AC4 no panel severity, LOW title is out", "cve-2026-1 - LOW - Spring advisory", None, "severity_low"),  # shape
    ("AC4 no severity anywhere stays", "cve-2026-1 - Spring advisory", None, None),  # shape
]


def _fix_and_line_cases() -> list[tuple[str, object, object]]:
    """spring_fixes(): a Spring release fixes the advisories of its project from the same day.
    lts_transitions(): a Node line's first (LTS) release after a (Current) one."""
    day = "2026-12-17T00:00:00+00:00"
    advisories = [
        {"source": "Spring Security", "published": day, "ids": ["CVE-2026-59463"],
         "title": "cve-2026-59463 - MEDIUM - Anonymous WebFlux Actuator request sees values under when-authorized"},
        {"source": "Spring Security", "published": day, "ids": ["CVE-2026-59464"],
         "title": "cve-2026-59464 - MEDIUM - Spring Boot Cloud Foundry JWT header allows unauthenticated log injection"},
        {"source": "Spring Security", "published": day, "ids": ["CVE-2026-59466"],
         "title": "cve-2026-59466 - MEDIUM - Spring Session cookie is not marked Secure when a Spring Boot application is deployed"},
        {"source": "Spring Security", "published": "2026-12-10T00:00:00+00:00", "ids": ["CVE-2026-1"],
         "title": "cve-2026-1 - HIGH - Spring Boot advisory a week earlier"},
    ]
    def release(source: str, title: str, published: str = day) -> dict:
        return {**item(source, title, "Spring"), "published": published}
    def node(title: str, published: str) -> dict:
        return {**item("Node.js Blog", title, "Node", link=f"https://nodejs.org/{title}"), "published": published}
    oracle = [{"source": "Oracle", "title": "Oracle Critical Patch Update Advisory - January 2027",
               "link": "https://www.oracle.com/security-alerts/cpujan2027.html", "published": "2027-01-20T20:00:00+00:00"},
              {"source": "Oracle", "title": "Oracle Security Alert Advisory - CVE-2027-1",
               "link": "https://www.oracle.com/security-alerts/alert-cve-2027-1.html", "published": "2027-01-20T20:00:00+00:00"}]
    nodes = [node("Node.js 26.9.0 (Current)", "2026-10-01T00:00:00+00:00"),
             node("Node.js 26.10.0 (LTS)", "2026-10-28T00:00:00+00:00"),
             node("Node.js 26.11.0 (LTS)", "2026-11-10T00:00:00+00:00"),
             node("Node.js 24.24.0 (LTS)", "2026-12-09T00:00:00+00:00")]
    return [
        ("spring_fixes: Boot 4.2.1 fixes the Boot advisories of its day",
         _select.spring_fixes(release("Spring Blog", BOOT_421[0]), advisories), ["CVE-2026-59464", "CVE-2026-59466"]),
        ("spring_fixes: the tag feed is matched by its name",
         _select.spring_fixes(release("Spring Boot", "v4.2.1"), advisories), ["CVE-2026-59464", "CVE-2026-59466"]),
        ("spring_fixes: a release a week later fixes nothing of that week",
         _select.spring_fixes(release("Spring Blog", BOOT_421[0], "2026-12-03T00:00:00+00:00"), advisories), []),
        ("spring_fixes: another project's release fixes none of them",
         _select.spring_fixes(release("Spring Blog", "Spring Batch 6.1.1 and 6.0.7 available now!"), advisories), []),
        ("spring_fixes: an article fixes nothing",
         _select.spring_fixes(release("Spring Blog", "The X-Forwarded-* vs Forwarded Header Conundrum"), advisories), []),
        ("oracle_cpu_fixes: a MySQL patch tag on a CPU day ships it",
         _select.oracle_cpu_fixes({**item("MySQL", "mysql-8.4.8", "Infra"), "published": "2027-01-19T21:00:00+00:00"}, oracle),
         ["https://www.oracle.com/security-alerts/cpujan2027.html"]),
        ("oracle_cpu_fixes: a week later it ships nothing",
         _select.oracle_cpu_fixes({**item("MySQL", "mysql-8.4.8", "Infra"), "published": "2027-01-26T21:00:00+00:00"}, oracle), []),
        ("a MySQL patch tag with its CPU stays, tier 0",
         (exclude_reason({**item("MySQL", "mysql-8.4.8", "Infra"), "advisories": ["x"]}),
          tier({**item("MySQL", "mysql-8.4.8", "Infra"), "advisories": ["x"]})), (None, 0)),
        ("lts_transitions: only the first LTS release after Current",
         _select.lts_transitions(nodes), {nodes[1]["link"]}),
    ]


def _spring_cve(n: int) -> dict:
    return item("Spring Security", f"cve-2026-5933{n} - HIGH - Spring Security advisory {n}", "Spring")


def _article(category: str, n: int) -> dict:
    return item("Some Blog", f"{category} article {n}", category)


def feed_cases() -> list[tuple[str, list[dict], list[dict], set[str], set[str], bool]]:
    """(label, highlights, candidates, feed_links, carried_links, expect_violation)

    A highlight outside the candidates is wrong when it is a feed item from another
    window, and allowed when it is another source for the same story (CLAUDE.md "Say
    nothing you could not read"), as archive 11-12 and 11-20 took blog.google posts.
    """
    three_java = [_article("Java", n) for n in range(3)]
    google = item("Google AI", "Gemini Decisions API", "AI")
    feed = {h["link"] for h in three_java}
    return [
        ("AC8 a feed item from another window fails", three_java, three_java[:2], feed, set(), True),
        ("AC8 another source for a story passes", three_java[:2] + [google], three_java[:2], feed, set(), False),
        # the 11-12 blog.google post carried again on a later day (PR #24 review)
        ("AC8 another source an earlier digest carried fails", three_java[:2] + [google], three_java[:2], feed,
         {google["link"]}, True),
    ]


def _check_cli_cases(node_day: list[dict]) -> tuple[int, int]:
    """`check --date` reads the advisories saved with the candidates, and refuses a file without them."""
    import json
    import tempfile
    failed = total = 0
    saved_data = _select.DATA
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp)
        _select.DATA = data
        try:
            article = node_day[-1]
            (data / "archive.json").write_text(json.dumps({"digests": [
                {"date": "2026-11-12", "summary": "", "highlights": [article]},
                {"date": "2026-11-11", "summary": "", "highlights": [node_day[0]]},
                {"date": "2026-11-10", "summary": "", "highlights": [node_day[0]]}]}), encoding="utf-8")
            (data / "digest.json").write_text(json.dumps({"updated": "2026-11-13T00:00:00Z", "summary": "",
                                                          "highlights": [node_day[1]]}), encoding="utf-8")
            (data / "news.json").write_text(json.dumps({"items": node_day}), encoding="utf-8")
            saved = {"by_category": {"Node": node_day}, "excluded": [],
                     "node_security_advisories": [a.isoformat() for a in NODE_ADVISORIES]}
            for label, content, day, expected in [
                ("check --date with the saved advisories fails the article", saved, "2026-11-12", 1),
                ("check --date does not count the day's own links as carried",
                 {**saved, "by_category": {"Node": node_day[1:]}}, "2026-11-12", 0),
                ("check --date fails a link another day carried",
                 {**saved, "by_category": {"Node": node_day[:1]}}, "2026-11-10", 1),
                ("check refuses a candidates file without advisories", {k: v for k, v in saved.items()
                                                                       if k != "node_security_advisories"}, "2026-11-12", 2),
            ]:
                total += 1
                path = data / "candidates.json"
                path.write_text(json.dumps(content), encoding="utf-8")
                code = _select.main(["check", "--candidates", str(path), "--date", day])
                if code != expected:
                    failed += 1
                    print(f"FAIL  {label}: exit {code}, expected {expected}")
            # #35 AC4: check on data/digest.json also holds every highlight to a headline
            path.write_text(json.dumps({**saved, "by_category": {"Node": node_day[1:]}}), encoding="utf-8")
            long_headline = "Claude Enterprise, Microsoft Purview 민감도 레이블 차단 지원"
            for label, updated, headline, expected in [
                # 2026-12-13T15:00Z is 12-14 00:00 KST, the digest's day
                ("check fails a digest highlight without a headline", "2026-12-13T15:00:00Z", None, 1),
                ("check fails a digest headline over 40 characters", "2026-12-13T15:00:00Z", long_headline, 1),
                ("check passes a digest headline of 40 characters", "2026-12-13T15:00:00Z",
                 "Anthropic, Claude 아티팩트 공유 페이지 Explore 베타", 0),
                ("check exempts a digest dated before HEADLINE_SINCE in KST", "2026-12-13T14:59:59Z", long_headline, 0),
            ]:
                total += 1
                highlight = {**node_day[1], **({"headline": headline} if headline else {})}
                (data / "digest.json").write_text(json.dumps({"updated": updated, "summary": "",
                                                              "highlights": [highlight]}), encoding="utf-8")
                code = _select.main(["check", "--candidates", str(path)])
                if code != expected:
                    failed += 1
                    print(f"FAIL  {label}: exit {code}, expected {expected}")
            # a backfill day from HEADLINE_SINCE on is held to it; the 11-12 cases above are not
            (data / "digest.json").write_text(json.dumps({"updated": "2026-12-15T00:00:00Z", "summary": "",
                                                          "highlights": []}), encoding="utf-8")
            for label, headline, expected in [
                ("check --date fails a backfill day without a headline", None, 1),
                ("check --date passes a backfill day with a headline", "Node.js 22.23.5 보안 릴리스", 0),
            ]:
                total += 1
                highlight = {**node_day[1], **({"headline": headline} if headline else {})}
                (data / "archive.json").write_text(json.dumps({"digests": [
                    {"date": "2026-12-14", "summary": "", "highlights": [highlight]}]}), encoding="utf-8")
                code = _select.main(["check", "--candidates", str(path), "--date", "2026-12-14"])
                if code != expected:
                    failed += 1
                    print(f"FAIL  {label}: exit {code}, expected {expected}")
        finally:
            _select.DATA = saved_data
    return failed, total


def _severity_cli_cases() -> tuple[int, int]:
    """#37: `candidates` saves the severity it judged by, and `check` uses that one."""
    import contextlib
    import io
    import json
    import tempfile
    failed = total = 0

    def expect(label: str, got: object, expected: object) -> None:
        nonlocal failed, total
        total += 1
        if got != expected:
            failed += 1
            print(f"FAIL  severity CLI: {label} -> {got!r}, expected {expected!r}")

    def run(*argv: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = _select.main(list(argv))
        return code, out.getvalue()

    def advisory(n: int, title_severity: str) -> dict:
        return {**news(f"cve-2026-{n} - {title_severity} - Spring advisory {n}", "Spring Security",
                       SINCE + timedelta(hours=3), SINCE, link=f"https://spring.io/security/cve-2026-{n}"),
                "category": "Spring"}

    lowered, raised, unrated, unlisted = (
        advisory(1, "HIGH"), advisory(2, "MEDIUM"), advisory(3, "LOW"), advisory(4, "HIGH"))
    post = {**news("Java4Shell (CVE-2026-114938): What It Is", "Foojay", SINCE + timedelta(hours=3), SINCE),
            "category": "Java"}
    saved_data = _select.DATA
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp)

        def write(name: str, content: dict) -> None:
            (data / name).write_text(json.dumps(content), encoding="utf-8")

        def write_panel(lowered_to: str, raised_to: str) -> None:
            write("security.json", {"items": [
                {**lowered, "severity": lowered_to}, {**raised, "severity": raised_to}, {**unrated, "severity": None}]})

        def write_digest(highlight: dict) -> None:
            write("digest.json", {"updated": SINCE.isoformat(), "summary": "", "highlights": [highlight]})

        _select.DATA = data
        try:
            write("news.json", {"items": [lowered, raised, unrated, unlisted, post]})
            write("archive.json", {"digests": []})
            write("digest.json", {"updated": SINCE.isoformat(), "summary": "", "highlights": []})
            write_panel("MEDIUM", "HIGH")
            _, output = run("candidates")
            (data / "candidates.json").write_text(output, encoding="utf-8")
            saved = json.loads(output)
            expect("AC1 AC3 AC4 excluded with the severity", [(e["link"], e["reason"], e.get("severity")) for e in saved["excluded"]],
                   [(lowered["link"], "severity_medium", "MEDIUM"), (unrated["link"], "severity_low", "LOW")])
            expect("AC2 AC3 AC4 eligible as tier 0",
                   [(e["link"], e["tier"], e.get("severity")) for e in saved["by_category"]["Spring"]],
                   [(raised["link"], 0, "HIGH"), (unlisted["link"], 0, "HIGH")])
            expect("AC6 a CVE post carries no severity",
                   [(e["tier"], "severity" in e) for e in saved["by_category"]["Java"]], [(0, False)])
            # the panel moves on after the candidates were saved: the verdict does not
            for label, panel in [("same panel", ("MEDIUM", "HIGH")), ("panel changed since", ("HIGH", "MEDIUM"))]:
                write_panel(*panel)
                for highlight, expected in [(lowered, 1), (raised, 0)]:
                    write("archive.json", {"digests": []})
                    write_digest(highlight)
                    code, output = run("check", "--candidates", str(data / "candidates.json"))
                    expect(f"AC7 check, {label}, {highlight['title']}", (code, highlight["link"] in output),
                           (expected, bool(expected)))
                    write("archive.json", {"digests": [{"date": "2026-11-25", "summary": "", "highlights": [highlight]}]})
                    write_digest(post)
                    code, output = run("check", "--candidates", str(data / "candidates.json"), "--date", "2026-11-25")
                    expect(f"AC7 check --date, {label}, {highlight['title']}", (code, highlight["link"] in output),
                           (expected, bool(expected)))
        finally:
            _select.DATA = saved_data
    return failed, total


def _cutoff_cli_cases() -> tuple[int, int]:
    """#19: the window starts at the digest's `cutoff`, the newest collected_at it read, not at
    `updated`, and `candidates` reports the cutoff the next digest records."""
    import contextlib
    import io
    import json
    import tempfile
    read_at = datetime(2026, 12, 21, 22, 2, tzinfo=timezone.utc)
    updated = read_at + timedelta(minutes=3)
    during_run = news("Collected while the routine ran", "Inside Java", read_at + timedelta(minutes=1),
                      read_at, "https://example.com/during-run")
    later = news("Collected after the digest", "Inside Java", updated + timedelta(hours=1),
                 updated, "https://example.com/later")

    def run(digest: dict, items: list[dict], *args: str) -> dict:
        (data / "digest.json").write_text(json.dumps({"summary": "", "highlights": [], **digest}),
                                          encoding="utf-8")
        (data / "news.json").write_text(json.dumps({"items": items}), encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            _select.main(["candidates", *args])
        return json.loads(out.getvalue())

    def links(result: dict) -> set[str]:
        return {c["link"] for entries in result["by_category"].values() for c in entries}

    failed = total = 0
    saved_data = _select.DATA
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp)
        _select.DATA = data
        try:
            (data / "archive.json").write_text(json.dumps({"digests": []}), encoding="utf-8")
            (data / "security.json").write_text(json.dumps({"items": []}), encoding="utf-8")
            with_cutoff = {"updated": updated.isoformat(), "cutoff": read_at.isoformat()}
            for label, got, expected in [
                ("an item collected while the routine ran is a candidate the next day",
                 "https://example.com/during-run" in links(run(with_cutoff, [during_run])), True),
                ("a digest without a cutoff starts the window at updated",
                 "https://example.com/during-run" in links(run({"updated": updated.isoformat()}, [during_run])),
                 False),
                ("candidates reports the cutoff as the window start",
                 run(with_cutoff, [during_run])["since"] == read_at.isoformat(), True),
                ("candidates reports the newest collected_at as the next cutoff",
                 _select._parse_time(run(with_cutoff, [during_run, later])["cutoff"])
                 == _select._parse_time(later["collected_at"]), True),
                ("the next cutoff never falls before the window start",
                 run(with_cutoff, [])["cutoff"] == read_at.isoformat(), True),
                ("an empty window keeps the cutoff though older items are in the feed",
                 run(with_cutoff, [news("Collected the day before", "Inside Java", read_at - timedelta(days=1),
                                        read_at - timedelta(days=1), "https://example.com/older")])["cutoff"]
                 == read_at.isoformat(), True),
                ("a backfill window's cutoff stops at --until",
                 _select._parse_time(run(with_cutoff, [during_run, later], "--until",
                                         (updated + timedelta(minutes=30)).isoformat())["cutoff"])
                 == _select._parse_time(during_run["collected_at"]), True),
            ]:
                total += 1
                if got != expected:
                    failed += 1
                    print(f"FAIL  {label}: {got}, expected {expected}")
        finally:
            _select.DATA = saved_data
    return failed, total


def check_cases() -> list[tuple[str, list[dict], list[dict], bool]]:
    """(label, highlights, candidates, expect_violation)"""
    cats = ["Java", "Spring", "AI", "Agents", "Architecture", "Python"]
    cats += ["Kotlin", "Node", "Go", "Rust", "TypeScript", "Infra", "Korea"]
    twenty = [_article(c, n) for c in cats for n in range(2)][:20]
    twenty_one = twenty + [_article("DataScience", 0)]
    three_java = [_article("Java", n) for n in range(3)]
    four_java = three_java + [_article("Java", 3)]
    cves = [_spring_cve(n) for n in range(4)]
    blog = [_article("Spring", n) for n in range(4)]
    quiz = item("Real Python", "Quiz: Python Conditional Statements", "Python")
    ainews = item("Latent Space", "[AINews] Gemini 4 Neon marks GDM's full return as a Frontier Lab", "Agents")
    sec_patch = item("Pydantic AI", "v1.107.11 (2026-11-24)", "Agents",
                     "What's Changed 🛡️ Security GHSA-7xcv-6766-v6v5 (medium, CVE-2026-136643)")
    # the digest carries a Korean summary, not the feed's, so check() reads the candidate's
    sec_patch_highlight = {**sec_patch, "summary": "보안 수정이 들어간 패치입니다."}
    agents_item = item("Simon Willison", "Gemini Decisions API", "Agents")
    moved = {**agents_item, "category": "AI"}
    return [
        ("AC1 twenty in total passes", twenty, twenty, False),
        ("AC1 twenty-one in total fails", twenty_one, twenty_one, True),
        ("AC1 three in a category passes", three_java, three_java, False),
        ("AC1 four in a category fails", four_java, four_java, True),
        ("AC2 over-cap category skipping a tier-0 for a tier-2 fails", cves[:2] + blog[:1], cves + blog, True),
        ("AC2 over-cap category of tier-0 passes", cves[:3], cves + blog, False),
        ("AC2 over-cap category stopping short still keeps tier order", blog[:2], cves + blog, True),
        ("AC2 over-cap category taking every tier-0 first passes", cves[:1] + blog[:2], cves[:1] + blog, False),
        ("AC2 category within its cap leaves the choice to selection", blog[:2], cves[:1] + blog[:2], False),
        ("AC3-6 excluded item in the digest fails", [quiz], [quiz], True),
        ("AC4 [AINews] in the digest fails", [ainews], [ainews], True),
        ("AC5 security patch read through its candidate passes", [sec_patch_highlight], [sec_patch], False),
        # #27 a feed item stays in the category its candidate carries
        ("feed item moved to another category fails", [moved], [agents_item], True),
        ("feed item in its own category passes", [agents_item], [agents_item], False),
    ]


def release_line_cases() -> list[tuple[str, list[dict], list[dict], bool]]:
    """(label, highlights, candidates, expect_violation) — one release shipped on several lines"""
    node = [_node_release(t, p) for t, p in [  # 2026-12-09, one security release on three lines
        ("Node.js 26.15.0 (LTS)", "2026-12-09T08:57:27+00:00"),
        ("Node.js 24.24.0 (LTS)", "2026-12-09T08:57:31+00:00"),
        ("Node.js 22.24.0 (LTS)", "2026-12-09T08:57:40+00:00")]]
    earlier = _node_release("Node.js 24.23.0 (LTS)", "2026-11-30T23:08:00+00:00")
    go = [{**item("Go Releases", t, "Go"), "published": "2026-12-08T16:43:00+00:00"}
          for t in ("[release-branch.go1.27] go1.27.5", "[release-branch.go1.26] go1.26.12")]
    return [
        ("three lines of one Node release fail", node, node, True),
        ("one line of a Node release passes", node[:1], node, False),
        ("Node releases nine days apart are two releases", [node[1], earlier], node + [earlier], False),
        ("two lines of one Go release fail", go, go, True),
        ("one line of a Go release passes", go[1:], go, False),
    ]


def skip_cases() -> list[tuple[str, list[dict], list[dict], dict[str, str], bool]]:
    """(label, highlights, candidates, skipped, expect_violation) — the M1 gate's skip list"""
    cves = [_spring_cve(n) for n in range(2)]
    blog = [_article("Spring", n) for n in range(3)]  # five eligible, over the cap of three
    picks = cves[:1] + blog[:2]
    return [
        ("AC2 an unpicked tier-0 with no reason fails", picks, cves + blog, {}, True),
        ("AC2 a tier-0 skipped as duplicate passes", picks, cves + blog, {cves[1]["link"]: "duplicate"}, False),
        ("AC2 a tier-0 skipped as unreadable passes", picks, cves + blog, {cves[1]["link"]: "unreadable"}, False),
    ]


# STEP 2 of the routine: collected after the last digest, with a published date unless it
# is a security advisory, not part of a back catalogue (late_feed_cases), and never carried
# before.
SINCE = datetime(2026, 11, 26, 0, 30, tzinfo=timezone.utc)
KST = timezone(timedelta(hours=9))


def news(title: str, source: str, collected: datetime, published: datetime | None,
         link: str = "") -> dict:
    out = item(source, title, "Java", link=link)
    out["collected_at"] = collected.astimezone(KST).isoformat()
    out["published"] = published.isoformat() if published else None
    return out


def candidate_cases() -> list[tuple[str, dict, datetime | None, set[str], bool]]:
    """(label, item, until, known_links, expect_candidate)"""
    after = SINCE + timedelta(hours=3)
    fresh = SINCE - timedelta(days=1)
    stale = SINCE - timedelta(days=8)
    return [
        ("collected after the last digest", news("a", "Inside Java", after, fresh), None, set(), True),
        ("collected at the last digest", news("b", "Inside Java", SINCE, fresh), None, set(), False),
        ("collected before the last digest", news("c", "Inside Java", SINCE - timedelta(minutes=1), fresh), None, set(), False),
        ("published 6 days before", news("d", "Inside Java", after, SINCE - timedelta(days=6)), None, set(), True),
        ("a lone item published 8 days before is a late post", news("e", "Inside Java", after, stale), None, set(), True),
        ("no published date", news("f", "Inside Java", after, None), None, set(), False),
        ("Spring Security ignores the 7 days", news("g", "Spring Security", after, stale), None, set(), True),
        ("CVE in the title ignores the 7 days", news("Java4Shell (CVE-2026-114938): What It Is", "Foojay", after, stale), None, set(), True),
        ("security advisory with no published date", news("h", "Node.js Security", after, None), None, set(), True),
        ("already carried", news("i", "Inside Java", after, fresh, link="https://x.test/i"), None, {"https://x.test/i"}, False),
        ("inside a backfill window", news("j", "Inside Java", after, fresh), SINCE + timedelta(hours=3), set(), True),
        ("after a backfill window", news("k", "Inside Java", after, fresh), SINCE + timedelta(hours=2), set(), False),
    ]


def backfill_cases() -> list[tuple[str, dict, bool]]:
    """(label, item, expect_candidate) for a later backfill day, window starting a day after SINCE.

    The 7-day line stays anchored to the last digest, not to the day's window.
    """
    later = SINCE + timedelta(days=1, hours=3)
    return [
        ("6 days before the digest, 7.5 before the day", news("l", "NAVER D2", later, SINCE - timedelta(days=6, hours=12)), True),
        ("a lone item 8 days before the digest", news("m", "NAVER D2", later, SINCE - timedelta(days=8)), True),
        ("collected before the day's window", news("n", "NAVER D2", SINCE + timedelta(hours=12), SINCE), False),
    ]


def late_feed_cases() -> list[tuple[str, list[dict], datetime | None, bool]]:
    """(label, items, since, expect the last item to be a candidate)

    Three or more items published over 7 days before the last digest, brought by one feed
    in one collection run, are a back catalogue (a new feed, an outage ending, a link
    change). Fewer are late posts (2026-12-19: DeepMind's "Introducing Gemini Helium",
    dated 12-08 in the feed, never reached a digest).
    """
    run = SINCE + timedelta(hours=3)
    stale = SINCE - timedelta(days=11)

    def burst(source: str, n: int, when: datetime = run) -> list[dict]:
        return [news(f"{source} {i}", source, when, stale - timedelta(days=i)) for i in range(n)]

    helium = news("Introducing Gemini Helium", "DeepMind", run, SINCE - timedelta(days=11))
    later = SINCE + timedelta(days=1)
    return [
        ("a lone late post", [helium], None, True),
        ("two late posts in one run", burst("DeepMind", 2), None, True),
        ("a lone post 13 days before", [news("u", "DeepMind", run, SINCE - timedelta(days=13))], None, True),
        ("a lone post 15 days before is past the limit", [news("v", "DeepMind", run, SINCE - timedelta(days=15))], None, False),
        ("an advisory 20 days before", [news("w", "Spring Security", run, SINCE - timedelta(days=20))], None, True),
        ("three late items in one run are a back catalogue", burst("Claude Blog", 3), None, False),
        ("a new Hacker News query shares the source name", burst("Hacker News", 3), None, False),
        ("late items of one feed in separate runs",
         burst("Kotlin", 2) + burst("Kotlin", 1, run + timedelta(hours=1)), None, True),
        ("a fresh item in a back-catalogue run", burst("Claude Blog", 3) + [news("new", "Claude Blog", run, SINCE)], None, True),
        ("a CVE post in a back-catalogue run", burst("Foojay", 3) + [news("CVE-2026-1 in X", "Foojay", run, stale)], None, True),
        ("no published date next to a lone late post", [helium, news("p", "DeepMind", run, None)], None, False),
        ("a back catalogue on a later backfill day",
         burst("NAVER D2", 3, later + timedelta(hours=3)), later, False),
        ("6.5 days before the digest stays fresh on a later backfill day",
         [news(f"t{i}", "NAVER D2", later + timedelta(hours=3), SINCE - timedelta(days=6, hours=12)) for i in range(3)], later, True),
    ]


# #35 AC4 (headline, expect_violation): real 12-11 headlines of 50, 43 and 40 characters
HEADLINE_CASES = [
    ("Claude Enterprise, Microsoft Purview 민감도 레이블 차단 지원", True),
    ("Cloudflare Artifacts, 90일 만에 Git 저장소 4천만 개로", True),
    ("Anthropic, Claude 아티팩트 공유 페이지 Explore 베타", False),
    ("Claude Tag, Slack에서 정식 출시", False),
    ("", True),
    ("   ", True),
]


def scope_cases() -> list[tuple[str, dict, object]]:
    """The digest's scope (CLAUDE.md, Digest scope), judged with the real sets in place.
    Every other case here runs with the scope open, because it tests a rule that does not
    depend on scope: Node and Go machinery stays in the script for the day either comes back."""
    return [
        ("a Kotlin article is out", item("kotlinlang.org", "Kotlin 2.4.0 Released", "Kotlin"), "out_of_scope"),
        ("a TypeScript release is out", item("TypeScript Blog", "Announcing TypeScript 7.1", "TypeScript"), "out_of_scope"),
        ("a Go release is out", item("Go Releases", "[release-branch.go1.28] go1.28.0", "Go"), "out_of_scope"),
        ("a Rust post is out", item("Rust Blog", "Announcing Rust 1.99.0", "Rust"), "out_of_scope"),
        ("a Node rule reason still wins", item("Node.js Blog", "Node.js 26.15.1 (LTS)", "Node"), "node_point"),
        # 2026-12-23 carried two of these, dated 12-08, in three Infra slots
        ("a Kubernetes CVE is out", item("Kubernetes CVE", "CVE-2026-124275", "Infra"), "out_of_scope"),
        ("a Kubernetes release is out", item("Kubernetes", "Kubernetes v1.38.0", "Infra"), "out_of_scope"),
        ("a Kubernetes end of life is out",
         item("endoflife.date", "Kubernetes 1.35 reaches end of life on 2027-01-10", "Infra"), "out_of_scope"),
        ("a Spring end of life stays",
         item("endoflife.date", "Spring Boot 4.0 reaches end of life on 2026-12-31", "Spring"), None),
        ("a PostgreSQL release stays", item("PostgreSQL", "PostgreSQL 19 Released!", "Infra"), None),
        ("a Java article stays", item("Foojay", "Java on Kubernetes: JVM Memory and CPU in Containers", "Java"), None),
        ("Langfuse stays", item("Langfuse", "v3.200.0", "AIPlatform"), None),
    ]


_SCOPE = ("OUT_OF_SCOPE_CATEGORIES", "OUT_OF_SCOPE_SOURCES")


def main() -> int:
    saved = {name: getattr(_select, name) for name in _SCOPE}
    for name in _SCOPE:
        setattr(_select, name, frozenset())
    try:
        total, failed = _rule_cases()
    finally:
        for name, value in saved.items():
            setattr(_select, name, value)
    for label, it, expected in scope_cases():
        total += 1
        got = exclude_reason(it)
        if got != expected:
            failed += 1
            print(f"FAIL  scope: {label} -> {got!r}, expected {expected!r}")
    # an off-stack security candidate may be left out of the tier order
    total += 1
    day = [_article("Python", n) for n in range(3)]
    attack = item("Socket", "pymilvus 3.0.6 compromised: CVE-2026-150001", "Python")
    got = check(day[:1], day + [attack], {attack["link"]: "off_stack"})
    if got:
        failed += 1
        print(f"FAIL  check: an off_stack skip leaves a security candidate out -> {got!r}")
    if failed:
        print(f"\n{failed}/{total} FAILED")
        return 1
    print(f"all {total} select_digest cases passed")
    return 0


def _rule_cases() -> tuple[int, int]:
    failed = 0
    total = 0
    for headline, expected in HEADLINE_CASES:
        total += 1
        got = bool(_select.headline_violations([{**item("x", "t"), "headline": headline}]))
        if got != expected:
            failed += 1
            print(f"FAIL  headline_violations({headline!r}) = {got}, expected {expected}")
    total += 1
    if not _select.headline_violations([item("x", "no headline field")]):
        failed += 1
        print("FAIL  headline_violations: a highlight without the field passes")
    for source, title, summary, expected in EXCLUDE_CASES:
        total += 1
        got = exclude_reason(item(source, title, summary=summary))
        if got != expected:
            failed += 1
            print(f"FAIL  exclude_reason({source!r}, {title!r}) = {got!r}, expected {expected!r}")
    for source, title, expected in TIER_CASES:
        total += 1
        got = tier(item(source, title, SOURCE_CATEGORY[source], TIER_SUMMARIES.get(title, "")))
        if got != expected:
            failed += 1
            print(f"FAIL  tier({source!r}, {title!r}) = {got!r}, expected {expected!r}")
    for label, case, expected_reason, expected_tier in CVE_CASES:
        total += 1
        got = (exclude_reason(case), tier(case))
        if got != (expected_reason, expected_tier):
            failed += 1
            print(f"FAIL  cves: {label} -> {got!r}, expected {(expected_reason, expected_tier)!r}")
    for label, got, expected in _fix_and_line_cases():
        total += 1
        if got != expected:
            failed += 1
            print(f"FAIL  {label} -> {got!r}, expected {expected!r}")
    for title, expected in RELEASE_SHAPE_CASES:
        total += 1
        got = _select._release_shaped(title)
        if got != expected:
            failed += 1
            print(f"FAIL  _release_shaped({title!r}) = {got}, expected {expected}")
    for label, title, severity, expected in SEVERITY_CASES:
        total += 1
        advisory = {**item("Spring Security", title, "Spring"), "severity": severity}
        got = exclude_reason(advisory)
        if got != expected or (got is None and tier(advisory) != 0):
            failed += 1
            print(f"FAIL  severity: {label} -> {got!r} tier {tier(advisory)}, expected {expected!r}")
    for label, node_item, dates, expected_reason, expected_tier in NODE_SECURITY_CASES:
        total += 1
        got = (exclude_reason(node_item, dates), tier(node_item, dates))
        if got != (expected_reason, expected_tier):
            failed += 1
            print(f"FAIL  Node security: {label} -> {got!r}, expected {(expected_reason, expected_tier)!r}")
    total += 1
    got = _select.node_security_advisories(SECURITY_JSON)
    if got != sorted(NODE_ADVISORIES):
        failed += 1
        print(f"FAIL  node_security_advisories -> {got!r}")
    # 11-11: three security releases and an article; the article alone breaks tier order
    # only when check() judges the releases with the advisories the candidates carried.
    node_day = [c[1] for c in NODE_SECURITY_CASES[:2]] + [
        _node_release("Node.js 24.22.3 (LTS)", "2026-11-11T16:45:11+00:00"), NODE_SECURITY_CASES[-1][1]]
    article = node_day[-1:]
    for label, picks, advisories, expect_violation in [
        ("Node: the article over three security releases fails", article, NODE_ADVISORIES, True),
        ("Node: one release on three lines carried three times fails", node_day[:3], NODE_ADVISORIES, True),
        ("Node: one line of the security release plus the article passes",
         node_day[:1] + article, NODE_ADVISORIES, False),
        ("Node: without advisories the point releases are out and the article passes", article, [], False),
    ]:
        total += 1
        got = check(picks, node_day, node_security_advisories=advisories)
        if bool(got) != expect_violation:
            failed += 1
            print(f"FAIL  check: {label} -> {got!r}")
    for failed_cli, total_cli in (_check_cli_cases(node_day), _severity_cli_cases(), _cutoff_cli_cases()):
        failed += failed_cli
        total += total_cli
    for label, highlights, candidates, expect_violation in check_cases():
        total += 1
        got = check(highlights, candidates)
        if bool(got) != expect_violation:
            failed += 1
            print(f"FAIL  check: {label} -> {got!r}")
    for label, highlights, candidates, feed, carried, expect_violation in feed_cases():
        total += 1
        got = check(highlights, candidates, feed_links=feed, carried_links=carried)
        if bool(got) != expect_violation:
            failed += 1
            print(f"FAIL  check: {label} -> {got!r}")
    for label, highlights, candidates, expect_violation in release_line_cases():
        total += 1
        got = check(highlights, candidates, node_security_advisories=[
            datetime(2026, 12, 9, tzinfo=timezone.utc)])
        if bool(got) != expect_violation:
            failed += 1
            print(f"FAIL  check: {label} -> {got!r}")
    for label, highlights, candidates, skipped, expect_violation in skip_cases():
        total += 1
        got = check(highlights, candidates, skipped)
        if bool(got) != expect_violation:
            failed += 1
            print(f"FAIL  check: {label} -> {got!r}")
    for label, news_item, until, known, expected in candidate_cases():
        total += 1
        got = bool(select_candidates([news_item], SINCE, known, until=until))
        if got != expected:
            failed += 1
            print(f"FAIL  select_candidates: {label} -> {got}, expected {expected}")
    for label, news_item, expected in backfill_cases():
        total += 1
        got = bool(select_candidates([news_item], SINCE, set(), since=SINCE + timedelta(days=1)))
        if got != expected:
            failed += 1
            print(f"FAIL  select_candidates backfill: {label} -> {got}, expected {expected}")
    for label, items, since, expected in late_feed_cases():
        total += 1
        got = items[-1]["link"] in {c["link"] for c in select_candidates(items, SINCE, set(), since=since)}
        if got != expected:
            failed += 1
            print(f"FAIL  select_candidates late feed: {label} -> {got}, expected {expected}")
    for argv in (["candidates", "--since", "2026-11-26"], ["candidates", "--until", "2026-11-26T00:06:00"]):
        # a window bound without an offset is refused by argparse instead of crashing later
        total += 1
        try:
            _select.main(argv)
            code = 0
        except SystemExit as e:
            code = e.code
        if code != 2:
            failed += 1
            print(f"FAIL  main({argv!r}) exit {code!r}, expected 2")
    return total, failed


if __name__ == "__main__":
    raise SystemExit(main())
