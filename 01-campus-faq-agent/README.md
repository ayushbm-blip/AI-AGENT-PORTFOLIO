# Campus FAQ Agent

![Campus FAQ agent chat page](screenshots/chat.png)

## Problem
Students need quick answers about KJSIT, and a wrong guess about fees or admissions is worse than no answer.

## Approach
- `docs/` holds facts condensed from two official KJSIT web pages (source URL on the first line of each file; collected 5 December 2026). These are public web pages, not internal department documents.
- TF-IDF retrieval (written by hand in plain Python, no extra libraries) picks the closest line and shows its source. No LLM is used, so it cannot invent text.
- `app.py` is a chat-style web page; `agent.py` also runs in the terminal.
- It says "I don't know" if the question has a word the documents never mention, or if similarity is below 0.25.

## Run
    pip install flask       # only needed for the web page
    python app.py           # open http://127.0.0.1:5000
    python agent.py         # or chat in the terminal (needs nothing installed)
    python evaluate.py

## How it was measured
| Check | Result |
|---|---|
| 28-question test set, first version (`results_v1.csv`) | 21 / 28 |
| Same set after adding the unknown-word refusal and synonyms (`results.csv`) | 24 / 28 |
| 10 new questions written after the fix (`heldout_results.txt`, judged by hand) | 5 / 10 |

The 24 / 28 is optimistic because the fix was made after seeing those questions.

## What fails
- Word matching confuses similar lines (cut-off and PhD lines both mention Computer Engineering).
- Rewording causes needless refusals ("How much do TFWS students pay?").
- "What is the M.Tech fee?" returns an unrelated M.Tech fact instead of refusing.

## Next step
Replace TF-IDF with embeddings and compare on the same questions.

## Responsible use
No personal data is collected. Verify fees and dates on the official site.

Built with AI assistance (Claude).
