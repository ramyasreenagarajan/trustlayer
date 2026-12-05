# Release Notes: v1.1.0

All numbers below were produced by scripts in this repository.

## What changed
- 0 new training messages (validation, test and hard splits are identical to v1.0, so the scores are comparable).
- The changes follow [V1_1_PLAN.md](V1_1_PLAN.md).

## v1.0 vs v1.1 on the frozen splits
| Set | Attacks caught (v1.0) | Attacks caught (v1.1) | Safe flagged (v1.0) | Safe flagged (v1.1) |
|---|---|---|---|---|
| test | 129/130 | 128/130 | 10/162 | 11/162 |
| hard | 16/16 | 15/16 | 4/9 | 4/9 |
| own (test+hard) | 44/44 | 43/44 | 9/22 | 10/22 |

Regression gate: passed. See [src/gate.py](../src/gate.py).

## Still true
- Small sets mean wide ranges. Hinglish, Tanglish and native-script coverage is thin.
- The red-team and guard scenarios are static and written by me.
