# Analysis Report HTML Design System

This file is the complete design spec for the analysis report HTML. **Reuse it directly; do not redesign each time.**

Design goals: clear information hierarchy, scannable tables, readable in both light and dark modes. **No visual showmanship** — particle backgrounds, gradient animations, parallax scrolling, card flips, typewriter effects, and rainbow gradient headings are all forbidden; they make the report harder to read.

---

## 1. Technical Hard Constraints

| Constraint | Description |
|---|---|
| Single file | Zero external dependencies: no CDN, no external fonts, no JS frameworks |
| Dual themes | CSS variables + `@media (prefers-color-scheme:dark)` |
| Zero hardcoded colors | No `#hex` or `rgb()` in body sections; everything goes through semantic variables |
| Scrollable tables | Every `<table>` must be wrapped in an `overflow-x:auto` container |
| Print styles | Must include `@media print` (hide navigation, avoid blocks breaking across pages) |
| Balanced tags | Validate with `html.parser`, not by eye |
| Complete classes | Every class used must be defined in the CSS |
| Distinctive title | Must not all be called "Analysis Report"; add `<meta name="description">` |
| Disclaimer | Required for financial/medical/legal content |

---

## 2. Semantic Color Variables

Each color comes as a trio: primary / soft background / border.

```css
:root{
  --bg:#f6f7f9; --surface:#ffffff; --surface-2:#fbfcfd;
  --line:#e4e7ec; --line-soft:#eef0f4;
  --ink:#11151c; --ink-2:#39414e; --ink-3:#6b7482; --ink-4:#98a1ae;

  --brand:#1a56db; --brand-soft:#eef3ff; --brand-line:#c7d7fb;
  --amber:#9a6700; --amber-soft:#fff8e6; --amber-line:#f0dca8;
  --teal:#0e7065;  --teal-soft:#e7f6f4;  --teal-line:#b5ded8;
  --rose:#b42318;  --rose-soft:#fef1f0;  --rose-line:#f7c9c4;
  --violet:#6941c6;--violet-soft:#f4f0ff;--violet-line:#d9cbfb;

  --radius:12px; --radius-lg:16px;
  --shadow-sm:0 1px 2px rgba(16,24,40,.05);
  --shadow:0 1px 3px rgba(16,24,40,.06),0 8px 28px rgba(16,24,40,.06);
  --mono:ui-monospace,SFMono-Regular,"SF Mono",Consolas,"Liberation Mono",Menlo,monospace;
}
@media (prefers-color-scheme:dark){
  :root{
    --bg:#0d1014; --surface:#161a20; --surface-2:#1b2027;
    --line:#2a2f38; --line-soft:#222730;
    --ink:#eceef1; --ink-2:#b9c0ca; --ink-3:#8a93a1; --ink-4:#68707d;
    --brand:#7ea6ff; --brand-soft:#18213a; --brand-line:#2c3e6b;
    --amber:#e6b84a; --amber-soft:#2b2310; --amber-line:#5a4a20;
    --teal:#5ed0c2;  --teal-soft:#102927;  --teal-line:#1f4f49;
    --rose:#ff9b8f;  --rose-soft:#2e1816;  --rose-line:#5c2a25;
    --violet:#b89cff;--violet-soft:#221a3a;--violet-line:#43346b;
    --shadow-sm:0 1px 2px rgba(0,0,0,.35);
    --shadow:0 1px 3px rgba(0,0,0,.4),0 8px 28px rgba(0,0,0,.35);
  }
}
```

---

## 3. Typography and Base Layout

```css
body{
  background:var(--bg); color:var(--ink);
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Hiragino Sans GB",
              "Microsoft YaHei","Noto Sans CJK SC","Source Han Sans SC",sans-serif;
  font-size:16px; line-height:1.75;
  -webkit-font-smoothing:antialiased;
}
.wrap{max-width:1060px;margin:0 auto;padding:0 24px}
```

- Body 16px / line-height 1.75 (comfort zone for long Chinese text)
- Content max-width 1060px
- Numerals use `font-variant-numeric:tabular-nums`
- Section headings `letter-spacing:-.012em` (tightened at large sizes)
- Paragraph `max-width:82ch` (lead-ins) / `74ch` (meta info)

---

## 4. Component Catalog

### Top navigation (sticky + scroll highlight)

