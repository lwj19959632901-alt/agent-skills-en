# agent-skills-en

A personal collection of Agent Skills, organized and exported from a WorkBuddy environment. The four skills are independent and unrelated; take only what you need.

## Skill List

| Skill | Purpose | Structure | Environment dependencies |
|---|---|---|---|
| `coding-orchestration` | Tiered orchestration of coding tasks: tiny = do it yourself and verify / medium = plan → pre-review → implement → re-review / large = add a planner and an independent verifier | Single file | None |
| `persona-prompt-craft` | Persona prompt construction spec: a persona is a set of executable constraints, not adjectives | Single file | None |
| `wifi-latency-triage` | Layered diagnosis of slow, jittery, or ping-spiking Windows home networks | Main file + 2 references | Windows commands |
| `x-article-translate` | Fetch X/Twitter long-form articles and translate them into Simplified Chinese, producing a "translation-only md + analysis report html" pair | Main file + 2 references + 2 Python scripts | Python, access to the mirror API |

## Installation

Copy the skill folders under `skills/` into your skills directory. Each skill is an independent directory; copy only the ones you need.

Using WorkBuddy as an example:

```bash
# Windows (Git Bash)
cp -r skills/coding-orchestration "C:/Users/<your username>/.workbuddy/skills/"
cp -r skills/persona-prompt-craft "C:/Users/<your username>/.workbuddy/skills/"
cp -r skills/wifi-latency-triage "C:/Users/<your username>/.workbuddy/skills/"
cp -r skills/x-article-translate "C:/Users/<your username>/.workbuddy/skills/"
```

For other harnesses (Claude Code, Codex, etc.), place them according to each harness's skills directory convention. In the YAML frontmatter at the top of `SKILL.md`, `name` and `description` follow the Agent Skills specification (`description` limited to 1024 characters); `agent_created` is a marker used by WorkBuddy and is not defined by that specification.

## Skill Details

### coding-orchestration — Coding Task Orchestration

Makes the model choose a working style based on task scale when taking on coding work, instead of always head-down writing everything itself.

- **tiny** (single small change): implement and verify directly in the main session
- **medium** (multi-file change): inline plan → user pre-review → subagent implements → main session re-reviews
- **large** (new feature/refactor): add a planner subagent and an independent verifier subagent

Core hard rule: **verification = actually running and passing**. Passing review does not count as verification. If it does not run, mark it "unverified" — never claim success out of thin air.

Seven hard rules in total; two deserve a separate mention: **risk raises the tier** (changes touching permissions, payments, data migration, security, concurrency, public APIs, destructive writes, or compliance move tiny → medium and medium → large) and **numbers reported by subagents do not count** (conclusions such as PASS counts or "hashes identical" are settled by the main session re-running them).

Trigger scenarios: multi-file changes, new feature development, refactoring, or the user asking to delegate subagents or execute against a plan.

### persona-prompt-craft — Persona Prompt Construction

When writing prompts that make an AI play a character, break the personality down into executable, checkable rules.

Core principles:

- A persona is a set of executable constraints, not a list of adjectives
- Replace "occasionally" with frequency numbers ("at most about one out of ten" instead of "use kaomoji occasionally")
- Banned phrasings must come with alternatives, or the model will swap in an equally templated phrase
- Concrete beats abstract ("if forced to choose between sweet and savory tofu pudding, pick savory" is more useful than "she likes good food")
- Cap the persona's knowledge to avoid encyclopedia-speak
- Repeat critical rules closest to where generation happens
- Explicitly tell the model when information retrieval fails; silently dropping it induces fabrication

### wifi-latency-triage — Slow/Jittery Network Diagnosis

When you can get online but it lags, locate the bottleneck segment layer by layer. The core idea is to **isolate the wireless last hop first**: completely separate the local "device ↔ gateway" wireless quality from "broadband egress / VPN / proxy TUN / DNS", and never substitute public speed tests or public ping for judging wireless quality.

- Sample at roughly 100 ms high frequency to capture max / stddev; watch tail jitter, not averages
- Start with read-only collection and topology confirmation, then branch via the triage gate into wireless-RF or full-path
- Changes require user confirmation; retest afterward with the exact same commands and method

**Complements outage first aid**: use a network-rescue skill for outages; use this skill only when you can get online but the experience is poor.

⚠️ **Commands are Windows-only**: `netsh wlan show interfaces`, `netsh wlan show networks mode=bssid`, `Test-Connection`, `Get-NetAdapterStatistics`, `Resolve-DnsName`, `ping -S`. On non-Windows environments, replace the commands in the references (on macOS use `system_profiler SPAirPortDataType`, `networkQuality`, etc.). Also note that `tracert -S` is IPv6-only: to bypass TUN, bind the source address with `ping -S <physical NIC IPv4>`, check the egress path with `Test-NetConnection -DiagnoseRouting -ConstrainInterface <ifIndex> -ConstrainSourceAddress <IPv4>` (`Test-NetConnection` has no `-InterfaceAlias` parameter), and add a temporary /32 route when you need real hop counts.

### x-article-translate — X Long-Form Article Translation

Given an X/Twitter long-form article link, fetch and translate it into Simplified Chinese, delivering two files:

