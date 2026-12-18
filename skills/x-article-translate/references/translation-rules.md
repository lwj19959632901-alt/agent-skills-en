# Translation and Terminology Rules

This file is the wording spec for translations and reports. **These rules come from real pitfalls, not generic advice.**

---

## 1. Currency Unit Conversion (⚠️ highest priority)

**`1 billion = 10 亿` (one thousand million), not `1 亿` (one hundred million).**

This is the only error type in this pipeline that makes readers draw **wrong conclusions**. In practice, all 7 occurrences of `billion` were mistranslated as 「亿」, shrinking the valuation examples by a factor of 10.

### Conversion table (must cross-check)

| English | Value | Chinese | Example |
|---|---|---|---|
| million | 10⁶ | 100 万 | `$1 million` → 100 万美元 |
| billion | 10⁹ | **10 亿** | `$15.6 billion` → **156 亿美元** |
| trillion | 10¹² | 1 万亿 | `$3.8 trillion` → 3.8 万亿美元 |

### Self-check method

After changing any amount, verify with a script:

```python
for n, u in [(15.6,'billion'), (200,'billion'), (1,'million'), (3.8,'trillion')]:
    mult = {'million':1e6, 'billion':1e9, 'trillion':1e12}[u]
    print(f'${n} {u} = {n*mult/1e8:,.1f} 亿')
```

### Amount presentation rules

- **Do not convert to RMB.** The source data is mostly historical US-market ranges; conversion introduces exchange-rate timing assumptions and breaks traceability
- Large amounts use Chinese magnitude units (`156 亿美元`); small amounts keep the `$` sign (`$100`, `$9,000`)
- The report must state the conversion rule so readers can cross-check against the source

---

## 2. Translation MD Purity

**The md holds the translation only — no analysis of any kind.** The user wants to "read the translation directly"; the line of sight must not be interrupted.

### Content banned from the md

Structure breakdown, core viewpoints, key conclusions, terminology, open questions, translator's notes, analysis-report references

### Allowed exceptions

- Hyperlinks and reference-source sections native to the source text (part of the translation)
- A minimal info block at the end (source link + publication info), no more than 3 lines
- **Disclaimer** (required for financial/medical/legal content, and must sit at the end)

### Check

```bash
python scripts/verify_delivery.py translation.md
```

Keyword hits must be 0: `结构梳理 / 核心观点 / 术语对照 / 存疑 / 译者按 / 关键结论 / 解读报告`

---

## 3. Chinese Typography Rules

| Item | Rule |
|---|---|
| Quotes | Use `「」` uniformly; **ASCII quotes must be 0** |
| Parentheses | Use `（）` in Chinese context, with English original names in parentheses |
| Em dash | `——` (two dashes) |
| Ellipsis | `……` |
| Numbers | Keep the source precision; no rounding |
| Percentages | Use 「年化」 uniformly, not 「年均」 or 「每年回报」 |

### Chinese-English mixing judgment

**Keep in the original** (do not translate): product names, model names, dataset names, paper names, index names, account abbreviations, code identifiers, API names.

Examples: `S&P 500`, `401(k)`, `IRS`, `SWE-Gym`, `o1`, `R1`, `Muon`, `pass@k`, `evals`, `safety`, `infra`, `agentic coding`, `Scaling Law`

**Rationale**: these terms circulate widely among Chinese practitioners; translating them into 「评测集 / 智能体编程」 actually hurts readability. If the source is the author's own Chinese translation and the author mixes Chinese and English, keep the mix to preserve the author's voice.

**Institution names**: use the form "Chinese translated name (English original)".

Examples: `富达麦哲伦基金（Fidelity Magellan）`, `雷曼兄弟（Lehman Brothers）`, `先锋集团（Vanguard）`, `橡树资本（Oaktree Capital）`

---

## 4. Terminology Consistency

### Rule

One concept, one translation across the whole text. Consistency is required both within the report and between the report and the translation.

### Coined-concept glossary (wealth-article example)

| Original | Translation |
|---|---|
| Wealth Day | 财富日 |
| Operating Manual | 操作手册 |
| Months of freedom | 自由月数 |
| Enough | 「够了」 |
| Zero Audit | 归零审计 |
| Crash Letter | 崩盘信 |
| Decision card | 决策卡 |
| Change-my-mind clause | 改变主意的条款 |
| No card, no buy | 无卡不买 |
| Runway | 跑道 |
| Dry powder | 干火药 |
| Conviction sleeve | 确信仓 |
| Core | 核心仓 |
| Index Builder | 指数构建者 |
| Core-and-Conviction | 核心+确信型 |
| Business Analyst | 商业分析师 |
| Gap audit | 差距审计 |
| Honest mirror | 诚实之镜 |
| Block 0–8 | 模块 0–8 |

### Check method

Count occurrences of each term with a script and confirm there are no variants:

```python
terms = {'Wealth Day':'财富日', 'Operating Manual':'操作手册', ...}
for k, v in terms.items():
    print(f'{k:20} -> {v:8} appears {md.count(v)} times')

# Then scan for common variants; hit count must be 0
variants = ['核心-确信','确信袖套','诚实镜子','归零审核','崩盘信件','财富节','干粉','无卡不购']
```

