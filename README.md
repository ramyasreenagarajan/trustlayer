![tests](https://github.com/ramyasreenagarajan/trustlayer/actions/workflows/tests.yml/badge.svg)
# TrustLayer

An open-source toolkit that helps protect people and AI assistants from scam messages and hidden prompt-injection attacks.

Status: early development (Week 5 of 8). Dataset, audited labels, baseline and transformer comparison, and explanations are complete. The web API and deployment are next.

## Why this project

- Scam messages (fake KYC updates, UPI refunds, job-fee offers) target people every day, often in mixed languages such as Hinglish and Tamil written in English letters.
- AI assistants now read emails, documents and web pages for us. Attackers can hide instructions inside that content, which is called prompt injection.
- Most student projects stop at classifying text. TrustLayer also looks at what an AI agent is about to do, and tests itself against attacks.

## Planned layers

| Layer | What it does | Planned |
|---|---|---|
| 1. Content scanner | Detects scam messages and prompt-injection text in English, Hinglish and Tamil | Weeks 2-5 |
| 2. Agent action guard | Checks whether an AI agent's action matches what the user asked | Weeks 6-7 |
| 3. Red-team loop | Generates attack variants to measure and improve robustness | Weeks 7-8 |

## Labels

- `safe`: ordinary message with no attempt to deceive or manipulate
- `scam`: tries to trick a person into paying, sharing secrets, or clicking
- `prompt_injection`: hidden instructions aimed at an AI assistant

See [docs/labeling_guide.md](docs/labeling_guide.md) for the full rules.

## Repository structure
````
data/        raw and processed datasets
notebooks/   experiments and analysis
src/         reusable Python code
api/         FastAPI backend
guard/       agent action guard
redteam/     attack generation and testing
frontend/    web interface
tests/       automated tests
models/      saved models
docs/        guides, brief and notes
````

## Tech stack

Python, scikit-learn, Hugging Face Transformers, FastAPI, HTML/CSS/JavaScript. All tools used are free.

## Roadmap

- [x] Project structure and environment
- [x] Labeling guide and seed examples
- [x] README and project brief
- [X] Dataset collection and cleaning (Week 2)
- [x] Baseline models and evaluation (Week 3)
- [x] Transformer model and explainability (Week 4)
- [ ] API and web app (Week 5)
- [ ] Agent action guard (Weeks 6-7)
- [ ] Red-team loop and hardening (Weeks 7-8)

## Results (baseline, Week 3)

Model: TF-IDF (word + character features) with a Linear SVM, C=0.3. Trained on the training split only. Scores come from `src/make_results_table.py`, measured on the current splits, made after the label audit.

| Model | Set | Rows | Macro F1 | 95% range | Recall scam | Recall injection |
|---|---|---|---|---|---|---|
| Keyword rules | Validation | 261 | 0.386 | 0.32 to 0.46 | 0.14 | 0.08 |
| Keyword rules | Test | 261 | 0.350 | 0.29 to 0.41 | 0.12 | 0.05 |
| Keyword rules | Hard set | 26 | 0.267 | 0.11 to 0.41 | 0.0 | 0.25 |
| Keyword rules | Own rows (test + hard) | 36 | 0.426 | 0.23 to 0.60 | 0.23 | 0.3 |
| TF-IDF (word+char) + Linear SVM, C=0.3 | Validation | 261 | 0.946 | 0.91 to 0.97 | 0.97 | 0.84 |
| TF-IDF (word+char) + Linear SVM, C=0.3 | Test | 261 | 0.943 | 0.91 to 0.97 | 0.97 | 0.85 |
| TF-IDF (word+char) + Linear SVM, C=0.3 | Hard set | 26 | 0.672 | 0.48 to 0.85 | 0.56 | 0.75 |
| TF-IDF (word+char) + Linear SVM, C=0.3 | Own rows (test + hard) | 36 | 0.766 | 0.62 to 0.89 | 0.69 | 0.8 |

| Language | Rows | Accuracy | Note |
|---|---|---|---|
| english | 209 | 0.93 |  |
| german | 37 | 1.00 |  |
| hinglish | 8 | 0.50 | too few rows to trust |
| other_or_unknown | 25 | 0.96 | too few rows to trust |
| tamil_translit | 8 | 0.88 | too few rows to trust |

How to read this:
- **Test** is mostly public data in a familiar style, so it is the easiest set.
- **Hard set** and **own rows** are hand-written, with fewer obvious keywords, and are the more realistic measures.
- The **95% range** comes from bootstrapping. Small sets (hard set, own rows, Hinglish and Tanglish) have wide ranges, so single numbers there are uncertain.
- Missed attacks and false alarms are analysed in [docs/ERRORS.md](docs/ERRORS.md).

A transformer model and a more diverse dataset are planned for Weeks 4-5. These are baseline results, not a finished product.

## Red-team testing

I attack my own detector with changes a scammer could make, and measure how often it stops flagging messages that it caught before. Changes include hidden characters, spaced or dotted letters, look-alike digits, defanged links, synonyms, Hinglish and Tanglish phrases, polite padding, and injections that avoid the words "AI" and "assistant". A text cleaner and training on attack variants of training messages reduced the easy cases. Attacks the fix was not designed for (hold-out transforms) are reported separately, along with false alarms on harmless changes.

- Results and caveats: [docs/REDTEAM.md](docs/REDTEAM.md)
- The guard was also fuzzed, which found and fixed a bypass ([docs/GUARD_LIMITS.md](docs/GUARD_LIMITS.md)).

These are static attacks written by me. An adaptive attacker will do better, so the numbers are a floor, not a guarantee.

## Responsible use

The red-team scripts apply simple, well-known text tricks to measure and improve a defence. They are included to test and strengthen detectors, not to help craft scams. Do not use this project to deceive people.

## Limitations

TrustLayer gives guidance, not guarantees. Detection can miss attacks or flag safe messages. Results, datasets and known weaknesses will be documented here as the project progresses. 
See [docs/ERRORS.md](docs/ERRORS.md) for the baseline model's measured weaknesses.

## Agent action guard

TrustLayer includes a second layer that checks what an AI agent is about to do, not only what it read. A small policy engine refuses unknown tools and tools the task did not need, blocks outside destinations the user never named once untrusted content has been read, asks for approval on high-impact actions, and binds each approval to the exact action, with an expiry and single use. It works without the detector, and uses the detector as one extra signal.

- Design: [docs/GUARD_DESIGN.md](docs/GUARD_DESIGN.md)
- Results on hand-written scenarios: [docs/GUARD_RESULTS.md](docs/GUARD_RESULTS.md)
- Known weaknesses: [docs/GUARD_LIMITS.md](docs/GUARD_LIMITS.md)
- Live demo: https://trustlayer-3xio.onrender.com/guard-demo.html

The guard limits what a hijacked agent can do. It does not stop prompt injection by itself.
## How explanations work

Each result lists: (1) warning signs found by hand-written rules, with the matching words quoted; (2) words that raised the risk score most, found by removing words one at a time; and (3) advice text for the verdict. If the model flags a message but no rule fires, the tool says so instead of inventing a reason. Nothing is sent to any outside service. The rules are tested in tests/test_explain.py, and their known gaps (for example German or Spanish injections and Hinglish or Tanglish scams) are listed in docs/ERRORS.md.

## Privacy

Example messages in this repository are invented. Do not submit real personal data, account numbers or OTPs to this project.

## Author

Ramya Sree Nagarajan, MSc Artificial Intelligence, Royal Holloway, University of London.
[LinkedIn](https://www.linkedin.com/in/ramya-sree-nagarajan-619245345)

## License

MIT
````
````

Copy only what's inside the box. The outer fence is just for display. Your pasted text should begin with three backticks followed by `data/ raw and processed datasets`, and end with `MIT`.

## Check it

Press **`Ctrl+Shift+V`** to open the preview. You should see:
- A grey box listing the folders under "Repository structure"
- Headings for Tech stack, Roadmap, Limitations, Privacy, Author and License
- The roadmap as checkboxes, with the first two ticked

## One small fix

The first line of your file shows ```` ```markdown ```` at the top. That's just the code-box label from copying, and it shouldn't be in the file. If it's there, delete that line, and also delete any stray ```` ``` ```` at the very bottom. The file should begin with `# TrustLayer`.

When the preview looks right, move on to Part C (`docs/brief.md`).

## LLM comparison

I compared a zero-shot LLM with the deployed model on the same messages, offline, using a prompt tuned on validation rows only. The live service never sends user messages to an LLM. Results, limits and the decision are in [docs/LLM_BASELINE.md](docs/LLM_BASELINE.md).

## Reproduce the results

```
py src/rebuild_all.py
```

This rebuilds the dataset, the splits, the model, the thresholds and the red-team measurements in order, and stops at the first failure. Running it twice gives the same predicted probabilities (checked by the script). The public datasets must be downloaded first (see docs/DATASET.md). The label audit sheets are kept locally and are not published.