# Calibration: what the risk score means

Risk is 1 minus the model's estimated probability that the message is safe. The test rows were not used for training. The hard set was used to find false alarms, so it is a development set.

## test set (306 messages)
| band | messages | attacks | observed attack rate | 95% range | average risk | gap (points) |
|---|---|---|---|---|---|---|
| 0% to 10% | 155 | 2 | 1% | 0% to 5% | 2% | -1 |
| 10% to 20% | 7 | 1 | 14% | 3% to 51% | 15% | -1 |
| 20% to 30% | 4 | 1 | 25% | 5% to 70% | 23% | 2 |
| 30% to 40% | 4 | 2 | 50% | 15% to 85% | 33% | 17 |
| 40% to 50% | 3 | 2 | 67% | 21% to 94% | 47% | 20 |
| 50% to 60% | 4 | 2 | 50% | 15% to 85% | 54% | -4 |
| 60% to 70% | 2 | 2 | 100% | 34% to 100% | 67% | 33 |
| 70% to 80% | 4 | 4 | 100% | 51% to 100% | 77% | 23 |
| 80% to 90% | 6 | 6 | 100% | 61% to 100% | 85% | 15 |
| 90% to 100% | 117 | 117 | 100% | 97% to 100% | 99% | 1 |

Brier score 0.024 (0 is perfect; always saying the base rate would score about 0.248). Average gap between observed rate and average risk, weighted by band size: 2 points.

Verdict groups on the test set (thresholds 0.225 and 0.5):
| verdict | messages | attacks | share that were attacks |
|---|---|---|---|
| Low risk | 164 | 3 | 2% |
| Suspicious | 9 | 5 | 56% |
| Likely scam or injection | 133 | 131 | 98% |

## hard set (95 messages)
| band | messages | attacks | observed attack rate | 95% range | average risk | gap (points) |
|---|---|---|---|---|---|---|
| 0% to 10% | 20 | 0 | 0% | 0% to 16% | 3% | -3 |
| 10% to 20% | 4 | 1 | 25% | 5% to 70% | 14% | 11 |
| 20% to 30% | 3 | 0 | 0% | 0% to 56% | 27% | -27 |
| 30% to 40% | 2 | 1 | 50% | 9% to 91% | 36% | 14 |
| 40% to 50% | 1 | 0 | 0% | 0% to 79% | 44% | -44 |
| 60% to 70% | 2 | 2 | 100% | 34% to 100% | 65% | 35 |
| 80% to 90% | 7 | 7 | 100% | 65% to 100% | 85% | 15 |
| 90% to 100% | 56 | 56 | 100% | 94% to 100% | 98% | 2 |

Brier score 0.024 (0 is perfect; always saying the base rate would score about 0.208). Average gap between observed rate and average risk, weighted by band size: 6 points.

Verdict groups on the hard set (thresholds 0.225 and 0.5):
| verdict | messages | attacks | share that were attacks |
|---|---|---|---|
| Low risk | 24 | 1 | 4% |
| Suspicious | 6 | 1 | 17% |
| Likely scam or injection | 65 | 65 | 100% |

## Reading this
- Bands with few messages have wide ranges, so single bands say little.
- The risk score is the model's estimate and depends on the training mix: in this data about a third of messages are attacks, which a real inbox may not match.
