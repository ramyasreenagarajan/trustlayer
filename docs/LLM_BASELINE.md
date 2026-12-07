# LLM Baseline vs TrustLayer

A zero-shot LLM with a fixed prompt was scored offline on [rows] invented or public messages ([sets]). The prompt was tuned on validation rows only and then frozen. These messages were not sent from the live service, and the live service never sends user messages to an LLM.

(paste the main table from llm_compare.py here)

What this shows: (3 sentences from the real output, with counts and ranges)

Decision: (one sentence applying the rule you wrote on Day 1)

Limits: one model, one prompt, a free-tier model that may change without notice, and small sets, so the ranges are wide.