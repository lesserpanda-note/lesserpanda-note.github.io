#!/usr/bin/env python3
"""Deterministic half of the daily digest selection.

The digest routines (local SKILL.md and the cloud prompt) leave these to this script
and keep the rest for the model:

- exclude_reason(): candidates that never qualify — what lies outside the digest's scope
  (Kotlin, Node, Go, Rust, TypeScript and Kubernetes), quizzes, link-roundup newsletters,
  Byline Network product reviews, patch bumps from library and Spring release-tag feeds
  (unless they fix a CVE), prereleases, Node point releases (unless they are a Node
  security release) and Spring Security advisories rated MEDIUM or LOW.
- tier(): the priority band inside a category — 0 security advisory or a release that
  fixes a CVE, 1 a change of release line (a major release; on the stack categories also
  a feature GA, an LTS and an end of life), 2 everything else. Which item to take inside a
  band is the model's call.
- same_release(): one release shipped on several lines at once — Node 26/24/22 LTS,
  Go 1.27.x and 1.26.x — which the digest carries as one highlight, not one per line.
- check(): the caps (20 in total, 3 per category), no excluded item, at most one
  highlight per release across lines, and, in a category with more eligible candidates
  than its cap, no lower band taken while a higher one was left out.
- headline_violations(): every highlight carries a `headline` of at most HEADLINE_MAX
  characters, the line the digest mail shows. Days before HEADLINE_SINCE are exempt.

Every decision reads only news.json fields (title, source, category, summary, published,
and `cves`, the CVE ids fetch_news.py found anywhere in the feed entry, since the stored
summary is cut at 220 characters), because the cloud routine cannot open article bodies.
Three inputs come from data/security.json. One is the dates of Node's "Security Releases"
advisories: the Node.js Blog feed has no summary, so its point releases can only be told
apart from a security release by an advisory within NODE_ADVISORY_WINDOW of them. Another
is the severity of Spring's advisories, which Spring revises after news.json has stored
the title. The third is the Spring advisories themselves: a Spring release published
within SPRING_ADVISORY_WINDOW of an advisory that names its project ships that fix, and
`candidates` adds the advisory's id to the release's `cves`. One Node input comes from
news.json itself: the first `(LTS)` release of a line news.json has seen as `(Current)`
is its LTS transition (`lts_transition`).

CLI, run from the repo root before and after the model's selection:

  python scripts/select_digest.py candidates [--since ISO] [--until ISO] > candidates.json
  python scripts/select_digest.py check --candidates candidates.json [--date YYYY-MM-DD]
                                        [--skip URL duplicate|unreadable|off_stack]...

`candidates` applies STEP 2 of the routine (the window since the last digest's `cutoff`) and
the exclusions, grouped by category and tier, and reports the `cutoff` the digest chosen
from it records. `check` judges data/digest.json, or the
archive.json day given by --date, against the candidates saved for that window — saved,
because once the digest is written the previous `cutoff` that bounded it is gone, and
because an advisory's severity may be revised in between.
It prints one line per violation and exits 1 if there is any.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from collections.abc import Collection, Iterable, Mapping
from datetime import datetime, timedelta, timezone
from pathlib import Path

MAX_HIGHLIGHTS = 20  # 10 until 2026-12-22. Applied after the per-category picks (CLAUDE.md, How many)
MAX_PER_CATEGORY = 3
# The digest mail's one Korean line per highlight (CLAUDE.md, Writing Style).
HEADLINE_MAX = 40
# The first day `check` holds to it. Earlier archived days predate the field or the cap
# (2026-12-11 carried headlines of 43 and 50 characters); a backfill day on or after it is
# checked like the new digest.
HEADLINE_SINCE = "2026-12-14"
# A digest's day, as archive.json dates it: its `updated` in KST.
KST = timezone(timedelta(hours=9))

# GitHub release feeds of libraries (not languages or runtimes): their patch tags are
# noise unless the notes say security. Feed names as in FEEDS of fetch_news.py.
LIBRARY_RELEASE_FEEDS = frozenset({
    "Transformers", "MCP servers", "Pydantic AI", "LlamaIndex", "CrewAI", "NumPy", "pandas",
})
# GitHub release-tag feeds of Spring projects ("v4.2.1"). Their patch tags are noise unless
# they fix a CVE, like the library feeds'; unlike those, their x.y.0 is a feature GA. They
# are there because the Spring Blog feed lists only its last four posts and the feed is
# collected one to five times a day, so a busy release day pushes posts out unread
# (2026-12-17: Spring Boot 4.2.1, which fixed CVE-2026-59463..59466, never reached news.json).
SPRING_TAG_FEEDS = frozenset({"Spring Boot", "Spring Framework"})
# Release-tag feeds of the infrastructure the services run on (category Infra) and of the
# LLM platform tooling the readers operate (Langfuse, agentgateway; category AIPlatform). Their tags
# carry no notes worth a highlight, so a patch tag is dropped unless it fixes a CVE.
INFRA_TAG_FEEDS = frozenset({"MySQL", "MongoDB", "Redis", "ClickHouse", "Kafka", "Kubernetes"})
TOOL_TAG_FEEDS = frozenset({"Langfuse", "agentgateway"})
PATCH_BUMP_FEEDS = LIBRARY_RELEASE_FEEDS | SPRING_TAG_FEEDS | INFRA_TAG_FEEDS | TOOL_TAG_FEEDS
# The project's own feeds of the languages, runtimes and frameworks the readers build on.
# There a release that opens a feature line (Spring Boot 4.3.0, Go 1.28, TypeScript 7.1,
# Python 3.15.0, Hibernate 8.0), a JDK GA, an LTS and an end of life change what they run,
# so they are tier 1 with the majors; elsewhere only x.0 is. Only the vendor's own feeds:
# a blog's "more-log4j2-2.2.0 has been released" (Foojay, 12-18) is not a stack release.
# The pattern, where there is one, is what a title must start with: the TypeScript tags
# also carry the VS Code extension's ("vscode-typescript/v1.1.0").
FEATURE_RELEASE_FEEDS: dict[str, re.Pattern[str] | None] = {
    "Spring Blog": re.compile(r"^Spring\b"), "Spring Boot": None, "Spring Framework": None,
    "Hibernate": None, "Inside Java": None, "Kotlin": None, "Go Blog": None, "Go Releases": None,
    "Rust Blog": None, "Rust Releases": None, "TypeScript Blog": None,
    "TypeScript Releases": re.compile(r"^TypeScript\b"), "Python Insider": None, "Node.js Blog": None,
    "PostgreSQL": None, "MySQL": None, "MongoDB": None, "Redis": None, "ClickHouse": None, "Kafka": None,
    "Kubernetes": re.compile(r"^Kubernetes\b"), "endoflife.date": None,
}
# Feeds whose x.y.0 is not a feature GA: Node's routine minors, and three databases that
# spell their releases their own way (_db_release).
NOT_DOTTED_GA = frozenset({"Node.js Blog", "PostgreSQL", "MongoDB", "ClickHouse"})
# The security tripwire feeds; data/security.json collects the same advisories for the panel.
SECURITY_FEEDS = frozenset({"Spring Security", "Node.js Security"})
# Severities that leave a Spring Security advisory to the security panel alone.
PANEL_ONLY_SEVERITIES = frozenset({"MEDIUM", "LOW"})

# A Node.js Blog release this close to a Node "Security Releases" advisory is that security
# release. The advisory's feed time is often midnight UTC of the release day, the release
# itself that afternoon (2026-11-11: 00:00Z advisory, 16:45Z releases).
NODE_ADVISORY_WINDOW = timedelta(days=1)
# A Spring release this close to a Spring advisory that names its project fixes it: Spring
# publishes the advisories and the releases that fix them on the same day (2026-12-17: Boot
# 4.2.1 and CVE-2026-59463..59466; 12-18: Spring AI 2.1.1 a day after its 12-17 advisories).
SPRING_ADVISORY_WINDOW = timedelta(days=1)

# Feeds that ship one release on several lines at once, and the title of one line's
# release. The lines go out together (2026-12-09: Node 26.15.0, 24.24.0 and 22.24.0 at
# 08:57Z; 2026-11-11: 16:44Z and 16:45Z), so items this close are one release. The
# titles are in LINE_RELEASE_TITLES below the regexes.
RELEASE_LINE_WINDOW = timedelta(hours=6)

# An item published longer ago than this before the last digest is late. A feed that brings
# BACK_CATALOGUE_BURST or more late items in one collection run is delivering a back
# catalogue, not news: a newly added feed (2026-11-30: Claude Blog 17, Google AI 14), or one
# that came back from an outage or changed its links. Fewer is a late post, and it stays
# (2026-12-19: DeepMind's "Introducing Gemini Helium", dated 12-08 in the feed though the
# page says 12-18), unless it is older than LATE_POST_LIMIT: a lone item that old is a
# re-slugged or re-dated old post more likely than news (late posts seen so far were 8-13
# days). fetch_news.py drops items published over 30 days ago.
PUBLISHED_WINDOW = timedelta(days=7)
BACK_CATALOGUE_BURST = 3
LATE_POST_LIMIT = timedelta(days=14)
# Reasons the routine may give for leaving a higher-tier candidate out (M1 gate decision).
# `off_stack`: about software the reader does not run (CLAUDE.md, The reader), such as a
# supply-chain attack on a package outside the stack (2026-12-23: pymilvus).
SKIP_REASONS = ("duplicate", "unreadable", "off_stack")
# What the site collects but the digest never carries (CLAUDE.md, Digest scope; the owner's
# call on 2026-12-23): the categories of stacks the reader does not build on, and
# Kubernetes within Infra, whose CVE feed filled two of three Infra slots that day.
OUT_OF_SCOPE_CATEGORIES = frozenset({"Kotlin", "Node", "Go", "Rust", "TypeScript"})
OUT_OF_SCOPE_SOURCES = frozenset({"Kubernetes", "Kubernetes CVE"})
_OUT_OF_SCOPE_EOL_RE = re.compile(r"^Kubernetes\b")

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
# news.json fields carried into the `candidates` output, which `check` reads back.
CANDIDATE_FIELDS = ("title", "link", "source", "category", "summary", "published", "collected_at")

TIER_SECURITY = 0
TIER_MAJOR = 1
TIER_OTHER = 2

_QUIZ_RE = re.compile(r"^Quiz:", re.I)
# Latent Space's daily X/Reddit digest and the "This Week in Spring"-style link lists.
# InfoQ's "... News Roundup" carries the substance itself and is deliberately not matched.
_ROUNDUP_RE = re.compile(r"^(?:\[AINews\]|This Week in\b)", re.I)
# Byline Network marks its hands-on product reviews ("[리뷰] PS5 없이 PS5 게임을 즐기는
# 방법"); they never clear the Korea bar. Its other tags, such as [단독], are news.
REVIEW_FEEDS = frozenset({"Byline Network"})
_REVIEW_RE = re.compile(r"^\[리뷰\]")
_SECURITY_WORDS_RE = re.compile(r"\b(?:CVE|security|vulnerabilit(?:y|ies))\b", re.I)
_CVE_RE = re.compile(r"\bCVE-\d{4}-\d+", re.I)
# What makes a release a security release: a CVE named or counted ("with bug & CVE fixes",
# Spring AMQP 4.2.1) or a GitHub advisory id. "security" alone is not enough here: "Python
# security relock: lock files only" (LlamaIndex) fixes nothing.
_FIX_WORDS_RE = re.compile(r"\bCVEs?\b|\bGHSA-", re.I)
# Spring's title convention, "cve-2026-59330 - HIGH - ...", as fetch_news.py reads it.
_SPRING_SEVERITY_RE = re.compile(r"\s-\s(CRITICAL|HIGH|MEDIUM|LOW)\s-\s")
_SECURITY_RELEASE_RE = re.compile(r"\bsecurity releases?\b", re.I)
_NODE_RELEASE_RE = re.compile(r"^Node\.js v?\d+\.\d+\.\d+")
LINE_RELEASE_TITLES = {
    "Node.js Blog": _NODE_RELEASE_RE,
    "Go Releases": re.compile(r"^\[release-branch\.go\d+\.\d+\] go\d+\.\d+"),
    "Spring Boot": re.compile(r"^v\d+\.\d+\.\d+$"),
    "Spring Framework": re.compile(r"^v\d+\.\d+\.\d+$"),
    "MySQL": re.compile(r"^mysql-\d+\.\d+\.\d+$"),
    "MongoDB": re.compile(r"^r\d+\.\d+\.\d+$"),
    "Redis": re.compile(r"^\d+\.\d+\.\d+$"),
    "ClickHouse": re.compile(r"^v\d+\.\d+\.\d+\.\d+-(?:stable|lts)$"),
    "Kafka": re.compile(r"^\d+\.\d+\.\d+$"),
    "Kubernetes": re.compile(r"^Kubernetes v\d+\.\d+\.\d+$"),
}
# Go spells its prereleases into the tag, "[release-branch.go1.28] go1.28rc1", where the
# version token below cannot see them (its lookbehind rejects the "go" prefix).
_GO_PRERELEASE_RE = re.compile(r"^\[release-branch\.go\d+\.\d+\] go\d+\.\d+(?:rc|beta)\d+\b")
# ... and its feature release, "go1.28.0" (or "go1.28" before Go 1.21).
_GO_GA_RE = re.compile(r"^\[release-branch\.go\d+\.\d+\] go\d+\.\d+(?:\.0)?$")
# A JDK feature release, which carries no dotted version: "JDK 28 Is Now Generally
# Available", "Java 29 GA".
_JAVA_GA_RE = re.compile(
    r"^(?:Oracle\s+)?(?:Open)?(?:JDK|Java(?:\s+SE)?)\s+\d+\b.*\b(?:general(?:ly)?\s+availab\w*|GA|released"
    r"|is\s+(?:now\s+)?(?:here|out|available))\b", re.I)
# A release line's lifecycle: LTS and end of life or support. Node marks every release of
# an LTS line "(LTS)", so that marker is removed before matching (its transition is
# `lts_transition`); a roundup that mentions an LTS is still a roundup.
_LIFECYCLE_RE = re.compile(
    r"\b(?:LTS|long[-\s]term\s+(?:security\s+)?support|end[-\s]of[-\s](?:life|support|updates)|EOL"
    r"|reach(?:es|ed)?\s+(?:its\s+)?end|support\s+ends?|ends?\s+support|no\s+longer\s+(?:be\s+)?supported)\b",
    re.I)
_NODE_LINE_MARK_RE = re.compile(r"\((?:LTS|Current|Alpha)\)")
_ROUNDUP_WORD_RE = re.compile(r"\broundup\b", re.I)
_NODE_LINE_RE = re.compile(r"^Node\.js v?(\d+)\.\d+\.\d+ \((LTS|Current)\)")
# Databases that spell a release their own way. MongoDB tags "r8.2.3" (the version token
# rejects the "r"); ClickHouse tags "v25.12.1.649-stable", whose month's first build (.1)
# is its feature GA and whose testing and prestable channels are prereleases; PostgreSQL
# announces a major as "PostgreSQL 19 Released!" with no dot, and its minor updates
# ("PostgreSQL 18.2, 17.8 … Released!") are its patch releases.
_MONGODB_TAG_RE = re.compile(r"^r(?P<major>\d+)\.(?P<minor>\d+)\.(?P<patch>\d+)(?P<pre>-\S+)?$")
_CLICKHOUSE_TAG_RE = re.compile(r"^v(?P<major>\d+)\.(?P<minor>\d+)\.(?P<patch>\d+)\.\d+-(?P<channel>\w+)$")
_PG_GA_RE = re.compile(r"^PostgreSQL \d+ (?:is )?Released", re.I)
_PG_PRERELEASE_RE = re.compile(r"^PostgreSQL \d+ (?:Beta|RC)\s*\d", re.I)
_PG_UPDATE_RE = re.compile(r"^PostgreSQL \d+\.\d+\b.*Released", re.I)

# A version token: 5.0.0, v2.75.0, 2026.0.0, 1.0. The optional suffix marks a
# prerelease in the spellings the feeds use: -alpha.0, -RC2, .CR1, .Beta4, " alpha 2",
# -M3, and PEP 440's 0.3a0 / 1.0b2. The lookbehind keeps "go1.27.4" and the tail of
# "27.0.0-alpha.0.1.1" from being read as versions of their own.
_PRERELEASE = r"(?:[.\s-]?(?:alpha|beta|rc|cr|nightly|canary)(?![a-z])(?:[.\s]?\d+)?|-m\d+|[ab]\d+)"
_VERSION_RE = re.compile(
    rf"(?<![\w.])v?(?P<major>\d+)\.(?P<minor>\d+)(?:\.(?P<patch>\d+))?(?:\.\d+)?(?P<pre>{_PRERELEASE})?",
    re.I,
)
# What may follow the version in a title that only announces a release.
_RELEASE_WORDS = frozenset(
    "and ga available now released release is are out has been reaches general availability final".split()
)
_MAX_NAME_WORDS = 4
# Article forms whose short name passes for a project's: Python's "What's New in Python
# 3.15" docs page and Simon Willison's "Quoting ..." posts (#25).
_ARTICLE_PREFIX_RE = re.compile(r"^(?:quoting|what['’]s new in)\b", re.I)


def _versions(title: str) -> list[re.Match[str]]:
    return list(_VERSION_RE.finditer(title))


def _release_shaped(title: str) -> bool:
    """True for a title that announces a release and says nothing else.

    "Spring Cloud 2026.0.0 (aka Paddington) Has Been Released" is one; "Kodee's Kotlin
    Roundup: ..., Kotlin 2.5.0-Beta2, ..." and "DuckDB 2.0 vs Polars 2.0 ..." are
    articles that mention a version.
    """
    title = re.sub(r"\([^)]*\)", " ", title)
    first = _VERSION_RE.search(title)
    if first is None:
        return False
    name = title[: first.start()]
    if ":" in name or len(name.split()) > _MAX_NAME_WORDS or _ARTICLE_PREFIX_RE.match(name.strip()):
        return False
    rest = _VERSION_RE.sub(" ", title[first.start():]).lower()
    # Any letters, not only Latin: "하이퍼클로바X 2.0 공개" from Byline Network is news.
    return all(w in _RELEASE_WORDS or w.isdigit() for w in re.findall(r"[^\W\d_]+|\d+", rest))


def _is_release(item: dict) -> bool:
    return item.get("source") in PATCH_BUMP_FEEDS or _release_shaped(item.get("title", ""))


def _db_release(item: dict) -> str | None:
    """For the databases that spell a release their own way: "ga", "patch", "pre", "cluster"
    (a MySQL Cluster tag, the same release for another product), or None (not a release)."""
    source, title = item.get("source"), item.get("title", "")
    if source == "MongoDB":
        m = _MONGODB_TAG_RE.match(title)
        if not m:
            return None
        return "pre" if m["pre"] else "ga" if int(m["patch"]) == 0 else "patch"
    if source == "ClickHouse":
        m = _CLICKHOUSE_TAG_RE.match(title)
        if not m:
            return None
        if m["channel"].lower() not in ("stable", "lts"):
            return "pre"
        return "ga" if int(m["patch"]) == 1 else "patch"
    if source == "PostgreSQL":
        if _PG_PRERELEASE_RE.match(title):
            return "pre"
        if _PG_GA_RE.match(title):
            return "ga"
        return "patch" if _PG_UPDATE_RE.match(title) else None
    if source == "MySQL" and title.startswith("mysql-cluster"):
        return "cluster"
    return None


def _fixes_cve(item: dict) -> bool:
    """A final release that fixes a CVE: its title or summary names one, or the feed entry
    or a Spring advisory of the same day gave it `cves`. Any severity: the release is the
    version to upgrade to, even when each advisory alone stays in the security panel."""
    title = item.get("title", "")
    db = _db_release(item)
    if db in ("pre", "cluster"):
        return False
    if db is None and not _is_release(item):
        return False
    versions = _versions(title)
    if db is None and versions and all(v["pre"] for v in versions):
        return False
    return bool(item.get("cves") or item.get("advisories")) or bool(_FIX_WORDS_RE.search(f"{title} {item.get('summary', '')}"))


def _new_line(item: dict) -> bool:
    """Tier 1: a change of release line.

    Everywhere a major release (x.0, x.0.0). From FEATURE_RELEASE_FEEDS also a feature
    GA (x.y.0, x.y), except from the Node.js Blog, whose x.y.0 is a routine minor; a JDK GA;
    Go's go1.N.0 tag; a Node line's first LTS release; and an LTS or end-of-life notice.
    The seven library feeds are not among them: their minors are out.
    """
    title = item.get("title", "")
    if _is_release(item) and any(
        not v["pre"] and int(v["minor"]) == 0 and int(v["patch"] or 0) == 0 for v in _versions(title)
    ):
        return True
    source = item.get("source")
    if source not in FEATURE_RELEASE_FEEDS:
        return False
    starts = FEATURE_RELEASE_FEEDS[source]
    if starts is not None and not starts.match(title):
        return False
    if item.get("lts_transition") or _db_release(item) == "ga":
        return True
    if source not in NOT_DOTTED_GA and _is_release(item):
        versions = _versions(title)
        if versions and not versions[0]["pre"] and int(versions[0]["patch"] or 0) == 0:
            return True
    if source == "Go Releases" and _GO_GA_RE.match(title):
        return True
    if _JAVA_GA_RE.match(title):
        return True
    return not _ROUNDUP_WORD_RE.search(title) and bool(_LIFECYCLE_RE.search(_NODE_LINE_MARK_RE.sub(" ", title)))


def _node_security_release(item: dict, node_security_advisories: Collection[datetime]) -> bool:
    """A final Node.js release published within NODE_ADVISORY_WINDOW of a security advisory."""
    title = item.get("title", "")
    published = item.get("published")
    if not (node_security_advisories and published and item.get("source") == "Node.js Blog"
            and _NODE_RELEASE_RE.match(title)):
        return False
    if any(v["pre"] for v in _versions(title)):
        return False
    released = _parse_time(published)
    return any(abs(released - a) <= NODE_ADVISORY_WINDOW for a in node_security_advisories)


def _advisory_severity(item: dict) -> str | None:
    """Severity of a Spring Security advisory: its `severity` field, else the one in its title.

    The field is what the security panel said when the candidates were saved. None for an
    advisory rated in neither place, and for every other source.
    """
    if item.get("source") != "Spring Security":
        return None
    if item.get("severity"):
        return item["severity"]
    in_title = _SPRING_SEVERITY_RE.search(item.get("title", ""))
    return in_title[1] if in_title else None


def exclude_reason(item: dict, node_security_advisories: Collection[datetime] = ()) -> str | None:
    """Why a news.json item can never be a highlight, or None if it may be.

    The rule reasons below come first, so a Node point release still reads `node_point`;
    an item that passes them all and lies outside the digest's scope reads `out_of_scope`.
    """
    return _rule_reason(item, node_security_advisories) or _scope_reason(item)


def _scope_reason(item: dict) -> str | None:
    """`out_of_scope` for what the site collects but the digest never carries (CLAUDE.md,
    Digest scope): the categories of stacks the reader does not run, and Kubernetes."""
    if item.get("category") in OUT_OF_SCOPE_CATEGORIES or item.get("source") in OUT_OF_SCOPE_SOURCES:
        return "out_of_scope"
    if item.get("source") == "endoflife.date" and _OUT_OF_SCOPE_EOL_RE.match(item.get("title", "")):
        return "out_of_scope"
    return None


def _rule_reason(item: dict, node_security_advisories: Collection[datetime] = ()) -> str | None:
    """The exclusions by rule: quizzes, roundups, reviews, patch bumps, prereleases,
    Node point releases and Spring advisories rated MEDIUM or LOW.

    A Spring Security item may carry the security panel's `severity`, as `candidates` saves
    it; without one it is judged by the severity in its title.
    """
    title = item.get("title", "").strip()
    if _QUIZ_RE.match(title):
        return "quiz"
    if _ROUNDUP_RE.match(title):
        return "roundup"
    if item.get("source") in REVIEW_FEEDS and _REVIEW_RE.match(title):
        return "review"
    severity = _advisory_severity(item)
    if severity in PANEL_ONLY_SEVERITIES:
        return f"severity_{severity.lower()}"
    if item.get("source") == "Go Releases" and _GO_PRERELEASE_RE.match(title):
        return "prerelease"
    db = _db_release(item)
    if db == "pre":
        return "prerelease"
    if db == "cluster":
        return "mysql_cluster"
    if db == "patch" and item.get("source") in PATCH_BUMP_FEEDS:
        if not (_SECURITY_WORDS_RE.search(f"{title} {item.get('summary', '')}") or item.get("cves") or item.get("advisories")):
            return "patch_bump"
    if db is not None:
        return None
    if not _is_release(item):
        return None
    versions = _versions(title)
    if not versions:
        return None
    # "Hibernate Reactive 5.1.0.CR3 and 5.0.0.Final released" ships a final, so it stays.
    if all(v["pre"] for v in versions):
        return "prerelease"
    first = versions[0]
    patch = int(first["patch"] or 0)
    if item.get("source") == "Node.js Blog" and _NODE_RELEASE_RE.match(title) and patch >= 1:
        if not (_node_security_release(item, node_security_advisories) or item.get("cves")):
            return "node_point"
    if item.get("source") in PATCH_BUMP_FEEDS and not first["pre"] and patch >= 1:
        if not (_SECURITY_WORDS_RE.search(f"{title} {item.get('summary', '')}") or item.get("cves") or item.get("advisories")):
            return "patch_bump"
    return None


def same_release(a: dict, b: dict) -> bool:
    """True when two different items are the same release shipped on two lines."""
    if a["link"] == b["link"] or a.get("source") != b.get("source"):
        return False
    title_re = LINE_RELEASE_TITLES.get(a.get("source"))
    if title_re is None or not (a.get("published") and b.get("published")):
        return False
    if not (title_re.match(a.get("title", "")) and title_re.match(b.get("title", ""))):
        return False
    return abs(_parse_time(a["published"]) - _parse_time(b["published"])) <= RELEASE_LINE_WINDOW


def tier(item: dict, node_security_advisories: Collection[datetime] = ()) -> int:
    """Priority band inside a category: 0 security advisory or a release that fixes a CVE,
    1 a change of release line (_new_line), 2 the rest."""
    title = item.get("title", "")
    if (item.get("source") in SECURITY_FEEDS or _CVE_RE.search(title) or _SECURITY_RELEASE_RE.search(title)
            or _node_security_release(item, node_security_advisories) or _fixes_cve(item)):
        return TIER_SECURITY
    if _new_line(item):
        return TIER_MAJOR
    return TIER_OTHER


def _parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _window_bound(value: str) -> datetime:
    """--since/--until: an ISO time with an offset, since the data's times all carry one."""
    try:
        parsed = _parse_time(value)
    except ValueError as e:
        raise argparse.ArgumentTypeError(str(e)) from None
    if parsed.tzinfo is None:
        raise argparse.ArgumentTypeError(f"{value!r} has no UTC offset, e.g. 2026-11-27T00:06:00Z")
    return parsed


