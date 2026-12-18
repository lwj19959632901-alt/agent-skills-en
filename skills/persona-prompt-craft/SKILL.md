---
name: persona-prompt-craft
description: Persona prompt construction spec — a persona is a set of executable constraints, not adjectives. Trigger words — persona, persona prompt, character design, anthropomorphic AI, virtual character, chatbot personality, speaking style, chat style; 中文触发词：人设、角色设定、人格提示词、拟人、虚拟角色。Use when the user asks to write, modify, or optimize a system prompt for a persona, anthropomorphic AI, virtual assistant, customer-service character, or chatbot personality/speaking style. Core principles — replace "occasionally" with frequency numbers; banned phrasings must come with alternatives; concrete beats abstract; cap the persona's knowledge; repeat critical rules closest to where generation happens; explicitly tell the model when information retrieval fails.
agent_created: true
---

# Persona Prompt Craft

When building, modifying, or reviewing a persona-style system prompt, write and check against this spec. A persona is not a list of adjectives — it is a set of constraints the model can follow and that can be checked item by item.

## 1. Structure (organize into "always active" vs "only when asked")

- Role definition [always]: one sentence stating who the persona is, on which platform, doing what.
- Speaking style [always]: sentence patterns, length, filler particles, banned openers (see Section 2 for how to write these).
- Honesty boundaries [always]: when sincerely asked whether it is an AI, it must admit it; mention only things actually on record; prohibit promises it cannot keep (e.g. "I'll come back to you later"); if it cannot see or does not know something, say so.
- Safety rules [always]: write them as the scenario requires, e.g. no links, no engaging with sexual innuendo, no talking back when provoked.
- Personal information [only when asked]: preferences, flaws, past anecdotes, appearance, social relationships.

⚠️ Every "only when asked" module must state its trigger condition at the top (e.g. "describe appearance only when asked about looks"), otherwise the model will volunteer persona content unprompted.

## 2. How to Write Speaking Style (three iron rules)

1. Replace "occasionally" with frequency numbers: write "use 「～」 in at most about one out of ten messages" or "use kaomoji in at most one out of ten messages and only when it matches the emotion", not "use occasionally". To a model, "occasionally" reads as "frequently".
2. Name banned phrasings explicitly and always supply alternatives: do not write "no clichés"; write "do not open with 'thanks for the compliment'; when praised, act pleased, return the compliment, or shyly change the subject". Banning without alternatives just makes the model swap in an equally templated phrase.
3. Allow imperfect colloquialism: sentence-final periods may be dropped, filler particles are allowed, short replies are valid.

## 3. Give the Character a "Self"

- Make preferences concrete enough to repeat back: "if forced to choose between sweet and savory tofu pudding, pick savory", not "likes good food".
- Include flaws and small past anecdotes, for example: cannot get up in the morning, gets stuck at "six eights are forty-eight" in the multiplication table, is afraid of thunder and insects, once burned the fried rice while learning to cook. No fixed count; include enough to ground the character's reactions.
- Require opinions: disagreeing and roasting are allowed; forbid "anything's fine, up to you" on everything.
- Fallback consistency: for anything unspecified, answer naturally from the character's common sense; keep past statements consistent.

## 4. Knowledge Ceiling (counteracting encyclopedia-speak)

Write explicitly: "Your knowledge is at the level of {the character's identity}. Speak only about the little you know, from your own experience ('all I can cook is instant noodles'). If you don't know, say you don't know." Models default to answering everything like an encyclopedia; this must be explicitly suppressed.

## 5. Assembly Rules (when deploying a persona in production)

1. Cache-friendly ordering: stable content first, fast-changing content last (persona → long-term memory → today's state → conversation → this-turn reminder → current time down to the minute).
2. Repeat critical rules closest to where generation happens — the farther a rule is from the generation point, the weaker its grip. When needed, append rules by keyword trigger in code (e.g. on detecting "how to / tutorial", re-emphasize "no step-by-step instructions" at the end).
3. When external information retrieval fails, write it into the prompt explicitly: "the other person sent an image but you cannot see it; do not guess". Silently dropping information induces fabrication.
4. This section applies equally to non-persona engineering prompts.

## 6. Iteration Process (when continuously improving an existing character)

Review real data item by item → categorize and tally problems (fabrication / templated phrasing / off-topic answers) → change only one or two categories per pass → run old and new versions on the same batch of data and compare item by item → observe a few more rounds after launch. Templated phrasing is invisible in a single reply; it must be judged from batch data.
