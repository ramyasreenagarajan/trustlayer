# Model Decision

The deployed model uses TF-IDF features (words and characters) with a calibrated linear SVM, a text cleaner, and hand-written warning-sign rules.

## Why not a transformer
- The free host has 512 MB of memory, and the multilingual DistilBERT model I trained earlier was about 542 MB on disk, so it would not fit without a smaller build.
- My only transformer run (DistilBERT, validation macro F1 0.967 against 0.948 for the SVM, both on the validation set from before the label audit) was exploratory. I did not repeat it on the audited data, so I make no claim that a transformer is better or worse.

## What each part of the deployed recipe adds
Measured separately in [ABLATION.md](ABLATION.md).

## What would change my mind
A smaller transformer that fits the free host and is clearly better on the hard set and my own messages, with a paired range that excludes zero.