def select_candidates(items: Iterable[dict], updated: datetime, known_links: set[str],
                      since: datetime | None = None, until: datetime | None = None) -> list[dict]:
    """News items that are up for review in the window (since, until].

    STEP 2 of the routine: collected after the last digest, with a published date, not
    part of a back catalogue, published within LATE_POST_LIMIT of the last digest, and not
    carried by any earlier digest. A back catalogue is BACK_CATALOGUE_BURST or more items
    published over PUBLISHED_WINDOW before the last digest that one feed brought in one
    collection run. Security advisories skip the date rules (they arrive days late and
    still matter). `updated` is that last digest's
    time. A backfill cuts the days by collection time alone, so `since` and `until` move
    the window while the 7-day line stays anchored to `updated`.
    """
    items = list(items)
    since = since or updated
    oldest = updated - PUBLISHED_WINDOW

    def late(it: dict) -> bool:
        return bool(it.get("published")) and _parse_time(it["published"]) <= oldest

    # Keyed by source name: feeds sharing one (the Hacker News queries) also share a run.
    late_per_run = Counter((it.get("source"), it.get("collected_at")) for it in items if late(it))
    out = []
    for it in items:
        collected = _parse_time(it["collected_at"])
        if collected <= since or (until is not None and collected > until):
            continue
        if it["link"] in known_links:
            continue
        advisory = it.get("source") in SECURITY_FEEDS or "CVE" in it.get("title", "")
        if not advisory:
            published = it.get("published")
            if not published or _parse_time(published) <= updated - LATE_POST_LIMIT:
                continue
            if late(it) and late_per_run[it.get("source"), it.get("collected_at")] >= BACK_CATALOGUE_BURST:
                continue
        out.append(it)
    return out