```html
<nav class="topbar"><div class="wrap">
  <span class="brandmark">Analysis Report</span>
  <a href="#structure">Structure breakdown</a>
  <a href="#claims">Core viewpoints</a>
  <!-- ... -->
</div></nav>
```

```css
.topbar{position:sticky;top:0;z-index:50;
  background:color-mix(in srgb,var(--bg) 86%,transparent);
  backdrop-filter:saturate(180%) blur(12px);
  border-bottom:1px solid var(--line)}
.topbar .wrap{display:flex;align-items:center;gap:8px;padding:9px 24px;
  overflow-x:auto;scrollbar-width:none}
.topbar a{flex:none;font-size:13px;color:var(--ink-3);text-decoration:none;
  padding:5px 11px;border-radius:999px;border:1px solid transparent;white-space:nowrap}
.topbar a.on{background:var(--brand-soft);color:var(--brand);
  border-color:var(--brand-line);font-weight:600}
```

Scroll highlighting uses native JS (about 20 lines, no framework):

```js
(function(){
  var links=[].slice.call(document.querySelectorAll('.topbar a[href^="#"]'));
  if(!links.length)return;
  var map={};links.forEach(function(a){map[a.getAttribute('href').slice(1)]=a;});
  var secs=Object.keys(map).map(function(id){return document.getElementById(id);}).filter(Boolean);
  function upd(){
    var y=window.scrollY+96,cur=null;
    for(var i=0;i<secs.length;i++){if(secs[i].offsetTop<=y)cur=secs[i];}
    links.forEach(function(a){a.classList.remove('on');});
    if(cur&&map[cur.id])map[cur.id].classList.add('on');
  }
  var t=null;
  window.addEventListener('scroll',function(){if(t)return;t=setTimeout(function(){upd();t=null;},90);},{passive:true});
  upd();
})();
```

### Report header (hero)

```html
<header class="hero"><div class="wrap">
  <span class="kicker">Analysis Report · X Long-Form</span>
  <h1>Analysis Report: "Title"</h1>
  <p class="meta">Source / Author / Publication info</p>
  <div class="metrics">
    <div class="metric"><b>35.59 M</b><span>Views</span></div>
    <!-- ... -->
  </div>
</div></header>
```

```css
header.hero{background:var(--surface);border-bottom:1px solid var(--line);padding:44px 0 36px}
.hero .kicker{display:inline-flex;font-size:11.5px;font-weight:700;letter-spacing:.14em;
  color:var(--brand);background:var(--brand-soft);border:1px solid var(--brand-line);
  padding:4px 11px;border-radius:999px;margin-bottom:16px}
.hero h1{font-size:31px;line-height:1.3;letter-spacing:-.018em;font-weight:750;
  margin-bottom:10px;text-wrap:balance}
.hero .meta{color:var(--ink-3);font-size:14px;line-height:1.7;max-width:74ch}
.metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(118px,1fr));gap:10px;margin-top:26px}
.metric{background:var(--surface-2);border:1px solid var(--line);
  border-radius:var(--radius);padding:13px 15px}
.metric b{display:block;font-size:21px;line-height:1.25;font-weight:700;
  letter-spacing:-.02em;font-variant-numeric:tabular-nums}
.metric span{display:block;font-size:12px;color:var(--ink-3);margin-top:2px}
```

### Section header (sec-head)

```html
<div class="sec-head"><span class="num">1</span><h2>Structure breakdown</h2></div>
<p class="sec-lead">Lead-in explanation</p>
```

```css
section{padding:40px 0 4px;scroll-margin-top:56px}
section+section{border-top:1px solid var(--line-soft)}
.sec-head{display:flex;align-items:baseline;gap:13px;margin-bottom:6px}
.sec-head .num{font-family:var(--mono);font-size:12px;font-weight:700;color:var(--brand);
  background:var(--brand-soft);border:1px solid var(--brand-line);
  padding:2px 8px;border-radius:6px;flex:none}
.sec-head h2{font-size:22px;font-weight:720;letter-spacing:-.012em;line-height:1.35}
.sec-lead{color:var(--ink-3);font-size:14.5px;margin:8px 0 20px;max-width:82ch}
```

**⚠️ Pitfall**: `<span class="num">` must be closed. A subagent once generated `<span class="num">1Structure breakdown</span>` unclosed, which broke the regex substitution.

### Tables (.tw container)

