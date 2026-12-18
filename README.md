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

For other harnesses (Claude Code, Codex, etc.), place them according to each harness's skills directory convention. The YAML frontmatter at the top of `SKILL.md` (`name` / `description` / `agent_created`) is a common format.

## Skill Details

### coding-orchestration — Coding Task Orchestration

Makes the model choose a working style based on task scale when taking on coding work, instead of always head-down writing everything itself.

- **tiny** (single small change): implement and verify directly in the main session
- **medium** (multi-file change): inline plan → user pre-review → subagent implements → main session re-reviews
- **large** (new feature/refactor): add a planner subagent and an independent verifier subagent

Core hard rule: **verification = actually running and passing**. Passing review does not count as verification. If it does not run, mark it "unverified" — never claim success out of thin air.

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

⚠️ **Commands are Windows-only**: `netsh wlan show interfaces`, `netsh wlan show networks mode=bssid`, `Test-Connection`, `Get-NetAdapterStatistics`, `Resolve-DnsName`, `ping -S`. On non-Windows environments, replace the commands in the references (on macOS use `system_profiler SPAirPortDataType`, `networkQuality`, etc.). Also note that `tracert` does not support `-S`; bypassing TUN requires temporarily disabling it or using `Test-NetConnection -InterfaceAlias`.

### x-article-translate — X Long-Form Article Translation

Given an X/Twitter long-form article link, fetch and translate it into Simplified Chinese, delivering two files:

- `YYYY-MM-DD title (translation).md`: translation only, no analysis
- `YYYY-MM-DD title (analysis report).html`: structure breakdown, core viewpoints, key conclusions and data, in the author's own words, reading notes, terminology, open questions

Two scripts are included (**must actually be run — do not skip**):

- `scripts/fetch_x_article.py <tweet URL> <output prefix>` — fetch and export structured Markdown
- `scripts/verify_delivery.py <md file> [--html <html file>]` — pre-delivery mechanical checks

**Environment dependencies**: Python must be runnable, and `api.fxtwitter.com` must be reachable. The output paths and temp directories in the scripts are Windows D-drive paths; adjust them for other environments.

**Fetching notes**: do not fetch X long-form articles and comment sections with ordinary web scraping (it times out and truncates). Use the `api.fxtwitter.com` mirror API + curl to disk + python parsing; use the bundled fetch script for long articles.

## Fixed Defects (important)

**The table export issue in `x-article-translate` has been fixed in this repository.**

In earlier versions, **all `atomic` blocks were written as `<!-- ATOMIC -->` placeholders during Markdown export, causing entire tables to be lost** (this once wiped out key content such as the eight-module persona table and the three-way integration comparison table).

The root cause was not a simple missing check: **the keys of `entityMap` are strings (`"0"`), while the keys in `entityRanges` are integers (`0`)**. The type mismatch meant entities were never found and everything fell into the placeholder branch.

The fix: normalize key types before lookup; when an entity contains `data.markdown`, output the real table content directly, and keep placeholder comments only for genuine media entities.

Verified by actual testing: on the same long article containing 5 tables, before the fix there were 0 table rows and 5 placeholders; after the fix, 43 table rows and 0 placeholders, matching a manually restored version line for line.

## Language Notes

The `description` fields and trigger words in this repository are already in English. For the Chinese version, see the companion repository **agent-skills-cn**.

## Privacy Notes

This repository is public. The author's GitHub account is `lwj19959632901-alt`, and the commit email address is a GitHub noreply address containing that account name. Apart from this information, the contents have been checked:

- No local usernames or local absolute paths (`C:/Users/<your username>/` in the examples is a placeholder)
- No passwords, access tokens, API keys, or real email addresses
- No names or accounts of the original authors of referenced prompts
- `{{PERSON_xxx}}` and `{{ACCOUNT_xxx}}` in the documentation illustrate the placeholder mechanism; they are not real personal names

## Origin

Gradually organized, merged, and revised by the author through everyday Agent collaboration. Not a copy of any single upstream project.