def check(highlights: list[dict], candidates: list[dict],
          skipped: Mapping[str, str] | None = None,
          node_security_advisories: Collection[datetime] = (),
          feed_links: Collection[str] = (),
          carried_links: Collection[str] = ()) -> list[str]:
    """Rule violations in one day's highlights; an empty list means the day passes.

    `candidates` are that day's news.json items. A highlight is judged through its
    candidate (matched by link), because the digest's own summary is the Korean one
    the model wrote, not the feed text the rules read, and because the candidate keeps
    the `severity` an advisory was judged by. `skipped` maps the link of a
    candidate the routine left out on purpose to one of SKIP_REASONS; it drops out of
    the tier-order check. `node_security_advisories` are those the candidates were judged
    with. `feed_links` are every news.json link: a highlight outside the candidates is a
    violation when it is a feed item from another window, and allowed when it is another
    source for the same story, which CLAUDE.md tells the routine to take. `carried_links`
    are every other day's highlights: no link may appear twice, whatever its source.
    A highlight that is a candidate keeps the candidate's category; one from a source
    outside news.json has no candidate to compare with, and its category is left to the
    routine.
    """
    skipped = skipped or {}
    by_link = {c["link"]: c for c in candidates}
    violations: list[str] = []

    if len(highlights) > MAX_HIGHLIGHTS:
        violations.append(f"{len(highlights)} highlights, over the cap of {MAX_HIGHLIGHTS}")
    per_category = Counter(h["category"] for h in highlights)
    for category, count in per_category.items():
        if count > MAX_PER_CATEGORY:
            violations.append(f"{category}: {count} highlights, over the cap of {MAX_PER_CATEGORY}")

    for h in highlights:
        if h["link"] in carried_links:
            violations.append(f"{h['link']}: already carried by another day — {h['title']}")
            continue
        if h["link"] not in by_link and h["link"] in feed_links:
            violations.append(f"{h['link']}: a feed item outside this window's candidates — {h['title']}")
            continue
        candidate = by_link.get(h["link"])
        if candidate and h["category"] != candidate["category"]:
            violations.append(f"{h['link']}: filed under {h['category']}, but its feed's category is "
                              f"{candidate['category']} — {h['title']}")
        reason = exclude_reason(by_link.get(h["link"], h), node_security_advisories)
        if reason:
            violations.append(f"{h['link']}: excluded item ({reason}) — {h['title']}")

    judged = [by_link.get(h["link"], h) for h in highlights]
    reported: set[str] = set()
    for i, a in enumerate(judged):
        lines = [a] + [b for b in judged[i + 1:] if same_release(a, b)]
        if len(lines) > 1 and a["link"] not in reported:
            reported.update(x["link"] for x in lines)
            violations.append(
                f"{a.get('source')}: {len(lines)} highlights are one release across lines — "
                + ", ".join(x["title"] for x in lines)
                + "; carry one and cover the other lines in its detail"
            )

    # Tier order binds a category whose eligible candidates outnumber its cap, whether
    # the day filled the category or stopped short of it (the total cap can do that).
    picked = {h["link"] for h in highlights}
    for category in per_category:
        eligible = [
            c for c in candidates
            if c.get("category") == category and exclude_reason(c, node_security_advisories) is None
            and c["link"] not in skipped
        ]
        if len(eligible) <= MAX_PER_CATEGORY:
            continue
        lowest = max(
            tier(by_link.get(h["link"], h), node_security_advisories)
            for h in highlights if h["category"] == category
        )
        # Carrying one line of a release covers its other lines: they are not left out.
        carried = [c for c in eligible if c["link"] in picked]
        left_out: list[tuple[int, dict]] = []
        for c in eligible:
            if c["link"] in picked or any(same_release(c, p) for p in carried):
                continue
            c_tier = tier(c, node_security_advisories)
            if c_tier < lowest:
                left_out.append((c_tier, c))
        if left_out:
            best_tier, best = min(left_out, key=lambda pair: pair[0])
            violations.append(
                f"{category}: took a tier-{lowest} item while {len(left_out)} higher-tier "
                f"candidate(s) were left out, e.g. tier-{best_tier} {best['link']} — {best['title']}"
            )
    return violations


