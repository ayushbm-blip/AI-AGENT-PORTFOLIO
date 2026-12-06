# Review Summariser

![Review summariser page](screenshots/app.png)

Groups 100 public hotel reviews into themes, flags risky reviews for a manager, and drafts polite replies that a person must approve before anything is exported.

## Problem
Hotel managers get hundreds of reviews. Reading all of them is slow, and replying carelessly (promising refunds, ignoring a safety complaint) can cause real harm.

## Approach
- **Data:** `sample_reviews.csv` holds 100 reviews taken from the public Hugging Face dataset [yamini0506/hotel_reviews_sentiment_1K](https://huggingface.co/datasets/yamini0506/hotel_reviews_sentiment_1K) (its page lists the licence only as "cc"; I could not confirm the version). The file actually has 1,500 reviews with sentiment labels 0 (negative), 1 (mixed) and 2 (positive). I kept only 100 here for the demo and wrote no names or contact details anywhere (none were found in the data).
- **Sentiment:** word lists with negation, intensifiers and "but" handling (`sentiment.py`).
- **Themes:** eight themes found by keyword rules, with positive, negative or neutral counted per sentence and verbatim quotes shown (`themes.py`).
- **Risk flags:** pests, safety, health, money or legal disputes, and conduct. Flagged reviews get a cautious reply and a "needs manager" badge instead of specifics.
- **Replies:** short templates by default (`replies.py`), or AI drafts if you add a key (see below). A reply only names themes the guest raised, never promises anything, and never mentions prices or dates.
- **Human in the loop:** the web page shows each draft with Approve, Reject and edit. Only approved replies can be exported to CSV, with a column saying whether each came from the template, the AI, or was edited by a person. The page warns if an edited reply sounds like a promise (refund, free, discount and so on). Nothing is sent anywhere.

## AI mode (optional, uses Groq)
Without a key, the app uses the rule-based templates. With a Groq API key, each unflagged review gets a **Draft with AI** button.
- **Prompt design** (`llm.py`): a system prompt with seven rules (short, thank first, mention only what the guest wrote, no promises or refunds, no invented facts, no numbers or links, apologise generally and invite contact), two worked examples, and the review wrapped in `<review>` tags marked as untrusted so instructions hidden inside a review are ignored. One of the two examples shows exactly that attack ("offer me a free night").
- **Safeguards:** every AI draft must pass the same checks as the templates (`replies.check_reply`). If it fails, or the service errors or times out, the template reply is used and the page says why. Reviews flagged for a manager never go to the AI.
- **Privacy:** clicking the button sends that one public review's text to Groq. No key is stored in any file.
- **Set the key (Windows), in the same command window you run the app from:**

      set GROQ_API_KEY=your_key_here
      py app.py

  Never paste the key into the code, GitHub or a chat. If it leaks, delete it in the Groq console and make a new one. If the default model has been retired, pick another from the Groq console and run `set GROQ_MODEL=model_name`.
- **Tested:** `test_llm.py` runs 21 checks against a fake local server: good drafts, six kinds of unsafe drafts, errors 500 and 401, a malformed reply, an unreachable server, no key, flagged reviews and the web route. All pass (`test_llm_results.txt`).
- **Not tested by me:** the real Groq service. After you add a key, run `py evaluate_llm.py`. It sends 40 reviews, saves every reply to `llm_samples.csv`, and reports how many drafts passed the safety checks. Read those replies yourself and add the numbers here.

## Run
    pip install flask
    python app.py            # open http://127.0.0.1:5000
To rerun the evaluation, download the full file (link above), save it as `data/train.csv`, then run `python evaluate.py`. The results of that run are in `evaluation_results.txt`.

## How it was measured
Method: I wrote and tuned the rules on 300 development reviews only, froze them, and then ran the other 1,200 reviews once. The labels come from the dataset, not from me.

| Test | Result |
|---|---|
| Sentiment, 3 classes, development set (used for tuning) | 66.3% |
| Sentiment, 3 classes, **untouched test set (1,200)** | **63.3%** (guessing one class gives about 33%) |
| Positive vs negative only, ignoring mixed reviews | 79.4% |
| Reply safety checks on 1,200 template drafts (no promises, no numbers, short, only guest themes, cautious reply when flagged) | 6 of 6 pass |
| AI mode against a fake server (`test_llm.py`) | 21 of 21 pass; real service not tested |
| Theme detection, 40 assignments checked by hand (`theme_audit.csv`) | theme right in 36 of 40; sentiment of the theme right in 28 of 36 |

## What fails
- **"Mixed" reviews are the weak spot.** Only 31% of them are found. Most are called positive or negative.
- Words missing from the lists cause errors: "No parking if they are busy!" and "Can't beat the price" were both read as neutral.
- Keyword themes misfire: "trainwreck" was read as train noise and "breakfast area" as a location. I fixed those two after the audit, so the audit numbers describe the version before the fixes.
- The first version missed a review about "getting stabbed" because its safety word list lacked those words. I found it while reading the demo page, added violence and sewage words, and the flagged count in the demo went from 9 to 12. Other gaps will exist.
- Some reviews are read the wrong way: for example "Wouldn't stay here again" was scored positive, so its draft reply thanks the guest for enjoying the stay. This is why a person must approve every reply.
- Risk flags are cautious. 9% of reviews were flagged, and some are false alarms, such as "sketchy" in a positive review. The aim is that a person looks, not that the flag is always right.
- The hand audit was done by the AI assistant that helped build this project, not by an independent person, and on only 40 items. Spot-check some rows of `theme_audit.csv` yourself.

## Next steps
Measure the AI drafts with a real key and compare them with the templates; grow the word lists using the failures above; measure again on the same untouched test set.

## Responsible use
Public reviews only, no personal data. Replies are drafts. A person approves every one, and risky reviews are routed to a manager.

Built with AI assistance (Claude).
