---
name: coding-orchestration
description: Coding task orchestration protocol. Trigger words — orchestrate coding, tier coding tasks, delegate to subagents, follow a plan, multi-file changes, refactor; 中文触发词：编排、分档、委派子代理、多文件改动、重构。The main session orchestrates and tiers the work. tiny = do it and verify; medium = inline plan → user pre-review → subagent implements → main session re-reviews; large = planner subagent plus independent verifier. Seven hard rules. Verification = actually running and passing, risk raises the tier, and numbers reported by subagents are re-run by the main session.
agent_created: true
---

# Coding Orchestration

## Overview

Orchestrate coding/development tasks by scale: the main session acts as the orchestrator rather than the implementer, preventing context pollution on large tasks, self-congratulatory completion claims, and one-size-fits-all process waste. Non-coding tasks do not trigger this skill.

## Role Split

- Main session = orchestrator: clarify requirements, select the tier, write task briefs, review output, integrate results, and report. Outside the tiny tier, do not write business code in the main session.
- Subagent = executor: implement or verify according to the brief and return results to the main session.

## Tiering Rules

| Tier | Criteria | Flow |
|---|---|---|
| tiny | Single small change, no ambiguity | Main session edits directly and self-verifies (compile/test/run) |
| medium | Multi-file change or standalone new feature | Inline plan → user pre-review → subagent implements → main session re-reviews diff + run verification |
| large | Multi-module, architecture-level, parallelizable | Planner subagent drafts the plan → user pre-review → implementation subagents (parallel where possible) → independent verifier subagent → main session integrates and reports |

## Subagent Brief Requirements

The brief must be self-contained and include:

1. Goal: what to achieve.
2. File paths involved: down to specific files.
3. Constraints: what must not be touched, what must be followed.
4. Verified facts: context the main session has already confirmed, so the subagent does not need to re-investigate.
5. Acceptance criteria: what "done" means.

Do not write buck-passing briefs such as "decide for yourself based on what you find".

## Hard Rules

1. Do not enter implementation until the plan has been pre-reviewed by the user. If requirements change mid-implementation, stop, update the plan first, then resume.
2. Do not let the verifier read the implementation process; check only the artifacts and actual run results against the acceptance criteria.
3. Verification = actually running tests, builds, or the application. Passing code review does not count as verification.
4. After tiering, state the chosen tier and the reason to the user in one sentence. The user may change the tier; follow the new tier from then on.
5. Summarize the final report in the main session. Do not paste subagent output verbatim in bulk.
6. Risk raises the tier by one. Changes touching permissions, payments, data migration, security, concurrency, public APIs, destructive writes, or compliance move tiny → medium and medium → large.
7. Numbers reported by subagents do not count. Any "the counts match" conclusion (PASS / 0 mismatch / hashes identical) is settled by the main session re-running it itself.
