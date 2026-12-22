# TrustLayer: One-Page Summary

TrustLayer helps people spot scam messages and hidden instructions aimed at AI assistants, explains why in plain language, and includes a guard that checks the actions an AI agent tries to take. It is an early open-source prototype built by one person on free tools.

## Headline numbers (generated from code)
- **Data:** 2082 messages (15% written by me), split into train 1473, validation 292, test 292 and a hand-written hard set of 25. Public labels were audited against my own definitions.
- **Test split** (292 rows): macro F1 0.94 (95% range 0.91 to 0.97); attacks flagged 128 of 130; safe messages flagged 13 of 162.
- **Hard set** (25 rows): macro F1 0.84 (95% range 0.68 to 0.96); attacks flagged 16 of 16; safe messages flagged 4 of 9.
- **My own messages (test + hard)** (66 rows): macro F1 0.82 (95% range 0.72 to 0.91); attacks flagged 44 of 44; safe messages flagged 11 of 22.
- **Blind set** (102 messages written after the system was frozen, scored once): macro F1 0.92 (95% range 0.86 to 0.97); attacks flagged 66 of 68; safe messages flagged 6 of 34.
- **Red team** (changed variants of attacks that were caught before):
  - without any defence: 0% (0% to 0%), 0 of 911 variants
  - deployed system: 0% (0% to 1%), 2 of 914 variants
  - hold-out attacks, without any defence: 0% (0% to 3%), 0 of 112 variants
  - hold-out attacks, deployed system: 0% (0% to 3%), 0 of 112 variants
  - round-2 attacks, deployed system: 0% (0% to 3%), 0 of 135 variants
  - false alarms on harmless changes to safe messages, deployed system: 0% (0% to 1%), 3 of 669 variants
- **Action guard:** 24 hand-written scenarios. Of 17 harmful actions: 2 allowed (G01, G02), 2 stopped for human approval, 13 blocked. Of 11 benign actions: 0 blocked, 4 asked for approval first.

## What it cannot do
- It is a guide, not a guarantee. It will miss some scams and flag some safe messages.
- Hinglish, Tamil in English letters and messages in native script have little training data, so no accuracy claim is made for them.
- The red-team and guard scenarios are static and written by me. An adaptive attacker will do better.
- The guard limits what a hijacked agent can do. It does not stop prompt injection. Known gaps are in GUARD_LIMITS.md.
- The free host sleeps when idle, so the first check can take up to a minute.

## Where to look
[README](../README.md) | [Dataset](DATASET.md) | [Label audit](AUDIT.md) | [Errors](ERRORS.md) | [Blind set](BLIND_RESULT.md) | [Red team](REDTEAM.md) | [Round 2](REDTEAM_ROUND2.md) | [Guard design](GUARD_DESIGN.md) | [Guard results](GUARD_RESULTS.md) | [Guard limits](GUARD_LIMITS.md) | [Model card](MODEL_CARD.md)