---

## 5. Special Handling for Bilingual Articles

If the source is already **English-Chinese bilingual** (translated by the author, as is common in X long-form):

1. **Do not re-translate** — re-translation inevitably loses the original meaning
2. **Use the author's Chinese original as the base** — highest fidelity
3. Compare section by section against the English version, fill in details omitted from the Chinese version, and tag them `【译补】`
4. The two versions usually do not correspond sentence by sentence; compare them yourself

---

## 6. Image Handling

### Source images

- URLs must be read one by one from `article.media_entities[].media_info.original_img_url`
- **Never infer from filename patterns or fabricate** (in practice, 3 out of 7 were fabricated)
- Insert with `![caption](url)`, positioned by the entityKey of the atomic block

### If the image CDN is unreachable

`pbs.twimg.com` may be unreachable on its own (text API works but the image CDN does not). In that case:

| Option | Method | When to use |
|---|---|---|
| A. SVG redraw | Redraw from the data in the article, reference via local relative path | When data is sufficient |
| B. base64 embed | `![alt](data:image/svg+xml;base64,...)` | When a single file is needed |
| C. Text description | Describe the image content in a blockquote | When the image info is already in the alt text |

**Redrawn images must be labeled "redrawn illustration"** so readers are not misled into thinking they are the originals. When accurate reproduction is impossible (e.g. only conclusion figures, no distribution detail), state so explicitly.

### The cost of base64 embedding

The md balloons in size (measured 47KB → 80KB), and long runs of base64 noise appear in the source. **The rendered view hides the noise**; only the source view shows it. Suitable for read-only scenarios.

---

## 7. Name Handling

### The placeholder-masking trap

When tool output reaches the conversation, personal and institutional names may be replaced by the host's output filter with `{{PERSON_xxx}}` / `{{ACCOUNT_xxx}}` / `{{SECRET_xxx}}` placeholders. Whatever the host, verify against the files on disk.

**This happens only at the output-echo layer; the files on disk are clean.**

```python
# Correct approach: use statistics, not eyesight
import re
print('Placeholder count:', len(re.findall(r'\{\{[A-Z_]+_[a-z0-9]+\}\}', text)))  # should be 0 on disk
```

**Do not trust the placeholder content you see in the conversation.** Verify real file contents with python statistics (keyword hit counts, character lengths, ASCII detection).

**All attempts to bypass output filtering have failed** (base64 encoding, code-point output). Do not try again.

### Name translation

- On first occurrence use "Chinese translated name (English original)"; afterwards keep only the Chinese
- If you cannot infer a name, leave the placeholder; do not invent one
- **Never fabricate quotes** — a past run wrote non-existent bio text into a report

---

## 8. The Boundary Between Facts and Judgments

### The report must present them in separate sections

| Type | Handling |
|---|---|
| Facts / verifiable data | Separate section, tabulated, sources labeled |
| Author's judgments (position statements) | Separate section, numbered list, labeled as claims |
| Author's own account (personal experience) | Separate section, labeled "non-verifiable data" |
| Fictional examples | Labeled "fictional example explicitly stated by the author" |
| Disputed phrasing | Preserved verbatim, flagged in the open-questions section |

### Banned interpretive moves

- Writing the author's speculation as fact
- Adding absolute phrasing where the source says "may be"
- Adding conclusions the source does not contain (e.g. if the source only says 「从容得多」, do not write it as 「先发优势极大」)
- Quoting content that cannot be confirmed from the fetched data
- Copying template content from one report into another (e.g. SWE-Gym appearing in a finance long-form)

### Disclaimer

Required for financial/medical/legal content, and must appear in both the translation and the report (the translation circulates on its own).

---

## 9. Self-Check When Citing Data

If the report claims "figures cross-checked one by one against the source", they must actually be cross-checked one by one. A past run claimed verification while writing the wrong year (2007 instead of 2017).

**Sample cross-check script**:

```python
import re, json
src = json.load(open('src.json', encoding='utf-8'))
en = ' '.join(b.get('text','') for b in src['tweet']['article']['content']['blocks'])
md = open('translation.md', encoding='utf-8').read()

# Percentages/decimals
nums = set(re.findall(r'\d[\d,]*\.?\d*%', en))
missing = [n for n in nums if n not in md]
print(f'Percentages: {len(nums)} | missing: {missing or "none ✓"}')

# Amounts
money = set(re.findall(r'\$[\d,]+(?:\.\d+)?', en))
mm = [m for m in money if m not in md and m.replace(',','') not in md]
print(f'Amounts: {len(money)} | missing: {mm or "none ✓"}')

# Years
years = set(re.findall(r'\b(19\d\d|20\d\d)\b', en))
my = [y for y in years if y not in md]
print(f'Years: {len(years)} | missing: {my or "none ✓"}')
```

Note: format conversion (e.g. `$25.9 billion` → `259 亿美元`) makes the amount regex report "missing"; confirm separately that the number itself is present.
