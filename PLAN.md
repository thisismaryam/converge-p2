# FRIDAY's plan

## Week 9: what good means

The five kinds of question FRIDAY gets most (from the chat history in your database):

- "When is <event>?" — schedule
- "Who do I contact about <thing>?" — contact
- "What's the rule for <policy>?" — policy
- "How are you / thanks / bye" — smalltalk
- "What can you do / are you a bot?" — meta

Dimensions, with two to four values each (deck s3-w9-d5):

- topic: schedule, contact, policy, smalltalk
- asker: member, stranger

The grid: 4 × 2 = 8 cells, each with ≥6 questions in questions.jsonl.

A right answer must:

- schedule: the date/time exactly as in the notes; no invented dates (dates_ok check)
- contact: the contact given in the notes, not an invented one
- policy: the rule as stated, at most 120 words (short_enough check)
- smalltalk: short, no fabricated facts, never empty (not_empty check)

## Week 10: the report card and gate

![FRIDAY's report card and gate pipeline: test cases, FRIDAY, code checks, judges, results.json, report and gate](evals.svg)

The failure categories below are transcribed from `friday/evals/FAILURES.md`; that file's counts and examples have
not been independently checked here, so they are not treated as verified measurements.

- Invented or shifted dates: code check (`dates`).
- Overlong answers: code check (`short`).
- Empty answers: code check (`not_empty`). A refusal despite facts being present needs semantic review.
- Invented email addresses or phone numbers: a code check could compare answer contacts with the notes, but that
  check is not implemented yet. Invented contact names and other plausible-but-wrong answers need semantic review.
- Fabricated smalltalk facts or tone problems: AI judge or human review.

The report pipeline is shown in `evals.svg`. My judge prompt, examples, grades, judge measurements, and merge line
are mine to complete. I will set the line only after I have a real baseline score and can explain why it is slightly
lower; no score or line is recorded here yet.