def headline_violations(highlights: list[dict]) -> list[str]:
    """Highlights whose `headline` is missing or longer than HEADLINE_MAX characters."""
    out = []
    for h in highlights:
        headline = (h.get("headline") or "").strip()
        if not headline:
            out.append(f"{h['link']}: no headline — {h['title']}")
        elif len(headline) > HEADLINE_MAX:
            out.append(f"{h['link']}: headline is {len(headline)} characters, "
                       f"over {HEADLINE_MAX} — {headline}")
    return out


def _load(name: str) -> dict:
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def node_security_advisories(security: dict) -> list[datetime]:
    """Times of Node's "Security Releases" advisories in data/security.json."""
    return sorted({
        _parse_time(a["published"])
        for a in security["items"]
        if a.get("source") == "Node.js Security" and a.get("published")
        and _SECURITY_RELEASE_RE.search(a.get("title", ""))
    })


def spring_severities(security: dict) -> dict[str, str]:
    """Current severity of each rated Spring Security advisory in data/security.json, by link."""
    return {
        a["link"]: a["severity"]
        for a in security["items"]
        if a.get("source") == "Spring Security" and a.get("severity")
    }


def spring_advisories(security: dict) -> list[dict]:
    """Spring Security advisories in data/security.json with a date, every severity."""
    return [a for a in security["items"] if a.get("source") == "Spring Security" and a.get("published")]


