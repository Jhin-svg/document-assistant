# Results

Written by `python -m evaluation`. Don't edit it by hand.

## Checks

| Check | Result |
|---|---|
| Fake documents and answer key (`fakedocs.check`) | pass |
| Database, balances and rules (`database.check`) | pass |
| Reading the PDFs, and the 20 simple questions (`search.check`) | pass |
| Answer step, with scripted replies (`assistant.check`) | pass |
| Login and roles (`accounts.check`) | pass |
| Web pages (`web.check`) | pass |

## Search on harder questions

Written before seeing any result, and the search was never tuned on them. The PDF reader had one later fix, for misplaced commas and split Arabic words. It moved one question from first place to a lower one.

| Questions | Asked | Right clause first | In the top 3 |
|---|---|---|---|
| Typos | 6 | 67% | 83% |
| Very short | 6 | 67% | 83% |
| Bahraini Arabic | 6 | 83% | 100% |
| Mixed languages | 6 | 100% | 100% |
| **All** | 24 | 79% | 92% |

Not found in the top 3:

- wen is the rnet due evry month
- لوحة المحل

With 6 questions per group, one question is 17 points. Read the groups as hints.

## Can the similarity score say "no answer"?

We compared 64 questions that have an answer with 8 that don't.

- A cut-off that keeps every real question catches only 1 of the 8 without an answer.
- A cut-off that catches all 8 throws away 26 of the 64 real questions.

So the search uses no cut-off. Deciding that the answer isn't there needs something that reads the clauses.

## Written answers

This command doesn't test the real Claude model, because that needs an API key and costs money. [Written answers from the real model](live-answers.md) has the last run.
