# Runbook

## Is it up?
- `https://trustlayer-api-ahca.onrender.com/health` should return `{"status":"ok"}`.
- `/version` shows the deployed model, and `/stats` shows counts since the last restart. Neither shows any message.
- `py src/live_test.py https://trustlayer-api-ahca.onrender.com` tests speed, input checks and the rate limit.

## Free-plan behaviour (as documented by the host at the time of writing; check its documentation)
- The service sleeps after about 15 minutes without visitors, and waking takes up to a minute.
- Monthly free instance hours are limited, so no "keep awake" pinger is used.
- Files written on the server disappear on restart, which is why nothing is stored.

## Settings
| Name | Meaning |
|---|---|
| `PYTHON_VERSION` | Python used on the server. It must match the one used to build the saved model. |
| `RATE_LIMIT` | Checks allowed per visitor per minute |
| `ALLOWED_ORIGINS` | Websites allowed to call the API, with no trailing slash |

## Deploy
Push to `main`. The host redeploys on its own. CI must be green first (see the Actions tab).

## Roll back a bad change
```
git log --oneline -5
git revert <bad commit> --no-edit
git push
```
The host redeploys the reverted code. Never rewrite history on `main`.

## Model rebuild
`py src/extend_train.py`, `py -m redteam.augment`, `py src/build_robust.py`, `py src/tune_thresholds.py`, `py src/eval_deployed.py`, `py -m redteam.evaluate --name v11 --normalize`, `py src/gate.py`. Deploy only if the gate passes.

## If memory is exceeded
Run `py src/measure_model.py`. Shrink the model (fewer features) and rebuild.