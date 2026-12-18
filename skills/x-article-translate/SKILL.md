---
name: x-article-translate
description: Fetch X/Twitter long-form posts (X Articles), translate them into Simplified Chinese, and deliver two files — a translation-only Markdown file plus an HTML analysis report. Use when the user provides an x.com or twitter.com status link, asks to translate a long thread/article, asks for a translation or analysis report, or asks to translate an article and organize its structure and core viewpoints. Ships with a fetch script, a design system, terminology rules, and pre-delivery mechanical checks.
agent_created: true
---

# X Long-Form Article Translation & Analysis Report

Turn an X/Twitter long-form article (X Article) into two files: a **translation-only .md** (for direct reading) and an **analysis report .html** (structure breakdown and core viewpoints).

## When to Use

- The user provides an `x.com/.../status/...` or `twitter.com/.../status/...` link
- The user asks to translate a long X/Twitter thread, long-form article, or WeChat official-account article
- The user asks for "translation + structure breakdown + core viewpoints"
- The user asks for a translation .md or an analysis report .html

## Deliverables

| File | Content | Discipline |
|---|---|---|
| `YYYY-MM-DD Chinese title (translation).md` | **Translation only** | No analysis content of any kind |
| `YYYY-MM-DD Chinese title (analysis report).html` | All analysis content | Fixed 7-section structure |

**Naming rule**: date prefix (for chronological sorting) + Chinese title + parenthesized type label.

**Length rule**: short pieces (< roughly 5000 characters) may be delivered inline in the conversation; long pieces go through file delivery with the reason stated.

---

## Workflow

### 1. Fetch the source article

```bash
python scripts/fetch_x_article.py "<tweet URL>" <output prefix>
```

Produces `<prefix>.md` (source Markdown), `<prefix>.meta.txt` (metadata + real image URLs + link list), and `<prefix>.json` (raw JSON for reference).

**Key points**:
- Fetching `x.com/status/...` directly returns only "JavaScript is not available"; the mirror API is required (already wrapped in the script)
- Long articles must be saved to disk and parsed with python — do not use WebFetch (it times out at 60 s and truncates)
- Image URLs must be read only from `article.media_entities`. **Never fabricate them**
- The image CDN (`pbs.twimg.com`) and the text API are different domains; one may be unreachable while the other works

### 2. Translate

Read `references/translation-rules.md` and translate per the spec.

**Special handling for bilingual articles**: if the source is already English-Chinese bilingual (translated by the author), **do not re-translate** — use the author's Chinese original as the base, only filling in details omitted from the Chinese version and tagging them `【译补】`.

### 3. Write the analysis report HTML

Read `references/html-design-system.md` and apply the design system. Fixed 7-section structure:

`Structure breakdown` / `Core viewpoints` / `Key conclusions and data` / `In the author's own words` / `Reading notes` / `Terminology` / `Open questions`

**Facts and the author's judgments must live in separate sections.** No mixing.

### 4. Mechanical checks (mandatory)

```bash
python scripts/verify_delivery.py <translation.md> --html <report.html>
```

All checks are mechanical: analysis-keyword leakage in the md, ASCII quotes, English measure words, remote images; HTML tag balance, CSS class completeness, hardcoded color values, external dependencies, dark/light modes, print styles, title distinctiveness, disclaimer.

**HTML structure must be validated with a parser, not by eye** — past runs have produced stray `</section>` tags, duplicated footers, and missing `</main>`, none of which show up in screenshots.

### 5. Expert review (for long articles or formal publication)

Invoke the "translation expert team":

1. `TeamCreate` to create the team (**the orchestrator only**)
2. Dispatch `translation-editor` (translation review): data accuracy, quote fidelity, whether conclusions are overstated
3. Dispatch `translation-terminologist` (terminology review): terminology consistency, localization risk
4. The two members **may run in parallel** (independent tasks)
5. Fix issues after receiving their conclusions; **the orchestrator does not write specialist output on their behalf**

### 6. Sync delivery

If the user asks for copies on the desktop, verify consistency with md5 after copying.

---

## Hard Discipline

### No fabrication

- **Image URLs**: read only from `media_entities`. In practice, 3 out of 7 turned out to be fabricated.
- **Quotes**: quote only from the fetched source text. Past runs have written non-existent bio text into reports.
- **Numbers**: cross-check each one against the source. If the report claims "verified", it must actually be verified — a past run claimed verification while writing the wrong year (2007 instead of 2017).

### Currency conversion must be verified

**`1 billion = 10 亿` (one thousand million), not `1 亿` (one hundred million).** This is the only error type that makes readers draw wrong conclusions; in practice all 7 occurrences were wrong.

Verify conversions with a script, not by eye.

### The name-masking trap

When tool output reaches the conversation, personal names are replaced with `{{PERSON_xxx}}` placeholders, **but the files on disk are clean**.

Verify real file contents with python statistics (keyword hit counts, character lengths, ASCII detection). **Do not trust the placeholders you see in conversation output.** base64 and code-point output cannot bypass the filter either — do not try.

### Subagent acceptance checklist

- Zero analysis-keyword hits in the md
- Heading-level count matches the number of headers in the source blocks
- Image count matches `media_entities`
- HTML: zero scripts / zero external links / table containers present / zero hardcoded colors in body sections
- Temporary files cleaned up
- Subagents tend to stuff redundant inferential notes into the md; that content belongs only in the HTML open-questions section

---

## Directory Layout

```
x-article-translate/
├── SKILL.md
├── scripts/
│   ├── fetch_x_article.py       fetch + export structured Markdown
│   └── verify_delivery.py       pre-delivery mechanical checks
└── references/
    ├── html-design-system.md    full design spec for the analysis report HTML
    └── translation-rules.md     translation and terminology rules (with pitfalls log)
```

## When to Read the Reference Files

- Before writing HTML → read `references/html-design-system.md`
- Before translating → read `references/translation-rules.md`
- For script usage → read the docstring at the top of each script file
