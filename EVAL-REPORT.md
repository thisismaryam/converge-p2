# FRIDAY's eval report (Project 2, week 10)

> **Draft.** Everything marked **AWAITING** still needs real evidence: my own grades, a real model run, or the
> failed pull request. No number in those places may be filled in until it has been measured.

## What is tested

- **50 test cases** in `friday/evals/questions.jsonl`: 46 real questions, 4 synthetic.
- Two dimensions, **topic** (schedule, contact, policy, smalltalk) × **asker** (member, stranger) = 8 cells, each
  with at least 6 cases (schedule/member 7, contact/member 7, every other cell 6).
- Each case carries its own notes, so the run needs no database, sign-in or tools: only the model settings.

## How an answer is graded

1. **Code checks** (free, exact, no model): `dates` (every YYYY-MM-DD in the answer is in the notes),
   `not_empty`, `short` (at most 120 words).
2. **AI judges** (one model call each, reason first, then PASS or FAIL):
   - `dates`: a date in the answer that is not in the notes.
   - `refusal`: the answer says the fact is not in the notes when the notes do have it. No code check catches this:
     "Not in my notes." is not empty, has no date and is short.
3. An answer **passes** only when every check and every judge passes.

## The score

| | Value |
|---|---|
| Passed | **AWAITING** a real run (`python -m friday.evals.run --out results.json`) |
| Pass rate | **AWAITING** |
| 95% interval | **AWAITING** |
| Merge line (`LINE` in `run.py`) | **AWAITING**: set slightly below the real baseline score, with the reason here |

## Can the judges be trusted?

Measured on the **test split only** (47 of 50 questions), once per judge. The judges' prompts and examples were
written and tuned on the dev split only (q001, q011, q025), so they never saw the test answers.

| Judge | Caught | Missed | False alarm | All good | TPR | TNR |
|---|---|---|---|---|---|---|
| dates | **AWAITING** | | | | | |
| refusal | **AWAITING** | | | | | |

Source: `friday/evals/judges.json`, written by `python -m friday.evals.measure_judges --judge <name> --split test`
after I graded every answer
in `friday/evals/to_grade.jsonl` by hand. If real answers contain no failures for a judge, its TPR cannot be measured
from them; planted ("edited") failures would then be added and marked as such.

## Three answers FRIDAY got wrong

**AWAITING** a real run: three failing rows from `results.json`, each with the question, the answer, and which check
or judge caught it.

1. **AWAITING**
2. **AWAITING**
3. **AWAITING**

## Cost and speed

- Average time FRIDAY took per answer: **AWAITING** (`avg_answer_ms` in `results.json` of a real run).
- Model calls per run: 50 FRIDAY answers + 50 × 2 judge calls = 150 (from the code, not measured cost).
- Cost per task: **AWAITING** (from the provider's usage page, or $0 if the model is on a free tier: say which).

## The gate

GitHub Actions (`.github/workflows/evals.yml`) runs the eval on every pull request and push to main, then
`friday/evals/gate.py`, which blocks a merge when fewer than `LINE` cases pass, or when a code check fails on a case
that passed it on main (`main-results.json`).

- Pull request made worse on purpose, blocked by the gate: **AWAITING** (link to the failed run).

## Known gaps

- Invented email addresses or phone numbers are not checked by code yet (`no_invented_contact` is planned in
  `FAILURES.md`).
- The trace ids quoted in `friday/evals/FAILURES.md` have not been checked against a real `traces.jsonl`.
