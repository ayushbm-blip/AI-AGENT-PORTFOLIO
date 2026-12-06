# Workflow Automation Agent

![Workflow automation agent page](screenshots/app.png)

Reads a task spreadsheet, flags exceptions with eight rules, and drafts a status note for a person to review.

## Problem
Project trackers go stale: overdue tasks, missing owners and typos hide in long sheets. Checking them by hand is slow and inconsistent.

## Approach
- A small agent runs five named tools in order and records each step in a **tool log**: `read_sheet`, `check_schema`, `validate_rows`, `summarise`, `write_note`.
- Output is structured (status, summary, exceptions with row, rule, severity, detail, note, tool log) and `validate_output` checks its shape.
- **Error handling:** a missing file, wrong file type, empty file, headers-only file, missing columns and a corrupt Excel file each give a plain-English message instead of a crash.
- **Rules:** R1 overdue, R2 missing owner, R3 hours over 1.5x estimate, R4 invalid status, R5 duplicate task ID, R6 bad due date, R7 bad hours, R8 high priority not started and due within 3 days.
- It uses only Flask and openpyxl (no pandas), so it also runs on laptops that block compiled libraries.
- The agent is **rule-based and does not use an LLM**, so the same file always gives the same result and nothing is sent to an outside service.

## Run
    pip install -r requirements.txt
    python make_sample.py        # creates sample_tasks.xlsx (synthetic data)
    python app.py                # open http://127.0.0.1:5000
    python agent.py sample_tasks.xlsx 2026-12-01
    python evaluate.py           # writes evaluation_results.txt

## How it was measured (`evaluation_results.txt`)
| Test | Result |
|---|---|
| Seeded sample: 60 synthetic tasks with 34 faults placed at known rows | 34 found, 0 false alarms, 0 missed |
| 20 hand-written edge cases (boundaries, spaces, case, date formats) | 20 / 20 |
| 7 bad-input cases (missing file, empty, corrupt, 1000 rows in 0.07 s) | 7 / 7 |

## Read these results carefully
- The seeded sample was written to match the rules, so 100% mainly shows the pipeline works end to end. It is not evidence of accuracy on real sheets.
- I wrote the edge cases and the rules, so they share my assumptions. Someone else's sheet would likely find cases I did not think of.
- In the sample, 55% of tasks are flagged. That is far higher than a real tracker, so the data is a demo, not a realistic mix.

## Limits and decisions
- Dates such as `05/12/2026` are read as day first (5 December), because the target users are in India. A month-first sheet would be misread.
- A task with an estimate of 0 hours is not checked for overrun, since the ratio is undefined.
- Status matching ignores case and extra spaces, so "DONE " counts as Done.
- Only the eight rules above are checked. Rules are plain Python and easy to add to.

## Next step
Let an LLM draft the note wording from the structured findings while the rules keep deciding what is flagged, and compare notes on a small set.

## Responsible use
No personal data is needed. The sample is synthetic (invented names and tasks). Uploaded files are processed once and deleted. The note is a draft: a person approves it before it goes anywhere.

Built with AI assistance (Claude).
