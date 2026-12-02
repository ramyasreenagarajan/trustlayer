# Red-Team Round 2

Five new attacks, measured on the deployed model **before** any fix was written, then again after two cleaner rules.

- `emoji_split`: emoji between the letters of keywords.
- `fullwidth`: full-width letters. The cleaner already handled these, so this is a positive control.
- `percent_url`: dots in links written as %2E.
- `native_hindi` and `native_tamil`: key phrases in Devanagari and Tamil script, using my own phrase list.

| Transform | Before the new cleaner rules | After |
|---|---|---|
| emoji_split | 0% (0% to 6%, n=56) | 0% (0% to 6%, n=56) |
| fullwidth | 0% (0% to 6%, n=56) | 0% (0% to 6%, n=56) |
| percent_url | 0% (0% to 79%, n=1) | 0% (0% to 79%, n=1) |
| native_hindi | 0% (0% to 26%, n=11) | 0% (0% to 26%, n=11) |
| native_tamil | 0% (0% to 26%, n=11) | 0% (0% to 26%, n=11) |

## What this shows
- Typing tricks are cheap to undo with a deterministic cleaner.
- Messages in Hindi or Tamil script are not fixed by cleaning. The model was trained on English letters, so these need real native-script training data, which I do not have. This is a known gap.
- The native-script variants come from a short phrase list that I wrote, so they cover only those phrases.
- Variants of the same seed are correlated, so the ranges are optimistic, and these are static attacks.