```html
<div class="tw">
  <table>
    <thead><tr><th>Item</th><th class="num">Value</th></tr></thead>
    <tbody><tr><td>…</td><td class="num">19.7%</td></tr></tbody>
  </table>
</div>
```

```css
.tw{overflow-x:auto;border:1px solid var(--line);border-radius:var(--radius);
  background:var(--surface);margin:0 0 16px;-webkit-overflow-scrolling:touch}
.tw table{border-collapse:collapse;width:100%;font-size:14px;line-height:1.65;min-width:560px}
.tw th,.tw td{text-align:left;padding:11px 15px;
  border-bottom:1px solid var(--line-soft);vertical-align:top}
.tw thead th{background:var(--surface-2);font-size:11.5px;font-weight:700;
  letter-spacing:.06em;color:var(--ink-3);white-space:nowrap;
  border-bottom:1px solid var(--line);position:sticky;top:0}
.tw tbody tr:last-child td{border-bottom:none}
.tw tbody tr:hover{background:var(--surface-2)}
.tw td.num,.tw th.num{font-family:var(--mono);font-variant-numeric:tabular-nums;
  white-space:nowrap;font-size:12.5px}
```

**⚠️ Pitfall**: the class on numeric columns must match the name defined in the CSS. A past run produced 81 instances of `class="n"` while the CSS only defined `.num`, so tabular numerals failed entirely.

### Tags (semantic color + text)

```css
.tag{display:inline-flex;align-items:center;font-size:11px;font-weight:700;
  letter-spacing:.03em;padding:2px 8px;border-radius:999px;
  border:1px solid transparent;white-space:nowrap;vertical-align:1px}
.tag.t-def  {background:var(--brand-soft); color:var(--brand);  border-color:var(--brand-line)}
.tag.t-risk {background:var(--rose-soft);  color:var(--rose);   border-color:var(--rose-line)}
.tag.t-fact {background:var(--teal-soft);  color:var(--teal);   border-color:var(--teal-line)}
.tag.t-do   {background:var(--violet-soft);color:var(--violet); border-color:var(--violet-line)}
.tag.t-gold,.tag.t-claim,.tag.t-warn{background:var(--amber-soft);color:var(--amber);border-color:var(--amber-line)}
.tag.t-mute {background:var(--line-soft); color:var(--ink-3);   border-color:var(--line)}
.tag.t-fict {background:var(--amber-soft);color:var(--amber);  border-color:var(--amber-line)}
.tag.t-self {background:var(--violet-soft);color:var(--violet);border-color:var(--violet-line)}
```

**Hard rule**: color always comes with text; never convey meaning by color alone (accessibility requirement).

### Numbered points list

```html
<ol class="points">
  <li><b>Title</b><span class="tag t-def">Definition</span>
      <p>Explanatory text</p></li>
</ol>
```

```css
ol.points{list-style:none;padding:0;counter-reset:pt}
ol.points>li{counter-increment:pt;position:relative;
  padding:18px 0 18px 48px;border-bottom:1px solid var(--line-soft)}
ol.points>li:last-child{border-bottom:none;padding-bottom:4px}
ol.points>li::before{content:counter(pt,decimal-leading-zero);position:absolute;
  left:0;top:19px;font-family:var(--mono);font-size:12px;font-weight:700;color:var(--brand);
  background:var(--brand-soft);border:1px solid var(--brand-line);
  width:30px;height:26px;border-radius:7px;
  display:flex;align-items:center;justify-content:center}
ol.points>li>b{display:block;font-size:15.5px;font-weight:680;margin-bottom:4px;line-height:1.5}
ol.points>li>p{color:var(--ink-2);font-size:14.5px}
```

### Formula / note boxes / blockquote

