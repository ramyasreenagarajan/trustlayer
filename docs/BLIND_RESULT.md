# Blind Set Result

102 messages written after the system was frozen ([freeze.json](../models/deploy/freeze.json)) and scored once. Nothing was tuned afterwards. The file is [data/blind/blind_set.csv](../data/blind/blind_set.csv).

| Rows | Macro F1 | 95% range | Attacks flagged | Safe messages flagged |
|---|---|---|---|---|
| 102 | 0.919 | 0.862 to 0.967 | 66 of 68 | 6 of 34 |

Frozen system matches the files scored: yes.
Date: 2026-12-14.

With a set this small the range is wide, and messages written by one person (plus two friends) are not a random sample of what people receive. Later runs on this file are not blind, because I read the mistakes.