- `YYYY-MM-DD title (translation).md`: translation only, no analysis
- `YYYY-MM-DD title (analysis report).html`: structure breakdown, core viewpoints, key conclusions and data, in the author's own words, reading notes, terminology, open questions

Two scripts are included (**must actually be run — do not skip**):

- `scripts/fetch_x_article.py <tweet URL> <output prefix> [--replies]` — fetch and export structured Markdown; `--replies` also fetches the replies
- `scripts/verify_delivery.py <md file>... [--html <html file>...]` — pre-delivery mechanical checks

**Environment dependencies**: Python must be runnable, and `api.fxtwitter.com` must be reachable. The scripts hard-code no path; everything lands at the output prefix you give (relative to the current directory). The script talks to `api.fxtwitter.com` only and verifies certificates.

**Fetching notes**: do not fetch X long-form articles and replies with ordinary web scraping (it times out and truncates). Always go through the `api.fxtwitter.com` mirror API + save to disk + python parsing: the bundled fetch script for long articles, `--replies` for the replies (v2's `/2/conversation/<tweet ID>`, exported sorted by likes; first page only — paging is described in the skill). The mirror's upstream has been renamed FxEmbed; the old v1 paths are marked legacy, and the script uses the current v2.

## Fixed Defects (important)

**The table export issue in `x-article-translate` has been fixed in this repository.**

In earlier versions, **all `atomic` blocks were written as `<!-- ATOMIC -->` placeholders during Markdown export, causing entire tables to be lost** (this once wiped out key content such as the eight-module persona table and the three-way integration comparison table).

The root cause was not a simple missing check: **the keys of `entityMap` are strings (`"0"`), while the keys in `entityRanges` are integers (`0`)**. The type mismatch meant entities were never found and everything fell into the placeholder branch.

The fix: normalize key types before lookup; when an entity contains `data.markdown`, output the real table content directly, and keep placeholder comments only for genuine media entities.

Verified by actual testing: on the same long article containing 5 tables, before the fix there were 0 table rows and 5 placeholders; after the fix, 43 table rows and 0 placeholders, matching a manually restored version line for line.

### Fixes added on 2026-12-19

- **Atomic-block self-check**: the fetch script ends by printing `Atomic-block self-check: tables/code blocks N | media placeholders M | embedded tweets K | unresolved U`. When `U` is not 0 the script exits with code 3, so a lost table is never carried into the translation.
- **Embedded tweets**: entities of `type=TWEET` used to become placeholders as well; they are now exported as a reference line pointing at the tweet.
- **API and safety**: moved to the upstream's current v2 API (the article content is field-for-field identical to v1); certificate verification restored; the target host is validated before each request, rejecting loopback, private, and reserved addresses.
- **Delivery checker**: class names are now matched as whole names (`.n` used to pass as a defined `.num`); table containers are counted table by table (one container used to pass any number of tables); added a check for leftover fetch placeholder comments.
- **wifi-latency-triage**: `Test-NetConnection` has no `-InterfaceAlias` parameter, replaced with `-DiagnoseRouting -ConstrainInterface`; the sampling script could not read `ResponseTime` under PowerShell 7, switched to the .NET `Ping` class; DNS timing now warms up first and uses `-DnsOnly -QuickTimeout` (the first call of a session loads a module and costs anywhere from several hundred milliseconds to over a second; without `-DnsOnly`, a single-label name that fails to resolve falls through to LLMNR / NetBIOS, measured at about 2.7 s); `netsh wlan` does not report channel width and the docs were corrected; added how to recognize "with a TUN present, public ping / tracert on the default route is answered by the proxy".

## Tests

The two scripts of `x-article-translate` ship with offline tests. No network is needed; run from the repository root:

```bash
python -B -m unittest discover -s tests -v
```

The tests feed small fixtures shaped like the mirror API's responses and cover: tables and code blocks exported verbatim, embedded tweets, unresolved atomic blocks being reported, reply sorting and the cursor, request-target validation, and every rule of the delivery checker. Each rule has both a "must catch" and a "must pass" case.

## Language Notes

The skills are written in English. Each `description` now carries trigger words in both English and Chinese within its first 250 characters: some harnesses show the model only the first 250 characters of a `description`, so trigger words placed later are never seen. When many skills are installed, some harnesses list names only, without descriptions; then the skill name and pointers in the harness rules have to carry the hit. The Agent Skills specification asks for the same thing: a `description` says what the skill does and when to use it, and includes specific keywords that help agents identify relevant tasks.

For the Chinese edition, see the companion repository **agent-skills-cn**.

## Privacy Notes

This repository is public. The author's GitHub account is `lwj19959632901-alt`, and the commit email address is a GitHub noreply address containing that account name. Apart from this information, the contents have been checked:

- No local usernames or local absolute paths (`C:/Users/<your username>/` in the examples is a placeholder)
- No passwords, access tokens, API keys, or real email addresses
- No names or accounts of the original authors of referenced prompts
- `{{PERSON_xxx}}` and `{{ACCOUNT_xxx}}` in the documentation illustrate the placeholder mechanism; they are not real personal names

## Origin

Gradually organized, merged, and revised by the author through everyday Agent collaboration. Not a copy of any single upstream project.