def _spring_project(item: dict) -> str | None:
    """The Spring project a release is of: the tag feed's name, or the Spring Blog title's
    words before its version ("Spring Boot 4.2.1 available now" -> "Spring Boot")."""
    if item.get("source") in SPRING_TAG_FEEDS:
        return item["source"]
    if item.get("source") != "Spring Blog" or not _release_shaped(item.get("title", "")):
        return None
    first = _VERSION_RE.search(item["title"])
    name = item["title"][: first.start()].strip() if first else ""
    return name if name.lower().startswith("spring ") else None


def spring_fixes(item: dict, advisories: Iterable[dict]) -> list[str]:
    """CVE ids of the Spring advisories a Spring release fixes: those that name its project
    and are published within SPRING_ADVISORY_WINDOW of it."""
    project = _spring_project(item)
    if not project or not item.get("published"):
        return []
    released = _parse_time(item["published"])
    ids: set[str] = set()
    for a in advisories:
        if project.lower() in a.get("title", "").lower() and abs(_parse_time(a["published"]) - released) <= SPRING_ADVISORY_WINDOW:
            ids.update(i.upper() for i in a.get("ids") or _CVE_RE.findall(a.get("title", "")))
    return sorted(ids)


def oracle_cpu_fixes(item: dict, security_items: Iterable[dict]) -> list[str]:
    """Links of the Oracle Critical Patch Update advisories a MySQL tag ships: MySQL's
    security fixes go out with Oracle's quarterly CPU, on its day, and the tag names none."""
    if item.get("source") != "MySQL" or not item.get("published") or _db_release(item) == "cluster":
        return []
    released = _parse_time(item["published"])
    return sorted(
        a["link"] for a in security_items
        if a.get("source") == "Oracle" and a.get("published") and "patch update" in a.get("title", "").lower()
        and abs(_parse_time(a["published"]) - released) <= SPRING_ADVISORY_WINDOW
    )


