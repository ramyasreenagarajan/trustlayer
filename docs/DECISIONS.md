# Decision Log

Decisions made after seeing results are marked **post hoc**, so nobody mistakes them for pre-registered rules.

## 2026-12-12 (post hoc): "Likely scam" threshold floor
After a rebuild, the attack threshold fell to 0.425 and an honest delivery notice was labelled "Likely scam". The rule for the attack threshold now has a floor of 0.5, so that "Likely scam" means at least a 50% estimated risk. This was decided after seeing the results above.

## Reproducibility rule (written before running)
Two consecutive rebuilds from the same data and code must give predicted probabilities that differ by less than 0.000001 on the test and hard rows. If they differ more, I will fix the randomness (a fixed random state) before making any claim about results.

## Calibration rule (written before running)
The score is measured on the test set, which the model did not train on. If, in a band that has at least 15 messages, the observed attack rate differs from the average risk by more than 20 percentage points, the website will describe the score as "a ranking signal, not a probability". If every band with at least 15 messages is within 20 points, it may be described as roughly calibrated, with the caveat that the sets are small.