#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Fetch an X/Twitter long-form post (X Article) and export structured Markdown; optionally fetch the replies.

Usage:
    python fetch_x_article.py <tweet URL or numeric ID> <out_prefix> [--replies]

Examples:
    python fetch_x_article.py "https://x.com/antibearthesis/status/2130369758831034744" b
    python fetch_x_article.py "https://x.com/antibearthesis/status/2130369758831034744" b --replies

Output:
    <out_prefix>.json        raw JSON (kept for reference)
    <out_prefix>.md          source Markdown exported from the block hierarchy
    <out_prefix>.meta.txt    key metadata and the image URL list
    <out_prefix>.replies.json / .replies.md    with --replies only: raw reply data and a like-sorted list

API: the FxEmbed (formerly FixTweet/FxTwitter) mirror API, fixed host api.fxtwitter.com, v2:
    /2/status/<id>          the article
    /2/conversation/<id>    first page of the replies (about 50; the next-page cursor is printed at the top of .replies.md)

Exit codes: 0 = success; 2 = usage, fetch or data error; 3 = an atomic block is unresolved (table or similar content may be missing).

Verified pitfalls:
1. Fetching x.com/status/... directly returns only "JavaScript is not available"; the mirror API is required.
2. article.content.blocks is the paragraph array and preserves the hierarchy. The v1 path /<handle>/status/<id> is
   marked legacy upstream; the article returned by /2/status/<id> is field-for-field identical to v1 (tested 2026-12-19).
3. Long articles must be saved to disk and parsed with python, not WebFetch (60s timeout + truncation).
4. The image CDN is pbs.twimg.com, a different host from the text API, and may be unreachable on its own.
5. Read image URLs one by one from article.media_entities; never infer them from filename patterns.
6. Tables and code blocks are atomic entities of type=MARKDOWN, with content at entityMap[*].value.data.markdown.
   Earlier versions wrote every atomic block as an <!-- ATOMIC --> placeholder, losing tables.
   Root cause: entityMap keys are strings while entityRanges keys are integers, so the entity was never found.
   Keys are now normalized before lookup; any data.markdown is emitted verbatim, and placeholder comments
   remain only for genuine media entities.
7. Embedded tweets are atomic entities of type=TWEET (data.tweetId) and are exported as a reference line pointing at the tweet.
8. The script ends by printing the atomic-block self-check counts and exits with code 3 when any atomic entity is
   unresolved; do not carry placeholders into the translation.