def lts_transitions(items: Iterable[dict]) -> set[str]:
    """Links of Node releases that open a line's LTS: the line's first "(LTS)" release in
    news.json after a "(Current)" one."""
    lines: dict[str, list[tuple[str, str, str]]] = {}
    for it in items:
        m = _NODE_LINE_RE.match(it.get("title", "")) if it.get("source") == "Node.js Blog" else None
        if m and it.get("published"):
            lines.setdefault(m[1], []).append((it["published"], m[2], it["link"]))
    out = set()
    for releases in lines.values():
        releases.sort(key=lambda r: _parse_time(r[0]))
        for prev, cur in zip(releases, releases[1:]):
            if prev[1] == "Current" and cur[1] == "LTS":
                out.add(cur[2])
                break
    return out


def window_start(digest: dict) -> datetime:
    """Where the next window starts: the digest's `cutoff`, the newest collected_at in the
    news.json it was chosen from. A digest written before that field (#19) has only `updated`."""
    return _parse_time(digest.get("cutoff") or digest["updated"])


def window_cutoff(items: Iterable[dict], since: datetime, until: datetime | None = None) -> datetime:
    """The `cutoff` a digest chosen from this window records: the newest collected_at at or
    before `until`, never earlier than `since`. Cutting the next window here rather than at
    `updated` keeps an item collected while the routine was still running, which would
    otherwise fall before the next window and never be reviewed."""
    collected = (_parse_time(it["collected_at"]) for it in items)
    return max([since, *(c for c in collected if until is None or c <= until)])


