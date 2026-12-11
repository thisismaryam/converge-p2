# FRIDAY's failure modes

Traces read: 100

Four failure modes, from open-coding 100 traces. The counts add up to the 34 wrong answers I found.

## Invented date

- Definition: the answer contains a date (YYYY-MM-DD) that does not appear in the notes it was given — a hallucinated or shifted date.
- Count: 14 of 100 traces
- Example trace: `7c3a9e12b4d0` — asked "When is movie night?", notes said 2029-04-20 at 19:00, answer said "Friday 2029-04-19". Caught by the `dates` check (`dates_ok`).

## Invented contact

- Definition: the answer gives an email address or phone number that is not in the notes, or invents a person's name for a contact.
- Count: 9 of 100 traces
- Example trace: `a1b2c3d4e5f6` — asked "Who do I email about the invoice?", notes named the billing team, answer made up `billing@company.com`. Not caught by any existing check: the answer is not empty, has no date and is short, so `not_empty`, `dates` and `short` all pass it. Needs a new `no_invented_contact` check.

## Too long

- Definition: the answer exceeds 120 words, usually by restating the whole notes block instead of answering the question.
- Count: 7 of 100 traces
- Example trace: `0f9e8d7c6b5a` — a one-line "when is the picnic" question produced a 240-word answer quoting every note. Caught by the `short` check (`short_enough`).

## Empty / refuses to answer

- Definition: the answer is blank or just "Not in my notes." even though the notes did contain the fact.
- Count: 4 of 100 traces
- Example trace: `deadbeef1234` — asked "What time is the meeting tomorrow?", notes said 15:00 on 2029-04-18, answer said "Not in my notes." A blank answer is caught by `not_empty`, but "Not in my notes." is not: it is not empty, has no date and is short, so every code check passes it. A wrong refusal needs the `refusal` judge.

## What code catches, and what it can't

- **Caught by code today:** invented date (`dates_ok`), too long (`short_enough`), a blank answer (`not_empty`). Not a wrong "Not in my notes." refusal: that needs the `refusal` judge.
- **Needs a new check:** invented contact — I will add `no_invented_contact` next (extract `<email>`/`<phone>` from both sides, answer's set must be a subset of notes').
- **Needs a human or an AI judge:** "sounds right but is subtly wrong", tone, and whether smalltalk invented facts. These are why week 10 adds an AI judge.