"""

import http.client
import ipaddress
import json
import re
import socket
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter

API_HOST = "api.fxtwitter.com"
RETRIES = 4
# A fake-IP VPN (TUN mode in Clash, sing-box and similar) resolves names into synthetic addresses in
# 198.18.0.0/15, taken over by the tunnel adapter. That is not an internal service, so it is allowed;
# loopback, link-local, private and all other reserved addresses are rejected.
FAKE_IP_RANGE = ipaddress.ip_network("198.18.0.0/15")
STATUS_URL_RE = re.compile(r"(?:x|twitter)\.com/([A-Za-z0-9_]{1,15})/status(?:es)?/(\d+)", re.I)
HANDLE_ID_RE = re.compile(r"([A-Za-z0-9_]{1,15})/status(?:es)?/(\d+)")


class UnsafeTarget(Exception):
    """The request target is outside the allowed set."""


def check_target(url):
    """Validate the target before sending a request: https only, the fixed host only, and never an
    address that resolves to this machine, a private network or a reserved range.

    The host name is a hard-coded constant and the request path contains only a numeric ID, so the
    caller cannot influence the target host; checking the resolved addresses guards against a
    hijacked local DNS pointing the request into a private network.
    """
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https":
        raise UnsafeTarget(f"Only https is allowed: {url}")
    if parts.hostname != API_HOST:
        raise UnsafeTarget(f"Only {API_HOST} may be requested: {url}")
    for info in socket.getaddrinfo(API_HOST, 443, type=socket.SOCK_STREAM):
        ip = ipaddress.ip_address(info[4][0])
        blocked = (ip.is_loopback or ip.is_link_local or ip.is_unspecified or ip.is_multicast
                   or ip.is_reserved or (ip.is_private and ip not in FAKE_IP_RANGE))
        if blocked:
            raise UnsafeTarget(f"{API_HOST} resolved to a disallowed address: {ip}")


class SameHostRedirect(urllib.request.HTTPRedirectHandler):
    """Redirects may only stay on the same https host, with at most 3 hops."""
    max_redirections = 3

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_target(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPENER = urllib.request.build_opener(
    SameHostRedirect(),
    urllib.request.HTTPSHandler(context=ssl.create_default_context()),
)


def get_json(path):
    """GET https://api.fxtwitter.com<path> and return (parsed JSON, raw text). Retries on network
    errors; fails immediately on an unsafe target."""
    url = f"https://{API_HOST}{path}"
    check_target(url)
    last_err = None
    for attempt in range(1, RETRIES + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with OPENER.open(req, timeout=120) as resp:
                raw = resp.read().decode("utf-8")
            return json.loads(raw), raw
        except urllib.error.HTTPError as e:
            if 400 <= e.code < 500:
                fail(f"The mirror returned HTTP {e.code} (tweet missing, protected, or the link is wrong): {path}")
            last_err = e
        except (urllib.error.URLError, OSError, ValueError, http.client.HTTPException) as e:
            # HTTPException covers a response cut off mid-body (IncompleteRead) and a malformed
            # status line: transport faults, so retry like a dropped connection.
            last_err = e
        print(f"  Retry {attempt}/{RETRIES}: {type(last_err).__name__}", file=sys.stderr)
        time.sleep(2)
    fail(f"Fetch failed (mirror unreachable): {last_err}")


def write_text(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def fail(message):
    """Usage, fetch or data error: print the reason to stderr and exit with code 2."""
    print(message, file=sys.stderr)
    raise SystemExit(2)


def parse_status(text):
    """Accept a tweet URL, `handle/status/<id>` or a bare numeric ID; return the status id."""
    text = text.strip()
    m = STATUS_URL_RE.search(text) or HANDLE_ID_RE.fullmatch(text)
    if m:
        return m.group(2)
    if re.fullmatch(r"\d{5,25}", text):
        return text
    fail(f"Cannot parse the tweet URL: {text}")


def render_entity(entity, key):
    """Render one atomic entity as a line of Markdown and return (line, category). The category feeds the self-check."""
    data = entity.get("data") or {}
    etype = entity.get("type")
    if etype == "MARKDOWN" and data.get("markdown"):
        # A MARKDOWN entity (table, code block) keeps its content in data.markdown; emit it as-is, no placeholder.
        return data["markdown"].strip(), "markdown"
    if etype == "TWEET" and data.get("tweetId"):
        return f"> Embedded tweet: https://x.com/i/status/{data['tweetId']}", "tweet"
    if etype == "MEDIA":
        media = data.get("mediaItems") or []
        media_id = media[0].get("mediaId") if media else None
        return f"<!-- ATOMIC entityKey={key} mediaId={media_id} caption={data.get('caption', '')} -->", "media"
    return f"<!-- ATOMIC entityKey={key} unresolved type={etype} -->", "unresolved"


def export_article(status, out_prefix):
    """Export <out_prefix>.md and <out_prefix>.meta.txt; return the number of unresolved atomic entities."""
    art = status["article"]
    content = art["content"]
    blocks = content["blocks"]
    raw_map = content.get("entityMap") or []
    if not isinstance(raw_map, list):
        fail(f"entityMap is not the expected array (got {type(raw_map).__name__}); the API structure may have "
             f"changed, check the raw JSON")

    # entityMap keys are strings while entityRanges keys are integers; normalize before lookup,
    # or no entity is ever found and both tables and media information are lost.
    entity_map = {str(e.get("key")): e.get("value") or {} for e in raw_map}

    out = []
    counts = Counter()
    block_types = Counter()

    def emit_entities(block):
        """Emit the atomic entities referenced by a block; LINK entities are not handled here but summarized in the meta file."""
        for er in block.get("entityRanges") or []:
            key = str(er.get("key"))
            entity = entity_map.get(key) or {}
            if entity.get("type") == "LINK":
                continue
            line, kind = render_entity(entity, key)
            out.append(line)
            counts[kind] += 1

    for b in blocks:
        btype = b.get("type")
        text = b.get("text", "")
        block_types[btype] += 1
        if btype == "atomic":
            emit_entities(b)
            continue
        if not text.strip():
            out.append("")
        elif btype == "header-one":
            out.append(f"\n# {text}")
        elif btype == "header-two":
            out.append(f"\n## {text}")
        elif btype == "header-three":
            out.append(f"\n### {text}")
        elif btype == "blockquote":
            out.append(f"> {text}")
        elif btype == "unordered-list-item":
            out.append(f"- {text}")
        elif btype == "ordered-list-item":
            out.append(f"1. {text}")
        elif btype == "code-block":
            out.append(f"```\n{text}\n```")
        else:
            out.append(text)
        # A non-atomic block can still carry a table or media entity; do not export the text alone
        emit_entities(b)

    write_text(f"{out_prefix}.md", "\n\n".join(out))

    links, media_urls = [], []
    for key, v in entity_map.items():
        data = v.get("data") or {}
        if v.get("type") == "LINK" and data.get("url"):
            links.append(data["url"])
        if v.get("type") == "MEDIA":
            media_items = data.get("mediaItems") or []
            media_urls.append({
                "entityKey": key,
                "mediaId": media_items[0].get("mediaId") if media_items else None,
                "caption": data.get("caption", ""),
            })
    entity_types = Counter(v.get("type") for v in entity_map.values())

    # media_entities holds the real image URLs (entityMap only has mediaId)
    real_imgs = []
    for m in art.get("media_entities", []):
        mi = m.get("media_info") or {}
        real_imgs.append(mi.get("original_img_url"))

    self_check = (f"Atomic-block self-check: tables/code blocks {counts['markdown']} | media placeholders "
                  f"{counts['media']} | embedded tweets {counts['tweet']} | unresolved {counts['unresolved']}")
    meta = []
    meta.append(f"Title: {art.get('title')}")
    author = status.get("author") or {}
    meta.append(f"Author: @{author.get('screen_name')}")
    meta.append(f"Author bio: {author.get('description')}")
    meta.append(f"Published: {status.get('created_at')}")
    meta.append(
        f"Views: {status.get('views')} | Likes: {status.get('likes')} | Reposts: {status.get('reposts')}"
        f" | Bookmarks: {status.get('bookmarks')} | Replies: {status.get('replies')}")
    meta.append(f"Total blocks: {len(blocks)} | Type breakdown: {dict(block_types)}")
    meta.append(f"entityMap types: {dict(entity_types)} | LINK={len(links)} MEDIA={len(media_urls)}")
    meta.append(self_check)
    meta.append("")
    meta.append("=== Real image URLs (from article.media_entities; verify each, never invent) ===")
    for i, u in enumerate(real_imgs):
        meta.append(f"  [{i}] {u}")
    meta.append("")
    meta.append("=== atomic block -> mediaId map (for locating image insertion points) ===")
    for m in media_urls:
        meta.append(f"  entityKey={m['entityKey']} mediaId={m['mediaId']} caption={m['caption']}")
    meta.append("")
    meta.append("=== All links ===")
    for u in links:
        meta.append(f"  {u}")
    write_text(f"{out_prefix}.meta.txt", "\n".join(meta))

    print(f"OK  {out_prefix}.md  ({len(blocks)} blocks)")
    print(f"    {len(real_imgs)} images | {len(links)} links")
    print(f"    Types: {dict(block_types)}")
    print(f"    {self_check}")
    return counts["unresolved"]


def export_replies(status_id, out_prefix):
    """Fetch the first page of the replies, save the raw JSON, and export <out_prefix>.replies.md
    sorted by likes; return the count."""
    data, raw = get_json(f"/2/conversation/{status_id}")
    write_text(f"{out_prefix}.replies.json", raw)
    replies = data.get("replies") or []
    # The API returns replies in conversation order (nested replies mixed in); re-sort by likes to get the popular ones
    ranked = sorted(replies, key=lambda r: r.get("likes") or 0, reverse=True)
    next_cursor = (data.get("cursor") or {}).get("bottom")

    lines = [f"# Replies ({len(replies)} total, sorted by likes)", ""]
    if next_cursor:
        lines += [f"Next-page cursor (cursor.bottom): {next_cursor}", ""]
    for i, r in enumerate(ranked, 1):
        a = r.get("author") or {}
        head = (f"## {i}. @{a.get('screen_name')} ({a.get('name')}) | likes {r.get('likes')}"
                f" | replies {r.get('replies')} | {r.get('created_at')}")
        parent = (r.get("replying_to") or {}).get("status")
        if parent and parent != status_id:
            head += f" | replying to https://x.com/i/status/{parent}"
        lines += [head, "", (r.get("text") or "").strip(), ""]
        for m in (r.get("media") or {}).get("all") or []:
            lines.append(f"- [{m.get('type')}] {m.get('url')}")
        lines += [f"Source: {r.get('url')}", ""]
    write_text(f"{out_prefix}.replies.md", "\n".join(lines))
    print(f"OK  {out_prefix}.replies.md  ({len(replies)} replies)")
    return len(replies)


def main(argv):
    extra = [a for a in argv[2:] if a != "--replies"]
    if len(argv) < 2 or extra:
        print(__doc__)
        if extra:
            print(f"Unknown option: {extra}", file=sys.stderr)
        return 2
    status_id = parse_status(argv[0])
    out_prefix = argv[1]

    data, raw = get_json(f"/2/status/{status_id}")
    write_text(f"{out_prefix}.json", raw)
    if data.get("code") != 200:
        fail(f"The mirror returned code={data.get('code')}: {data.get('message')}")
    status = data.get("status") or {}

    unresolved = 0
    if status.get("article"):
        unresolved = export_article(status, out_prefix)
    else:
        print("This tweet has no X Article: skipping the article export (the plain tweet text is in status.text of the .json)")

    n_replies = export_replies(status_id, out_prefix) if "--replies" in argv else None
    if not status.get("article") and n_replies is None:
        return 2
    if unresolved:
        print(
            f"{unresolved} atomic block(s) unresolved, so table or similar content may be missing; "
            f"check {out_prefix}.json before continuing",
            file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