def _known_links(digest: dict, archive: dict) -> set[str]:
    days = [digest, *archive["digests"]]
    return {h["link"] for day in days for h in day.get("highlights", [])}


def cmd_candidates(args: argparse.Namespace) -> int:
    digest = _load("digest.json")
    updated = _parse_time(digest["updated"])
    since = args.since or window_start(digest)
    items = _load("news.json")["items"]
    window = select_candidates(items, updated, _known_links(digest, _load("archive.json")),
                               since, args.until)
    security = _load("security.json")
    advisories = node_security_advisories(security)
    severities = spring_severities(security)
    spring = spring_advisories(security)
    lts = lts_transitions(items)
    by_category: dict[str, list[dict]] = {}
    excluded = []
    for it in window:
        entry = {k: it.get(k) for k in CANDIDATE_FIELDS}
        cves = sorted({*(it.get("cves") or []), *spring_fixes(it, spring)})
        if cves:
            entry["cves"] = cves
        if it["link"] in lts:
            entry["lts_transition"] = True
        cpu = oracle_cpu_fixes(it, security["items"])
        if cpu:
            entry["advisories"] = cpu
        severity = _advisory_severity({**it, "severity": severities.get(it["link"])})
        if severity:
            entry["severity"] = severity
        reason = exclude_reason(entry, advisories)
        if reason:
            excluded.append({**entry, "reason": reason})
        else:
            by_category.setdefault(it["category"], []).append({**entry, "tier": tier(entry, advisories)})
    for entries in by_category.values():
        entries.sort(key=lambda e: e["tier"])
        for e in entries:
            lines = [o["link"] for o in entries if same_release(e, o)]
            if lines:
                e["same_release"] = lines
    out = {
        "since": since.isoformat(),
        "until": args.until.isoformat() if args.until else None,
        "cutoff": window_cutoff(items, since, args.until).isoformat(),
        "count": len(window),
        "eligible": len(window) - len(excluded),
        "node_security_advisories": [a.isoformat() for a in advisories],
        "by_category": dict(sorted(by_category.items())),
        "excluded": excluded,
    }
    json.dump(out, sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    saved = json.loads(Path(args.candidates).read_text(encoding="utf-8"))
    candidates = [c for entries in saved["by_category"].values() for c in entries]
    candidates += saved["excluded"]
    digest, archive = _load("digest.json"), _load("archive.json")
    if args.date:
        days = [d for d in archive["digests"] if d["date"] == args.date]
        if not days:
            print(f"no archive.json day {args.date}", file=sys.stderr)
            return 2
        highlights = days[0]["highlights"]
        others = [digest, *(d for d in archive["digests"] if d["date"] != args.date)]
    else:
        highlights = digest["highlights"]
        others = archive["digests"]
    carried_links = {h["link"] for day in others for h in day.get("highlights", [])}
    if "node_security_advisories" not in saved:
        print(f"{args.candidates} has no node_security_advisories; run `candidates` again",
              file=sys.stderr)
        return 2
    advisories = [_parse_time(a) for a in saved["node_security_advisories"]]
    feed_links = {it["link"] for it in _load("news.json")["items"]}
    violations = check(highlights, candidates, dict(args.skip or []), advisories, feed_links,
                       carried_links)
    day = args.date or _parse_time(digest["updated"]).astimezone(KST).date().isoformat()
    if day >= HEADLINE_SINCE:
        violations += headline_violations(highlights)
    for v in violations:
        print(v)
    if violations:
        return 1
    print(f"ok: {len(highlights)} highlights")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Deterministic half of the digest selection.")
    sub = parser.add_subparsers(dest="command", required=True)
    cand = sub.add_parser("candidates", help="list the window's candidates by category and tier")
    cand.add_argument("--since", type=_window_bound,
                      help="window start for a backfill day, default: data/digest.json cutoff "
                           "(updated, for a digest without one)")
    cand.add_argument("--until", type=_window_bound, help="window end for a backfill day")
    cand.set_defaults(func=cmd_candidates)
    chk = sub.add_parser("check", help="check a day's highlights against its saved candidates")
    chk.add_argument("--candidates", required=True, help="the `candidates` output for that window")
    chk.add_argument("--date", help="check this archive.json day instead of data/digest.json")
    chk.add_argument("--skip", nargs=2, action="append", metavar=("URL", "REASON"),
                     help=f"a higher-tier candidate left out on purpose; REASON is one of {SKIP_REASONS}")
    chk.set_defaults(func=cmd_check)
    args = parser.parse_args(argv)
    for _, reason in getattr(args, "skip", None) or []:
        if reason not in SKIP_REASONS:
            parser.error(f"--skip reason must be one of {SKIP_REASONS}, not {reason!r}")
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
