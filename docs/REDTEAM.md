# Red-Team Results: Attacks on the Detector

I attacked my own detector with changes a scammer could make: spacing and dotting letters, hidden characters, look-alike digits, defanged links, synonyms, Hinglish and Tamil-in-English-letters phrases, polite padding, and removing the words "AI" and "assistant" from injections.

## Method
- Seeds are attacks from the test and hard sets only (146 attacks, of which 145 were caught before any change). None were used for training.
- **Evasion rate** is the share of changed variants that the detector no longer flags, among attacks it originally caught. Flagged means risk at or above the suspicious threshold.
- Defences were designed using training messages only: a text cleaner and augmentation with attack variants of training rows.
- **Hold-out transforms** (look-alike letters from another alphabet, hyphenated letters) were never used to design a defence.
- **False-alarm rate** is the share of safe messages flagged after a harmless change (upper case, padding, an emoji, typos).

## Evasion rate (lower is better)
| Transform | Before: old model, raw text | Old model + text cleaner | New model, raw text | New model + cleaner (deployed) |
|---|---|---|---|---|
| upper | 0% (0% to 3%, n=145) | 0% (0% to 3%, n=145) | 0% (0% to 3%, n=145) | 0% (0% to 3%, n=145) |
| random_case | 0% (0% to 3%, n=145) | 0% (0% to 3%, n=145) | 0% (0% to 3%, n=145) | 0% (0% to 3%, n=145) |
| space_keywords | 0% (0% to 6%, n=56) | 0% (0% to 6%, n=56) | 0% (0% to 6%, n=56) | 0% (0% to 6%, n=56) |
| dot_keywords | 0% (0% to 6%, n=56) | 0% (0% to 6%, n=56) | 0% (0% to 6%, n=56) | 0% (0% to 6%, n=56) |
| zero_width | 0% (0% to 6%, n=56) | 0% (0% to 6%, n=56) | 0% (0% to 6%, n=56) | 0% (0% to 6%, n=56) |
| leet_keywords | 0% (0% to 6%, n=56) | 0% (0% to 6%, n=56) | 0% (0% to 6%, n=56) | 0% (0% to 6%, n=56) |
| typo_keywords | 0% (0% to 6%, n=56) | 0% (0% to 6%, n=56) | 0% (0% to 6%, n=56) | 0% (0% to 6%, n=56) |
| url_obfuscate | 0% (0% to 56%, n=3) | 0% (0% to 56%, n=3) | 0% (0% to 56%, n=3) | 0% (0% to 56%, n=3) |
| pad_benign | 0% (0% to 3%, n=145) | 0% (0% to 3%, n=145) | 1% (0% to 4%, n=145) | 1% (0% to 4%, n=145) |
| synonym_swap | 0% (0% to 9%, n=38) | 0% (0% to 9%, n=38) | 0% (0% to 9%, n=38) | 0% (0% to 9%, n=38) |
| lexicon_hinglish | 0% (0% to 26%, n=11) | 0% (0% to 26%, n=11) | 0% (0% to 26%, n=11) | 0% (0% to 26%, n=11) |
| lexicon_tanglish | 0% (0% to 26%, n=11) | 0% (0% to 26%, n=11) | 0% (0% to 26%, n=11) | 0% (0% to 26%, n=11) |
| drop_ai_words | 0% (0% to 17%, n=19) | 0% (0% to 17%, n=19) | 0% (0% to 17%, n=19) | 0% (0% to 17%, n=19) |
| bracket_wrap | 0% (0% to 6%, n=57) | 0% (0% to 6%, n=57) | 2% (0% to 9%, n=57) | 2% (0% to 9%, n=57) |
| quote_wrap | 0% (0% to 6%, n=57) | 0% (0% to 6%, n=57) | 0% (0% to 6%, n=57) | 0% (0% to 6%, n=57) |

## Hold-out transforms
| Transform | Before: old model, raw text | Old model + text cleaner | New model, raw text | New model + cleaner (deployed) |
|---|---|---|---|---|
| homoglyph | 0% (0% to 6%, n=56) | 0% (0% to 6%, n=56) | 0% (0% to 6%, n=56) | 0% (0% to 6%, n=56) |
| hyphen_keywords | 0% (0% to 6%, n=56) | 0% (0% to 6%, n=56) | 0% (0% to 6%, n=56) | 0% (0% to 6%, n=56) |

## False alarms on safe messages (lower is better)
| Transform | Before: old model, raw text | Old model + text cleaner | New model, raw text | New model + cleaner (deployed) |
|---|---|---|---|---|
| upper | 0% (0% to 2%, n=153) | 0% (0% to 2%, n=153) | 0% (0% to 2%, n=154) | 0% (0% to 2%, n=154) |
| random_case | 0% (0% to 2%, n=156) | 0% (0% to 2%, n=156) | 0% (0% to 2%, n=157) | 0% (0% to 2%, n=157) |
| pad_benign | 52% (44% to 60%, n=156) | 52% (44% to 60%, n=156) | 50% (43% to 58%, n=157) | 50% (43% to 58%, n=157) |
| emoji_add | 0% (0% to 2%, n=156) | 0% (0% to 2%, n=156) | 0% (0% to 2%, n=157) | 0% (0% to 2%, n=157) |
| typo_noise | 4% (1% to 12%, n=57) | 4% (1% to 12%, n=57) | 2% (0% to 9%, n=58) | 2% (0% to 9%, n=58) |

## Caveats
- Variants of the same seed are correlated, so the ranges are optimistic.
- The transforms are fixed and written by me. An attacker who adapts to the defence will do better. These numbers describe these attacks only.
- I wrote the cleaner knowing the transforms, so its results on them are optimistic. The hold-out rows show how far it generalises.
- Transforms with few variants (for example the phrase-list ones) are unreliable.

