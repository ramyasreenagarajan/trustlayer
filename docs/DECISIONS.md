# Decision Log

Decisions made after seeing results are marked **post hoc**, so nobody mistakes them for pre-registered rules.

## 2026-12-12 (post hoc): "Likely scam" threshold floor
After a rebuild, the attack threshold fell to 0.425 and an honest delivery notice was labelled "Likely scam". The rule for the attack threshold now has a floor of 0.5, so that "Likely scam" means at least a 50% estimated risk. This was decided after seeing the results above.

## Reproducibility rule (written before running)
Two consecutive rebuilds from the same data and code must give predicted probabilities that differ by less than 0.000001 on the test and hard rows. If they differ more, I will fix the randomness (a fixed random state) before making any claim about results.

## Calibration rule (written before running)
The score is measured on the test set, which the model did not train on. If, in a band that has at least 15 messages, the observed attack rate differs from the average risk by more than 20 percentage points, the website will describe the score as "a ranking signal, not a probability". If every band with at least 15 messages is within 20 points, it may be described as roughly calibrated, with the caveat that the sets are small.

## Explanation study rule (written before running)
Five people each rate 10 messages. I will report the share of verdicts they judged right, the share of explanations they judged correct, and the average helpfulness, each with a 95% range. I will change at most two things because of the study, and each change needs a test. The study has few raters who are my friends, so it shows problems and does not prove quality.

If the delivery-notice test passes when the model is trained without augmentation, the padding augmentation is the suspected cause. I will make padding label-neutral (added to every class at the same rate) and keep the change only if the regression gate passes. Decided after seeing the failure, so it is post hoc.