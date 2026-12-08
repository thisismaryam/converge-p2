# FRIDAY's report card and gate (Project 2, week 10)

The starter for Project 2, friday-w10. Copy these files into your new repo, next to the FRIDAY server you copied
from Project 1, and add the endpoints to your app:

```python
from friday.evals.api import router as evals_router
app.include_router(evals_router)
```

(Rewrite this page in your own words when you are done.)

## What is here

- `friday/evals/checks.py`: the code checks behind `POST /evals/check`, including `dates`.
- `friday/evals/judge.py`: the judges behind `POST /evals/judge`. `dates` is written for you; add your own.
- `friday/evals/stats.py`: the 95% interval and a judge's TPR and TNR.
- `friday/evals/run.py`: runs the test, writes `results.json` (the summary plus one entry per question).
- `friday/evals/gate.py`: the gate GitHub Actions runs after the eval.
- `friday/evals/api.py`: the endpoints, with the `Authorization` key check for the judge done for you.
- `friday/evals/judges.json`: your judges' counts on the test split you kept apart.
- `.github/workflows/evals.yml`: the eval gate workflow from the quest.
- `tests/test_report_card.py`: ready tests, red until the TODOs are filled in.

Every TODO names the lesson that teaches it. Copy your week 9 `questions.jsonl` over the example one.

## Run it

```
python -m pip install -r requirements.txt      # with uv: uv pip install -r requirements.txt
python -m pytest
python -m friday.evals.run --out results.json --fake
python -m friday.evals.gate results.json --main main-results.json
```

`python -m` runs a file inside the `friday` package; that is why `friday/__init__.py` and `friday/evals/__init__.py`
are here. After each merge, run the eval on main and commit the result as `main-results.json`: the gate compares
pull requests with it, and `GET /evals/latest` serves it, with the commit on main it tested.

`python -m friday.evals.run` without `--fake` asks your real FRIDAY: `ask_friday` in `run.py` sends FRIDAY's own
instructions (`SYSTEM` from your `server/tools.py`) and each case's `notes` to your model. A test case brings its
facts with it, so the run needs no database, no sign-in and no tools: only the model settings below.

## The model settings

FRIDAY and the judge read the same three settings as your Season 2 FRIDAY: `MODEL_BASE_URL` (the base address,
without `/chat/completions`), `MODEL_API_KEY` and `FRIDAY_MODEL`. They need a free-tier model key in three places:
your laptop, your host, and GitHub Actions (a laptop model can't be reached from GitHub's computers).
[The CI key guide](https://learn.crovenai.com/tools/friday-ci-key.html) shows each step.
