"""Workflow automation agent: reads a task spreadsheet, flags exceptions, writes a status note.

It is a rule-based agent with named tools and a visible tool log. It does not use an LLM,
so the same file always gives the same result.
"""
import csv
import json
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

from openpyxl import load_workbook

REQUIRED = ["task_id", "task", "owner", "due_date", "status", "hours_estimated", "hours_spent", "priority"]
STATUSES = {"not started", "in progress", "blocked", "done", "cancelled"}
CLOSED = {"done", "cancelled"}
RULES = {
    "R1": ("Overdue", "high", "Due date has passed and the task is not closed"),
    "R2": ("Missing owner", "high", "No owner assigned"),
    "R3": ("Hours overrun", "medium", "Hours spent are more than 1.5 times the estimate"),
    "R4": ("Invalid status", "medium", "Status is not one of: Not Started, In Progress, Blocked, Done, Cancelled"),
    "R5": ("Duplicate task ID", "medium", "The same task ID appears on more than one row"),
    "R6": ("Bad due date", "medium", "Due date is missing or cannot be read"),
    "R7": ("Bad hours", "medium", "Hours are negative or not a number"),
    "R8": ("At risk", "high", "High priority, not started, due within 3 days"),
}


class AgentError(Exception):
    """A problem with the input file that the person can fix."""


# ---- tools ---------------------------------------------------------------
def blank(value):
    return value is None or value != value or (isinstance(value, str) and value.strip() == "")


def read_sheet(path):
    """Return the raw table as a list of rows (first row is the header)."""
    path = Path(path)
    if not path.exists():
        raise AgentError(f"File not found: {path.name}")
    ext = path.suffix.lower()
    if ext not in (".csv", ".xlsx", ".xlsm"):
        raise AgentError(f"Unsupported file type '{ext}'. Use .xlsx or .csv.")
    try:
        if ext == ".csv":
            with open(path, newline="", encoding="utf-8-sig") as f:
                raw = [row for row in csv.reader(f)]
        else:
            wb = load_workbook(path, read_only=True, data_only=True)
            raw = [list(row) for row in wb.active.iter_rows(values_only=True)]
            wb.close()
    except Exception as exc:  # corrupt file, wrong format, bad encoding
        raise AgentError(f"Could not read the file: {type(exc).__name__}.")
    if not raw or all(blank(c) for c in raw[0]):
        raise AgentError("The file is empty.")
    if all(all(blank(c) for c in row) for row in raw[1:]):
        raise AgentError("The file has headers but no task rows.")
    return raw


def check_schema(raw):
    """Check the header, then turn rows into records. Each record remembers its sheet row number."""
    header = ["" if c is None else str(c).strip().lower().replace(" ", "_") for c in raw[0]]
    missing = [c for c in REQUIRED if c not in header]
    if missing:
        raise AgentError("Missing required column(s): " + ", ".join(missing))
    idx = {c: header.index(c) for c in REQUIRED}
    records = []
    for n, row in enumerate(raw[1:], start=2):
        if all(blank(c) for c in row):
            continue
        rec = {c: (row[i] if i < len(row) else None) for c, i in idx.items()}
        rec["_row"] = n
        records.append(rec)
    return records


def parse_date(value):
    if blank(value):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%d/%m/%Y", "%d-%m-%Y", "%d %b %Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def parse_hours(value):
    if blank(value):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number else None


def validate_rows(records, as_of):
    """Apply rules R1-R8. Returns a list of findings, one per (row, rule)."""
    findings = []
    ids = Counter(str(r["task_id"]).strip() for r in records if not blank(r["task_id"]))
    for row in records:
        sheet_row = row["_row"]
        status = "" if blank(row["status"]) else str(row["status"]).strip().lower()
        due = parse_date(row["due_date"])
        est, spent = parse_hours(row["hours_estimated"]), parse_hours(row["hours_spent"])
        hit = []
        if due and due < as_of and status not in CLOSED:
            hit.append(("R1", f"Due {due:%d %b %Y}, {(as_of - due).days} day(s) overdue, status '{row['status']}'"))
        if blank(row["owner"]):
            hit.append(("R2", "Owner is blank"))
        if est and est > 0 and spent is not None and spent > 1.5 * est:
            hit.append(("R3", f"{spent:g} h spent against {est:g} h estimated"))
        if status not in STATUSES:
            hit.append(("R4", f"Status '{'' if blank(row['status']) else row['status']}' is not recognised"))
        tid = "" if blank(row["task_id"]) else str(row["task_id"]).strip()
        if tid and ids[tid] > 1:
            hit.append(("R5", f"Task ID {tid} appears {ids[tid]} times"))
        if due is None:
            hit.append(("R6", f"Due date '{'' if blank(row['due_date']) else row['due_date']}' cannot be read"))
        if (not blank(row["hours_estimated"]) and (est is None or est < 0)) or \
           (not blank(row["hours_spent"]) and (spent is None or spent < 0)):
            hit.append(("R7", f"Hours estimated '{row['hours_estimated']}', spent '{row['hours_spent']}'"))
        prio = "" if blank(row["priority"]) else str(row["priority"]).strip().lower()
        if prio == "high" and status == "not started" and due and as_of <= due <= as_of + timedelta(days=3):
            hit.append(("R8", f"High priority, not started, due {due:%d %b %Y}"))
        for rule, detail in hit:
            findings.append({"row": sheet_row, "task_id": tid, "task": "" if blank(row["task"]) else str(row["task"]),
                             "owner": "" if blank(row["owner"]) else str(row["owner"]),
                             "rule": rule, "issue": RULES[rule][0], "severity": RULES[rule][1], "detail": detail})
    return findings


