#!/usr/bin/env python3
"""Unit tests for the digest mail in build_digest_mail.py.

Run: python scripts/test_build_digest_mail.py   (plain asserts, no pytest dependency)

The highlights are synthetic but shaped like data/digest.json: the mail only reads
category, title, link, summary and the optional headline.
"""
from __future__ import annotations

import importlib.util
import re
from pathlib import Path

_spec = importlib.util.spec_from_file_location("build_digest_mail", Path(__file__).with_name("build_digest_mail.py"))
_mail = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mail)
build = _mail.build
one_line = _mail.one_line
date_label = _mail.date_label


def hl(category: str, title: str, summary: str = "요약입니다. 둘째 문장입니다.", headline: str = "") -> dict:
    h = {"category": category, "title": title, "link": f"https://example.test/{title}", "summary": summary}
    if headline:
        h["headline"] = headline
    return h


DIGEST = {
    "updated": "2026-12-10T03:29:20Z",  # 12:29 KST, Thursday
    "summary": "",
    "highlights": [
        hl("Agents", "Claude Tag GA", headline="Claude Tag, Slack에서 정식 출시"),
        hl("Node", "Node.js v26.15.0 (Current)", summary="Node.js 26.15.0이 나왔습니다. 보안 수정입니다."),
        hl("Spring", "ModelGraphAgent <beta> & more"),
        hl("AI", "Report check"),
        hl("Korea", "중소 금융사 60억원 해킹", headline="중소 금융사 해킹으로 60억원 피해"),
        hl("DataScience", "Survival analysis in practice"),
    ],
}


STATUS = {
    "result": "updated", "candidates": 43, "picked": 6,
    "unreadable": [
        {"link": "https://medium.com/daangn/a?source=rss", "title": "a", "reason": "403"},
        {"link": "https://medium.com/daangn/b", "title": "b", "reason": "403"},
        {"link": "https://www.postgresql.org/about/news/x/", "title": "c", "reason": "host not allowed"},
    ],
}


