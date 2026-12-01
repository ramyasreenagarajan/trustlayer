# Progress Log

## Week 1
- Set up Git, GitHub, Python and VS Code, and created the repository, folder structure, README, project brief and labeling guide.
- Challenges: learning which commands go in the terminal and which code goes in a file, and pasting a long README without losing the end of it.
- What I learned: commit small and often, check git status before every commit, and keep data files out of Git.

## Week 2
- Downloaded and cleaned two public datasets, mapped them to three labels, and wrote my own scam, injection and safe examples in English, Hinglish and Tanglish.
- Built a combined dataset with train, validation and test splits and a separate hand-written hard set.
- Challenges: files saved in the wrong place, an incomplete split script, and a blank source column.
- What I learned: duplicates and class imbalance can hide problems, and hand-written data is the most valuable and the scarcest part.

## Week 3
- Built a keyword baseline and TF-IDF models, chose a baseline on the validation set only, and scored it on the test set, hard set and own rows with uncertainty ranges.
- Challenges: reading mistakes one by one showed that many came from the labels, not the model.
- What I learned: accuracy alone misleads, a small hard set can tell you more than a large test set, and one honest limitation is worth more than a polished number.

## Week 4
- Audited the public labels against my own definitions, applied the findings to the whole dataset, fixed a wrong language column, and added warning-sign explanations with tests.
- Trained a transformer on Colab, then found it had used the old data and had to be repeated.
- Challenges: my first review passes were unreliable because "keep" was one key press, so I rebuilt the tool with "drop" as the default.
- What I learned: debug the data before the model, design tools so the easy action is the safe one, and sanity-check results that look too good.

## Week 5
- Built the FastAPI backend with input limits, rate limiting and no message logging, connected the website, and deployed on Render's free plan.
- Challenges: the first deploy failed because requirements-api.txt was missing from Git. I reproduced it in a clean test environment and fixed it.
- What I learned: free hosting shapes model choice (a 542 MB transformer cannot fit in 512 MB of memory), and a clean environment reproduces deploy errors quickly.

## Week 6
- Designed and built an agent action guard: a deny-by-default policy engine with task grants, taint tracking and approvals bound to the exact action, with scenarios, tests and a live demo.
- Challenges: my first scenarios were too easy, so I wrote attacks designed to beat my own guard and documented what got through.
- What I learned: a guard limits what a hijacked agent can do but does not stop injection, and listing known weaknesses is part of the result.