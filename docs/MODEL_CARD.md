# Model Card: TrustLayer detector

**Model:** TF-IDF features (words and characters) with a calibrated linear SVM, plus a text cleaner and hand-written warning-sign rules. Numbers are in [SUMMARY.md](SUMMARY.md).

**Intended use:** help a person think twice about a message, and show which warning signs were found.

**Not intended for:** being the only basis for a decision, blocking messages automatically, or anything legal or financial.

**Training data:** the SMS Spam Collection (CC BY 4.0), deepset/prompt-injections (Apache 2.0), and my own invented examples. Public labels were audited against my definitions ([AUDIT.md](AUDIT.md)).

**Languages:** English is covered best. Hinglish and Tamil written in English letters have very little data. Messages in native script are not handled ([REDTEAM_ROUND2.md](REDTEAM_ROUND2.md)).

**Known weaknesses:** scams written as personal stories, honest messages that mention OTPs or urgency, and anything unlike the training data ([ERRORS.md](ERRORS.md)).

**Evaluation:** a test set, a hand-written hard set, a blind set written after the model was frozen, and red-team attacks ([BLIND_RESULT.md](BLIND_RESULT.md), [REDTEAM.md](REDTEAM.md)).

**Privacy:** messages are not stored by this application ([PRIVACY.md](PRIVACY.md)).