#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Pre-delivery mechanical checks for the translation-only Markdown and the HTML report.

Usage:
    python verify_delivery.py <translation.md> [<translation2.md> ...] [--html <report.html> ...]

Checks (all mechanical, no judgment involved):
Markdown:
  - Zero analysis keywords (structure/core viewpoints/terminology/caveats/translator note/disclaimer)
  - Zero ASCII quotes (Chinese text uses「」)
  - Zero leftover English quantifiers (million/billion/trillion/percent)
  - Zero remote image references (images must be local or base64-embedded)
  - Zero leftover fetch placeholder comments (<!-- ATOMIC; table or image content not filled in)
HTML:
  - Tag balance via html.parser, reporting stray or unclosed tags
  - Every class must be defined in the CSS (matched as a whole name)
  - No hard-coded colors in the body (theme colors must use CSS variables)
  - Zero external resources (no CDN / webfonts / external scripts)
  - Every table must sit inside a horizontal-scroll container

Exit code: 0 = all checks passed, 1 = problems found.
"""

import re
import sys
from html.parser import HTMLParser

# These are matched against Chinese output; keep them in Chinese or the checks stop working.
MD_FORBIDDEN = ["结构梳理", "核心观点", "术语对照", "存疑", "译者按", "关键结论", "解读报告"]
# A disclaimer is required for finance/medical/legal content and is not a leak, but it must appear only at the end
MD_DISCLAIMER_OK = "免责声明"
EN_UNITS = ["million", "billion", "trillion", "percent"]
VOID_TAGS = {"br", "hr", "img", "meta", "link", "input", "source", "area", "base", "col", "embed", "track", "wbr"}


class Balance(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.err = []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID_TAGS:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in VOID_TAGS:
            return
        if not self.stack:
            self.err.append(f"stray </{tag}>")
            return
        if self.stack[-1] != tag:
            self.err.append(f"expected </{self.stack[-1]}> but got </{tag}>")
            for i in range(len(self.stack) - 1, -1, -1):
                if self.stack[i] == tag:
                    del self.stack[i:]
                    break
        else:
            self.stack.pop()


def check_md(path):
    t = open(path, encoding="utf-8").read()
    problems = []

    hits = {k: t.count(k) for k in MD_FORBIDDEN if t.count(k)}
    if hits:
        problems.append(f"Analysis keywords leaked: {hits}")

    # A disclaimer is allowed but must sit in the final 15% of the file
    if MD_DISCLAIMER_OK in t:
        pos = t.rfind(MD_DISCLAIMER_OK)
        if pos < len(t) * 0.85:
            problems.append(f"{MD_DISCLAIMER_OK} appears mid-body (at {pos}/{len(t)}); move it to the end")

    nq = t.count('"')
    if nq:
        problems.append(f"{nq} ASCII quotes remain (use「」)")

    units = []
    for u in EN_UNITS:
        for m in re.finditer(rf"\b{u}\b", t, re.I):
            units.append(u)
    if units:
        problems.append(f"{len(units)} English quantifiers remain: {sorted(set(units))} (amounts must be localized)")

    remote = re.findall(r"!\[[^\]]*\]\((https?://[^)]+)\)", t)
    if remote:
        problems.append(f"{len(remote)} remote image references (embed locally or as base64)")

    if "<!-- ATOMIC" in t:
        problems.append(f"{t.count('<!-- ATOMIC')} leftover fetch placeholder comments (<!-- ATOMIC; table or image content not filled in)")

    hanzi = len(re.findall(r"[\u4e00-\u9fff]", t))
    h1 = len(re.findall(r"^# ", t, re.M))
    h2 = len(re.findall(r"^## ", t, re.M))
    imgs = len(re.findall(r"!\[[^\]]*\]\(", t))
    embedded = t.count("base64,")

    print(f"\n[md] {path}")
    print(f"     {len(t.encode())} bytes | {hanzi} CJK chars | H1={h1} H2={h2} | images {imgs} (embedded {embedded})")
    for p in problems:
        print(f"     ✗ {p}")
    if not problems:
        print("     ✓ PASS")
    return problems


def check_html(path):
    t = open(path, encoding="utf-8").read()
    problems = []

    if "</style>" not in t:
        problems.append("No </style> found; cannot split CSS from body")
        print(f"\n[html] {path}\n     ✗ {problems[0]}")
        return problems

    css, body = t.split("</style>", 1)

    bal = Balance()
    bal.feed(t)
    if bal.err:
        problems.append(f"Unbalanced tags: {bal.err[:5]}")
    if bal.stack:
        problems.append(f"Unclosed tags: {bal.stack}")

    used = set()
    for m in re.finditer(r'class="([^"]+)"', body):
        used.update(m.group(1).split())
    # Match whole class names: `.n` is a substring of `.num`, and a substring test waved through a real accident
    # recorded in the design system (81 occurrences of class="n")
    missing = sorted(c for c in used if c and not re.search(r"\.%s(?![\w-])" % re.escape(c), css))
    if missing:
        problems.append(f"Classes not defined in CSS: {missing}")

    hexes = re.findall(r"#[0-9a-fA-F]{3,8}\b", body)
    rgbs = re.findall(r"rgba?\(", body)
    if hexes or rgbs:
        problems.append(f"Hard-coded colors in body: hex={len(hexes)} rgb={len(rgbs)} (use CSS variables)")

    ext = re.findall(r"<(?:link|script)[^>]+(?:href|src)=", body)
    if ext:
        problems.append(f"{len(ext)} external resource dependencies (must be a single self-contained file)")

    # Each table gets its own scroll container, so compare counts instead of passing once a container appears
    ntable = body.count("<table")
    wrap = sum(1 for m in re.finditer(r"<[a-zA-Z][^>]*\bclass=\"([^\"]*)\"", body) if "tw" in m.group(1).split())
    wrap += body.count("overflow-x:auto")
    if ntable > wrap:
        problems.append(f"{ntable - wrap} table(s) not wrapped in a horizontal-scroll container "
                        f"({ntable} tables, {wrap} wrappers)")

    has_dark = "prefers-color-scheme:dark" in css
    has_print = "@media print" in css
    if not has_dark:
        problems.append("Missing dark mode (prefers-color-scheme:dark)")
    if not has_print:
        problems.append("Missing print styles (@media print)")

    if "<title>" in t:
        title = re.search(r"<title>(.*?)</title>", t, re.S).group(1).strip()
        if title in ("解读报告", "", "报告"):  # generic Chinese titles carry no information
            problems.append(f"Non-distinctive title: {title}")

    if "免责" not in t:  # the Chinese disclaimer marker
        problems.append("Missing disclaimer")

    print(f"\n[html] {path}")
    print(f"     {len(t.encode())} bytes | sections {body.count('<section')} | tables {ntable} | classes {len(used)}")
    for p in problems:
        print(f"     ✗ {p}")
    if not problems:
        print("     ✓ PASS")
    return problems


def main(argv):
    mds, htmls = [], []
    cur = None
    for a in argv[1:]:
        if a == "--html":
            cur = "h"
        elif a == "--md":
            cur = "m"
        elif cur == "h":
            htmls.append(a)
        else:
            mds.append(a)

    if not mds and not htmls:
        print(__doc__)
        return 1

    bad = 0
    for p in mds:
        bad += len(check_md(p))
    for p in htmls:
        bad += len(check_html(p))

    print(f"\n{'=' * 46}")
    print(f"{'ALL CHECKS PASSED' if bad == 0 else f'{bad} problems to fix'}")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
