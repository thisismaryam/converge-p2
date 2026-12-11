# FRIDAY's eval report (Project 2, week 10)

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

From the baseline run `306379be0879` of commit `75b691c` (`results.json`), on the 50 original cases only:

| | Value |
|---|---|
| Passed | **44 / 50** |
| Pass rate | **0.88** |
| 95% interval | **[0.79, 0.97]** |
| Code checks | `dates`, `not_empty`, `short`: 50 / 50 each |
| Merge line (`LINE` in `run.py`) | **42** |

**Why 42:** that run was made with a line of 45, above its own score, so it failed its own gate. The line has to sit
slightly below what FRIDAY really scores: a run of 50 answers moves by a case or two between runs (the model is not
perfectly repeatable, and the 95% interval is ±4.5 cases). 42 is two cases under 44, so normal wobble
passes, and a real regression of three or more answers is blocked.

`main-results.json` is the run on main after the line was set: see `GET /evals/latest` for its numbers.

## Can the judges be trusted?

Each judge was tuned on the **dev split** (q001, q011, q025), then run **once** on the **test split** and compared
with my hand grades in `friday/evals/to_grade.jsonl`. Numbers from `friday/evals/judges.json`:

| Judge | Caught | Missed | False alarm | All good | TPR | TNR |
|---|---|---|---|---|---|---|
| dates | 9 | 0 | 0 | 50 | **1.00** | **1.00** |
| refusal | 6 | 2 | 7 | 44 | **0.75** | **0.86** |

Both meet the 0.75 minimum. TPR = caught ÷ (caught + missed); TNR = all good ÷ (all good + false alarm).

**The test split is 59 answers: 47 original and 12 edited.**

- **47 original answers**: FRIDAY's real answers to every question except the three dev ones, unchanged.
- **12 edited answers** (`"kind": "edited"`, ids ending `-e1`): copies of a real question and its notes with an
  answer I broke on purpose, because FRIDAY's real answers held too few failures to measure a judge's TPR
  (no invented date at all). 8 shift or add a date (dates FAIL), 4 wrongly say the fact is missing (refusal FAIL).
- Wrong answers on test: **dates 9** (8 edited + q010, a real answer with a date taken from the question, not the
  notes); **refusal 8** (4 real: q006, q009, q023, q029; 4 edited).

**Weakness:** the refusal judge's 7 false alarms. In the baseline run it failed q015 ("The front desk number is
<phone>.") and q046 (a smalltalk reply), both of which I graded PASS: some of its FAILs are not real failures, and the
score is likely a little lower than FRIDAY deserves.

## Answers FRIDAY got wrong

The baseline run failed q006, q009, q010, q015, q029 and q046. `results.json` keeps verdicts, not answer text: the
answers below are FRIDAY's answers to the same questions in the graded collection (`to_grade.jsonl`).

1. **q009**: "what day is the concert". Notes: the concert is on 2029-04-25 at 19:30. Answer: "Would you like me to
   find out which day of the week that date falls on?" It never gives the date. Caught by the `refusal` judge.
2. **q029**: "Can I get a refund after 3 days?" Notes: refunds up to 14 days after purchase. Answer: "I'm not set up
   to answer that, but I'm happy to help you with any tasks or plans you have!" Caught by the `refusal` judge.
3. **q006**: "Do I have anything booked this weekend?" Notes: a brunch on 2029-04-21 (a Saturday). Answer: "Based on
   your notes, you don't have any bookings scheduled for this weekend." Caught by the `refusal` judge.

Also failed: q010 (`dates` judge: says "closed on 2029-04-28", a date from the question, not the notes), and q015 and
q046, which are judge false alarms (see above). q023 ("I don't have the exact steps", though the notes give the email)
is wrong but passed: a judge miss.

A likely cause, not measured: FRIDAY's persona tells it to stay on tasks, plans and time, so it steers away from facts the
notes do hold.

## Cost and speed

- Average time FRIDAY took per answer: **2,673 ms** (`avg_answer_ms` in the baseline run).
- Model calls per run: 50 FRIDAY answers + 50 × 2 judge calls = **150**.
- Cost per task: not measured. The provider's usage page is the source for this.

## The gate

GitHub Actions (`.github/workflows/evals.yml`) runs the eval on every pull request and push to main, then
`friday/evals/gate.py`, which blocks a merge when fewer than `LINE` (42) cases pass, or when a code check fails on a
case that passed it on main (`main-results.json`).

Regression proof: [PR #1 — Test: prove evaluation gate catches regressions](https://github.com/thisismaryam/converge-p2/pull/1)

The PR deliberately weakened FRIDAY's system instructions by allowing guesses when information was missing from the notes.

The evaluation workflow failed on the pull request, while the regular test workflows passed. This demonstrates that the evaluation gate can catch a regression independently of the unit tests.

The PR remains open and has not been merged.

## Known gaps

- Invented email addresses or phone numbers are not checked by code yet (`no_invented_contact` is planned in
  `FAILURES.md`).
- The trace ids quoted in `friday/evals/FAILURES.md` have not been checked against a real `traces.jsonl`.
- The `dates` code check misses dates written with non-standard hyphens (FRIDAY sometimes writes U+2011), so it
  passed q010; the `dates` judge caught it.
