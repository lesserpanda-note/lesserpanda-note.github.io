#!/usr/bin/env python3
"""Unit tests for entry_cves() and eol_items() in fetch_news.py.

entry_cves(): the CVE ids of a whole feed entry.

Run: python scripts/test_entry_cves.py   (plain asserts, no pytest dependency)

The stored summary stops at SUMMARY_CHARS, and a release post lists its CVEs further down,
so select_digest.py reads them from the item's `cves`. The entry below follows the Spring
Blog feed's shape (an RSS item with content:encoded), with Spring Boot 4.2.1's text as on
its page on 2026-12-22.

eol_items(): the cycles of an endoflife.date product whose end of life falls within
EOL_WINDOW_DAYS. The fixture follows the API's documented shape
(https://endoflife.date/api/<product>.json); the API was not reachable from where this
was written, so the first Actions run is its live check.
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
    for label, entry, expected in cases[:2]:
        got = _fetch_news.entry_cves(entry)
        if got != expected:
            failed += 1
            print(f"FAIL  entry_cves: {label} -> {got!r}, expected {expected!r}")
    from datetime import datetime, timezone
    today = datetime(2026, 6, 10, tzinfo=timezone.utc)
    cycles = [
        {"cycle": "4.1", "eol": "2027-06-30", "latest": "4.1.3"},
        {"cycle": "3.5", "eol": "2026-06-30", "latest": "3.5.9", "lts": False},  # in 20 days
        {"cycle": "3.4", "eol": "2026-06-10", "latest": "3.4.12"},  # today
        {"cycle": "3.3", "eol": "2026-06-09"},  # yesterday: past the window
        {"cycle": "3.2", "eol": True},  # ended, no date
        {"cycle": "2.7", "eol": "2026-07-11"},  # 31 days out
    ]
    got = [i["title"] for i in _fetch_news.eol_items("spring-boot", "Spring Boot", "Spring", cycles, today, "c")]
    expected = ["Spring Boot 3.5 reaches end of life on 2026-06-30", "Spring Boot 3.4 reaches end of life on 2026-06-10"]
    cases.append(("eol_items", None, None))
    if got != expected:
        failed += 1
        print(f"FAIL  eol_items -> {got!r}, expected {expected!r}")
    lts = _fetch_news.eol_items("nodejs", "Node.js", "Node", [{"cycle": "22", "eol": "2026-06-20", "lts": "2024-10-29"}],
                                today, "c")
    cases.append(("eol_items lts", None, None))
    if [(i["title"], i["link"], i["category"], i["source"]) for i in lts] != [
            ("Node.js 22 LTS reaches end of life on 2026-06-20", "https://endoflife.date/nodejs#22", "Node", "endoflife.date")]:
        failed += 1
        print(f"FAIL  eol_items lts -> {lts!r}")
    if _fetch_news.eol_items("x", "X", "Infra", {"message": "Product not found"}, today, "c") != []:
        failed += 1
        print("FAIL  eol_items: a non-list answer gives items")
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