def summarise(findings, total_rows):
    rows_flagged = len({f["row"] for f in findings})
    by_rule = Counter(f["rule"] for f in findings)
    by_owner = Counter((f["owner"] or "Unassigned") for f in findings)
    return {"tasks_reviewed": total_rows, "tasks_flagged": rows_flagged, "total_findings": len(findings),
            "by_rule": {r: by_rule[r] for r in sorted(by_rule)}, "by_owner": dict(by_owner.most_common())}


def write_note(summary, findings, as_of):
    lines = [f"STATUS NOTE (draft for human review) - as of {as_of:%d %b %Y}", ""]
    n, k = summary["tasks_reviewed"], summary["tasks_flagged"]
    lines.append(f"{n} tasks reviewed. {k} need attention ({k / n:.0%}), with {summary['total_findings']} issue(s) in total.")
    high = [f for f in findings if f["severity"] == "high"]
    if high:
        lines += ["", f"Needs action first ({len(high)} high-severity):"]
        lines += [f"- Row {f['row']} {f['task_id']} '{f['task']}' ({f['owner'] or 'unassigned'}): {f['issue']}. {f['detail']}"
                  for f in sorted(high, key=lambda f: (f["rule"], f["row"]))[:8]]
        if len(high) > 8:
            lines.append(f"- ...and {len(high) - 8} more (see the full table).")
    other = summary["total_findings"] - len(high)
    if other:
        lines += ["", f"{other} medium-severity data or effort issue(s): " +
                  ", ".join(f"{RULES[r][0]} x{c}" for r, c in summary["by_rule"].items() if RULES[r][1] == "medium") + "."]
    if summary["by_owner"]:
        top = list(summary["by_owner"].items())[:3]
        lines += ["", "Most issues by owner: " + ", ".join(f"{o} ({c})" for o, c in top) + "."]
    if not findings:
        lines += ["", "No exceptions found."]
    lines += ["", "This note was drafted automatically. A person must review it before it is sent."]
    return "\n".join(lines)


TOOLS = {"read_sheet": read_sheet, "check_schema": check_schema, "validate_rows": validate_rows,
         "summarise": summarise, "write_note": write_note}


def run(path, as_of=None):
    """Run the whole workflow. Always returns a dict with status 'ok' or 'error' and a tool log."""
    as_of = as_of or date.today()
    log = []
    try:
        log.append({"tool": "read_sheet", "input": Path(path).name})
        raw = read_sheet(path)
        log[-1]["result"] = "file opened"
        log.append({"tool": "check_schema", "input": "required columns"})
        records = check_schema(raw)
        log[-1]["result"] = f"all required columns present, {len(records)} task rows"
        log.append({"tool": "validate_rows", "input": f"rules R1-R8, as of {as_of.isoformat()}"})
        findings = validate_rows(records, as_of)
        log[-1]["result"] = f"{len(findings)} finding(s)"
        log.append({"tool": "summarise", "input": "findings"})
        summary = summarise(findings, len(records))
        log[-1]["result"] = f"{summary['tasks_flagged']} task(s) flagged"
        log.append({"tool": "write_note", "input": "summary + findings"})
        note = write_note(summary, findings, as_of)
        log[-1]["result"] = f"{len(note.splitlines())} lines"
        return {"status": "ok", "as_of": as_of.isoformat(), "summary": summary, "exceptions": findings,
                "note": note, "tool_log": log}
    except AgentError as exc:
        log[-1]["result"] = "FAILED: " + str(exc)
        return {"status": "error", "error": str(exc), "tool_log": log}


def validate_output(result):
    """Check the structured output has the promised shape (used by tests)."""
    if result.get("status") == "error":
        return isinstance(result.get("error"), str) and isinstance(result.get("tool_log"), list)
    need = {"status", "as_of", "summary", "exceptions", "note", "tool_log"}
    if not need <= result.keys():
        return False
    keys = {"row", "task_id", "task", "owner", "rule", "issue", "severity", "detail"}
    return all(keys <= f.keys() and f["rule"] in RULES for f in result["exceptions"])


if __name__ == "__main__":
    import sys
    out = run(sys.argv[1] if len(sys.argv) > 1 else "sample_tasks.xlsx",
              date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else None)
    print(out.get("note") or "ERROR: " + out["error"])
    Path("last_result.json").write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
