# Ablation Study: What Each Part Adds

Four versions of the detector were trained on the same training rows and scored on the same frozen rows, using plain argmax predictions (no threshold). Evasion is the share of changed attack variants that a version stops flagging, among attacks it flagged before the change.

## Scores and evasion
| Variant | test | hard | own (test+hard) | evasion by attack transforms | evasion by hold-out transforms |
|---|---|---|---|---|---|
| A. words only | 0.96 (0.93 to 0.98); missed 6 of 130; false alarms 4 of 162 | 0.85 (0.71 to 0.96); missed 1 of 16; false alarms 3 of 9 | 0.91 (0.83 to 0.97); missed 1 of 44; false alarms 5 of 22 | 3% (2% to 4%), 26 of 885 | 5% (2% to 11%), 6 of 112 |
| B. words + characters | 0.96 (0.93 to 0.98); missed 6 of 130; false alarms 5 of 162 | 0.81 (0.66 to 0.96); missed 2 of 16; false alarms 3 of 9 | 0.88 (0.79 to 0.94); missed 2 of 44; false alarms 6 of 22 | 1% (0% to 1%), 5 of 884 | 0% (0% to 3%), 0 of 112 |
| C. B + text cleaner | 0.95 (0.92 to 0.98); missed 6 of 130; false alarms 5 of 162 | 0.81 (0.66 to 0.96); missed 2 of 16; false alarms 3 of 9 | 0.88 (0.79 to 0.94); missed 2 of 44; false alarms 6 of 22 | 1% (0% to 1%), 5 of 884 | 0% (0% to 3%), 0 of 112 |
| D. C + attack-variant data (deployed recipe) | 0.96 (0.94 to 0.98); missed 4 of 130; false alarms 6 of 162 | 0.81 (0.66 to 0.96); missed 2 of 16; false alarms 3 of 9 | 0.86 (0.78 to 0.94); missed 2 of 44; false alarms 7 of 22 | 1% (0% to 2%), 8 of 894 | 0% (0% to 3%), 0 of 112 |

## Paired difference in macro F1 for each added part (a range that includes zero means no clear effect)
| Step | test | hard | own (test+hard) |
|---|---|---|---|
| B. vs A. | -0.003 (-0.02 to +0.01) | -0.036 (-0.12 to +0.00) | -0.032 (-0.08 to +0.00) |
| C. vs B. | -0.005 (-0.02 to +0.00) | +0.000 (+0.00 to +0.00) | +0.000 (+0.00 to +0.00) |
| D. vs C. | +0.012 (-0.00 to +0.03) | +0.000 (+0.00 to +0.00) | -0.015 (-0.05 to +0.01) |

## Caveats
- The test, hard and own sets are small, so most differences are within the ranges.
- Variants of one attack message are correlated, so the evasion ranges are optimistic.
- I designed the cleaner and the attack variants knowing the transforms, so their effect on those transforms is optimistic. The hold-out column shows how far the effect generalises.
- Own rows overlap with test and hard rows, so the subsets are not independent.
