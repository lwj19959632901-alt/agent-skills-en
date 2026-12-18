#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Fetch an X/Twitter long-form post (X Article) and export structured Markdown.

Usage:
    python fetch_x_article.py <tweet_url_or_handle_status_id> <out_prefix>

Example:
    python fetch_x_article.py "https://x.com/antibearthesis/status/2130369758831034744" b

Output:
    <out_prefix>.json        raw JSON (kept for reference)
    <out_prefix>.md          Markdown exported from the block hierarchy
    <out_prefix>.meta.txt    key metadata and image URL list

Verified pitfalls:
1. Fetching x.com/status/... directly returns "JavaScript is not available"; use the mirror API.
2. api.fxtwitter.com beats api.vxtwitter.com: the former's article.content.blocks
   gives the raw paragraph array and preserves hierarchy; the latter only has title/preview_text (truncated).
3. Long-form posts must be saved with curl and parsed with python, not WebFetch (60s timeout + 15000-char truncation).
4. The image CDN is pbs.twimg.com, a different host from the text API, and may be unreachable on its own.
5. Read image URLs one by one from article.media_entities; never infer them from filename patterns.
6. Tables are entities of type=MARKDOWN, with content at entityMap[*].value.data.markdown.
   Earlier versions wrote every atomic block as an <!-- ATOMIC --> placeholder, losing tables.
   Root cause: entityMap keys are strings while entityRanges keys are integers, so the
   entity was never found. Keys are now normalized before lookup; any data.markdown is
   emitted verbatim, and placeholder comments remain only for genuine media entities.
"""

import json
import re
import ssl
import sys
import time
import urllib.request

VOID = {"br", "hr", "img", "meta", "link", "input", "source"}


def fetch(handle_status: str, out_prefix: str):
    if handle_status.startswith("http"):
        m = re.search(r"x\.com/([^/]+)/status/(\d+)", handle_status)
        if not m:
            raise SystemExit(f"Cannot parse tweet URL: {handle_status}")
        handle, sid = m.group(1), m.group(2)
    else:
        handle, sid = handle_status.split("/", 1)

    url = f"https://api.fxtwitter.com/{handle}/status/{sid}"
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    raw = None
    last_err = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            raw = urllib.request.urlopen(req, timeout=120, context=ctx).read().decode("utf-8")
            break
        except Exception as e:
            last_err = e
            print(f"  Retry {attempt + 1}/4: {type(e).__name__}", file=sys.stderr)
            time.sleep(2)

    if raw is None:
        raise SystemExit(f"Fetch failed (mirror unreachable): {last_err}")

    with open(f"{out_prefix}.json", "w", encoding="utf-8") as f:
        f.write(raw)

    d = json.loads(raw)
    t = d["tweet"]
    art = t.get("article")
    if not art:
        raise SystemExit("This tweet contains no X Article")

    blocks = art["content"]["blocks"]
    entity_map = {e["key"]: e["value"] for e in art["content"].get("entityMap", [])}

    # ---- Export Markdown ----
    out = []
    for b in blocks:
        btype = b.get("type")
        text = b.get("text", "")
        if btype == "atomic":
            er = b.get("entityRanges") or []
            raw_key = er[0]["key"] if er else None
            # entityMap keys are strings while entityRanges keys are integers; normalize before
            # lookup or the entity is never found and everything falls into the placeholder branch.
            ent = entity_map.get(raw_key) or entity_map.get(str(raw_key)) or {}
            data = ent.get("data") or {}
            md = data.get("markdown")
            if md:
                # MARKDOWN entities (tables etc.) hold their content in data.markdown; emit it as-is.
                out.append(md.strip())
                continue
            media = data.get("mediaItems") or []
            caption = data.get("caption", "")
            mid = media[0].get("mediaId") if media else None
            out.append(f"<!-- ATOMIC entityKey={raw_key} mediaId={mid} caption={caption} -->")
            continue
        if not text.strip():
            out.append("")
            continue
        if btype == "header-one":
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

    with open(f"{out_prefix}.md", "w", encoding="utf-8") as f:
        f.write("\n\n".join(out))

    # ---- Export metadata ----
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

    # media_entities holds the real image URLs (entityMap only has mediaId)
    real_imgs = []
    for i, m in enumerate(art.get("media_entities", [])):
        mi = m.get("media_info") or {}
        real_imgs.append(mi.get("original_img_url"))

    counts = {}
    for b in blocks:
        counts[b.get("type")] = counts.get(b.get("type"), 0) + 1

    meta = []
    meta.append(f"Title: {art.get('title')}")
    meta.append(f"Author: @{t.get('author', {}).get('screen_name')}")
    meta.append(f"Author bio: {t.get('author', {}).get('description')}")
    meta.append(f"Published: {t.get('created_at')}")
    meta.append(f"Views: {t.get('views')} | Likes: {t.get('likes')} | Reposts: {t.get('retweets')} | Bookmarks: {t.get('bookmarks')} | Replies: {t.get('replies')}")
    meta.append(f"Total blocks: {len(blocks)} | Type breakdown: {counts}")
    meta.append(f"entityMap: LINK={len(links)} MEDIA={len(media_urls)}")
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

    with open(f"{out_prefix}.meta.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(meta))

    print(f"OK  {out_prefix}.md  ({len(blocks)} blocks)")
    print(f"    {len(real_imgs)} images | {len(links)} links")
    print(f"    Types: {counts}")
    return len(blocks)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        raise SystemExit(1)
    fetch(sys.argv[1], sys.argv[2])