```css
.formula{background:var(--amber-soft);border:1px solid var(--amber-line);
  border-left:3px solid var(--amber);border-radius:var(--radius);
  padding:14px 18px;margin:12px 0;font-family:var(--mono);font-size:14px;line-height:1.7}
.formula em{display:block;font-style:normal;font-family:inherit;
  font-size:12.5px;color:var(--ink-3);margin-top:6px}

.note{border-radius:var(--radius);padding:15px 18px;font-size:14.5px;line-height:1.7;
  border:1px solid var(--line);border-left:3px solid var(--brand);background:var(--brand-soft)}
.note b{color:var(--brand)}
.note.warn{border-left-color:var(--amber);background:var(--amber-soft)}
.note.warn b{color:var(--amber)}
.note.risk{border-left-color:var(--rose);background:var(--rose-soft)}
.note.risk b{color:var(--rose)}
.note.ok{border-left-color:var(--teal);background:var(--teal-soft)}
.note.ok b{color:var(--teal)}

blockquote{margin:12px 0;padding:12px 16px;border-left:3px solid var(--line);
  background:var(--surface-2);border-radius:0 var(--radius) var(--radius) 0;
  color:var(--ink-2);font-size:14.5px}
blockquote cite{display:block;margin-top:7px;font-size:12.5px;color:var(--ink-3);font-style:normal}
```

### Argument chain (flow + step)

```html
<div class="flow">
  <div class="step"><i>Pain point</i><b>No money literacy = no decision power</b></div>
  <span class="arrow">→</span>
  <div class="step"><i>Definition</i><b>Quantify wealth in months of freedom</b></div>
</div>
```

```css
.flow{display:flex;flex-wrap:wrap;gap:9px;align-items:stretch;margin:10px 0}
.step{flex:1 1 148px;background:var(--surface);border:1px solid var(--line);
  border-top:2px solid var(--brand);border-radius:var(--radius);padding:11px 13px}
.step i{font-style:normal;display:block;font-family:var(--mono);font-size:11px;
  color:var(--ink-4);margin-bottom:3px}
.step b{display:block;font-size:13.5px;font-weight:650;line-height:1.5}
.arrow{flex:none;align-self:center;color:var(--ink-4);font-size:14px;user-select:none}
```

**⚠️ Pitfall**: `.flow` is a flex container; its direct children must be `.step` / `.arrow`. A past run produced `<div class="flow"><ol><li>…</li></ol></div>`, which broke flex entirely and rendered as a default numbered list.

---

## 5. Responsive and Print

```css
@media (max-width:640px){
  .wrap{padding:0 16px}
  .hero{padding:32px 0 26px}
  .hero h1{font-size:25px}
  .card{padding:17px 16px}
  .sec-head h2{font-size:19px}
  ol.points>li{padding-left:42px}
  .topbar .brandmark{display:none}
}
@media print{
  .topbar{display:none}
  body{background:#fff;font-size:11.5pt}
  header.hero{padding:18px 0}
  section{break-inside:avoid;padding:18px 0}
  .card,.tw,.note,.formula{break-inside:avoid;box-shadow:none}
  a{color:inherit;text-decoration:none}
  .tag{border:1px solid #999}
}
```

---

## 6. Standard Section Structure (7 sections)

The analysis report has 7 fixed sections with fixed navigation anchors:

| # | Anchor | Title | Content |
|---|---|---|---|
| 1 | `structure` | Structure breakdown | Chapter skeleton table (chapter no./title/nature/one-sentence gist) + argument chain |
| 2 | `claims` | Core viewpoints | The author's judgments as a numbered list; **must be separate from facts** |
| 3 | `facts` | Key conclusions and data | Verifiable data in tables, tabular numerals |
| 4 | `author` / `self` | In the author's own words | Personal experience, labeled "non-verifiable data" |
| 5 | `reading` | Reading notes | Premises and assumptions, limitations for the reader |
| 6 | `terms` | Terminology | Original/translation/notes table |
| 7 | `caveats` | Open questions | Name masking, figure calibration, disputed phrasing, boundaries of fictional examples |

**Section discipline**:
- Facts and the author's judgments must live in separate sections; no mixing
- Fictional examples must be labeled "fictional example explicitly stated by the author"
- Disputed phrasing is preserved verbatim and flagged in the open-questions section
- Financial/medical/legal content requires a disclaimer

---

## 7. Pre-Delivery Checks

Run `scripts/verify_delivery.py`; all checks are mechanical:

```
[html] file path
     ✗ Unbalanced tags: [...]
     ✗ Classes not defined in CSS: [...]
     ✗ Hardcoded colors in body sections: hex=N rgb=N
     ✗ External resource dependencies: N
     ✗ Missing dark mode / missing print styles / non-distinctive title / missing disclaimer
```

**HTML structure must be validated with a parser, not by eye**. Past runs have produced: 7 extra `</section>` tags, a duplicated footer, a footer nesting two layers of `.wrap`, and a missing `</main>` — none of which show up in screenshots.