def cases() -> list[tuple[str, bool]]:
    all_cats = build(DIGEST)
    counted = build(DIGEST, status=STATUS)
    selection = "후보 43건 중 6건을 골랐습니다. 본문을 읽지 못해 뺀 후보가 3건 있습니다(medium.com 2건, postgresql.org 1건)."
    picked = build(DIGEST, ["AI", "Agents"])
    none = build(DIGEST, ["Rust"])
    empty = _mail.build_empty({
        "checked_at": "2026-12-25T22:08:58Z", "result": "none-qualified", "candidates": 21, "picked": 0,
        "unreadable": [{"link": "https://devnull.land/qwen4-glimmer-dec", "title": "x", "reason": "host not allowed"}]})
    html_all = all_cats["html"]
    return [
        ("date label is KST with weekday", date_label("2026-12-10T03:29:20Z") == "12월 10일 (목)"),
        ("date label crosses midnight into KST", date_label("2026-12-10T16:00:00Z") == "12월 11일 (금)"),
        ("headline wins over summary", one_line(DIGEST["highlights"][0]) == "Claude Tag, Slack에서 정식 출시"),
        ("no headline: summary's first sentence", one_line(DIGEST["highlights"][1]) == "Node.js 26.15.0이 나왔습니다."),
        ("one sentence with no break stays whole", one_line(hl("AI", "x", summary="한 문장입니다.")) == "한 문장입니다."),
        ("all categories by default", all_cats["count"] == 6),
        ("subject carries date and count", all_cats["subject"] == "[lesserpanda-note] 12월 10일 (목) 다이제스트 · 6건"),
        ("categories follow CLAUDE.md order, not digest order",
         html_all.index("● Spring") < html_all.index("● Node") < html_all.index("● AI") < html_all.index("● Agents")),
        ("Korea comes last, after DataScience, in its own color",
         html_all.index("● DataScience") < html_all.index("● Korea") and "color:#d946ef" in html_all),
        ("Korea can be chosen on its own", build(DIGEST, ["Korea"])["count"] == 1),
        ("filter keeps only chosen categories", picked["count"] == 2 and "● Node" not in picked["html"]),
        ("footer counts the left-out highlights", "다른 카테고리 4건" in picked["html"] and "다른 카테고리 4건" in picked["text"]),
        ("footer without others has no count", "다른 카테고리" not in html_all),
        ("nothing in chosen categories: count 0", none["count"] == 0),
        ("titles are HTML-escaped", "ModelGraphAgent &lt;beta&gt; &amp; more" in html_all and "<beta>" not in html_all),
        ("text version keeps the raw title and link",
         "ModelGraphAgent <beta> & more" in all_cats["text"] and "https://example.test/Report check" in all_cats["text"]),
        ("text footer links the site", _mail.SITE_URL in all_cats["text"]),
        # #58 a plain-text mail client links up to the next space, so ")에서" glued to the
        # URL became part of the link
        ("text footer's site URL ends at a line or space",
         all(re.search(re.escape(_mail.SITE_URL) + r"(?:\s|$)", b["text"]) for b in (all_cats, picked))),
        ("headline item also carries its summary",
         "요약입니다. 둘째 문장입니다." in picked["html"] and "요약입니다. 둘째 문장입니다." in picked["text"]),
        ("summary comes after the headline",
         html_all.index("Claude Tag, Slack에서 정식 출시") < html_all.index("요약입니다. 둘째 문장입니다.")),
        ("no headline: the line is the first sentence, the summary line is the rest",
         "Node.js 26.15.0이 나왔습니다.</div>" in html_all and "보안 수정입니다." in html_all
         and "Node.js 26.15.0이 나왔습니다. 보안 수정입니다." not in html_all),
        ("one-sentence summary with no headline is not repeated",
         build({**DIGEST, "highlights": [hl("AI", "x", summary="한 문장입니다.")]})["html"].count("한 문장입니다.") == 1),
        ("summary is HTML-escaped",
         "a &lt;b&gt; 입니다." in build({**DIGEST, "highlights": [hl("AI", "x", summary="a <b> 입니다.", headline="h")]})["html"]),
        ("status adds the candidate count and the unread hosts above the footer",
         selection in counted["html"] and selection in counted["text"]
         and counted["text"].index(selection) < counted["text"].index("자세한 설명은")),
        ("nothing unread: only the counts",
         _mail.selection_line({**STATUS, "unreadable": []}) == "후보 43건 중 6건을 골랐습니다."),
        ("a hand-written entry without a link still counts and never raises",
         _mail.selection_line({**STATUS, "unreadable": ["https://metr.org/blog/x", {"title": "no link"}, None]})
         == "후보 43건 중 6건을 골랐습니다. 본문을 읽지 못해 뺀 후보가 3건 있습니다(metr.org 1건)."
         and _mail.selection_line({**STATUS, "unreadable": [{}]}).endswith("1건 있습니다.")
         and _mail.selection_line({**STATUS, "unreadable": ["http://[bad"]}).endswith("1건 있습니다.")
         and _mail.selection_line({**STATUS, "unreadable": "none"}) == "후보 43건 중 6건을 골랐습니다."),
        ("no status, or a run that wrote no digest: no line",
         "후보" not in all_cats["html"] and _mail.selection_line({**STATUS, "result": "none-qualified"}) == ""),
        ("a day with no pick: one line with the count and the unread hosts, dated by the run",
         empty["subject"] == "[lesserpanda-note] 12월 26일 (토) 다이제스트 · 실을 글 없음"
         and empty["count"] == 0
         and all("후보 21건 중 실을 글이 없었습니다. 본문을 읽지 못한 후보가 1건 있습니다(devnull.land 1건)." in empty[k]
                 for k in ("html", "text"))
         and re.search(re.escape(_mail.SITE_URL) + r"(?:\s|$)", empty["text"]) is not None),
        ("a day with no candidate says so, without a count",
         _mail.empty_line({"result": "no-new-items", "candidates": 0}) == "새로 수집된 글이 없었습니다."),
        ("detail never goes into the mail",
         "상세" not in build({**DIGEST, "highlights": [{**hl("AI", "x", headline="h"), "detail": "상세 설명입니다."}]})["html"]),
    ]


def main() -> int:
    results = cases()
    failed = [label for label, ok in results if not ok]
    for label in failed:
        print(f"FAIL  {label}")
    if failed:
        print(f"{len(failed)} of {len(results)} build_digest_mail cases failed")
        return 1
    print(f"all {len(results)} build_digest_mail cases passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
