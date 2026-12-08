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
