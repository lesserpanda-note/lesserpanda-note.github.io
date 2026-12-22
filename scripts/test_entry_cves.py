#!/usr/bin/env python3
"""Unit tests for entry_cves() in fetch_news.py: the CVE ids of a whole feed entry.

Run: python scripts/test_entry_cves.py   (plain asserts, no pytest dependency)

The stored summary stops at SUMMARY_CHARS, and a release post lists its CVEs further down,
so select_digest.py reads them from the item's `cves`. The entry below follows the Spring
Blog feed's shape (an RSS item with content:encoded), with Spring Boot 4.2.1's text as on
its page on 2026-12-22.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("fetch_news", Path(__file__).with_name("fetch_news.py"))
_fetch_news = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_fetch_news)

FEED = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss xmlns:content="http://purl.org/rss/1.0/modules/content/" version="2.0"><channel><title>Spring</title>
<item><title>Spring Boot 4.2.1 available now</title>
<link>https://spring.io/blog/2026/12/17/spring-boot-4-2-1-available-now</link>
<pubDate>Thu, 17 Dec 2026 00:00:00 GMT</pubDate>
<content:encoded>&lt;p&gt;On behalf of the team and everyone who has contributed, I'm happy to announce that
Spring Boot 4.2.1 has been released and is now available from Maven Central. This release includes 78 bug
fixes, documentation improvements, and dependency upgrades.&lt;/p&gt;&lt;h2&gt;CVE reports&lt;/h2&gt;
&lt;p&gt;This release addresses the following CVEs: &lt;a href="https://spring.io/security/cve-2026-59463"&gt;cve-2026-59463&lt;/a&gt;,
CVE-2026-59464, CVE-2026-59465, CVE-2026-59466 and CVE-2026-59464 again.&lt;/p&gt;</content:encoded></item>
<item><title>A Bootiful Podcast</title><link>https://spring.io/blog/podcast</link>
<pubDate>Thu, 17 Dec 2026 00:00:00 GMT</pubDate><description>No advisories here.</description></item>
</channel></rss>"""


def main() -> int:
    entries = _fetch_news.feedparser.parse(FEED).entries
    cases = [
        ("the ids past the summary's cut, upper-cased and once each", entries[0],
         ["CVE-2026-59463", "CVE-2026-59464", "CVE-2026-59465", "CVE-2026-59466"]),
        ("an entry that names none", entries[1], []),
    ]
    failed = 0
    for label, entry, expected in cases:
        got = _fetch_news.entry_cves(entry)
        if got != expected:
            failed += 1
            print(f"FAIL  entry_cves: {label} -> {got!r}, expected {expected!r}")
    summary = _fetch_news.clean_text(entries[0].get("summary", ""))
    if "CVE" in summary:
        failed += 1
        print(f"FAIL  the case no longer shows the cut: the stored summary keeps a CVE — {summary}")
    if failed:
        print(f"\n{failed}/{len(cases) + 1} FAILED")
        return 1
    print(f"all {len(cases) + 1} entry_cves cases passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
