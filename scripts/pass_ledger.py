#!/usr/bin/env python3
"""Create, update, and validate the /realistic pass ledger.

Usage:
  pass_ledger.py init <ledger.md> [--engine NAME] [--subject TEXT] [--date YYYY-MM-DD]
                      [--baseline TEXT] [--budget TEXT] [--palette TEXT]
                      [--contacts TEXT] [--weather TEXT] [--force]
  pass_ledger.py set <ledger.md> <pass 1-10> [--status STATUS]
                     [--evidence TEXT] [--checks TEXT] [--perf TEXT] [--notes TEXT]
  pass_ledger.py check <ledger.md> [--json] [--strict]

Statuses: TODO, IN PROGRESS, DONE, UNVERIFIED, SKIPPED.
Exit codes: 0 success/complete, 1 validation failed or incomplete, 2 usage/IO error.
"""

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

PASS_NUMBERS = list(range(1, 11))
ALLOWED_STATUSES = ["TODO", "IN PROGRESS", "DONE", "UNVERIFIED", "SKIPPED"]
PASS_FIELDS = ["Status", "Evidence", "Checks", "Perf", "Notes"]
PLACEHOLDERS = {"", "TODO", "TBD", "PENDING", "NONE", "N/A", "NA", "-", "--", "—"}
PLACEHOLDERS_STRICT = {"", "TODO", "TBD", "PENDING", "NONE", "-", "--", "—"}

SETUP_FIELDS = [
    "Engine",
    "Hero subject",
    "Baseline evidence",
    "Target hardware / budget",
    "Palette swatches (baseline)",
    "Contact set",
    "Weather states",
]

PASS_RE = re.compile(r"^##\s+Pass\s+(\d+)\b.*$")
SECTION_RE = re.compile(r"^##\s+")
FIELD_RE = re.compile(r"^-\s+([^:]+):\s*(.*)$")
HEADER_FIELD_RE = re.compile(r"^-\s+([^:]+):\s*(.*)$")


def clean_value(value):
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value).replace("\r", " ").replace("\n", " ")).strip()


def is_placeholder(value, allow_na=False):
    v = clean_value(value).upper()
    if allow_na and v in {"N/A", "NA"}:
        return False
    return v in PLACEHOLDERS


def normalize_status(value):
    v = clean_value(value).upper().replace("_", " ").replace("-", " ")
    v = re.sub(r"\s+", " ", v)
    if v in {"INPROGRESS", "IN PROGRESS"}:
        return "IN PROGRESS"
    if v in ALLOWED_STATUSES:
        return v
    raise ValueError(
        "Invalid status '%s'. Use one of: %s" % (value, ", ".join(ALLOWED_STATUSES))
    )


def read_text(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def write_text(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def template_path():
    return Path(__file__).resolve().parent.parent / "assets" / "pass-ledger-template.md"


def parse_ledger(text):
    lines = text.splitlines()
    header = {}
    passes = {}
    order = []
    current = None  # dict for pass section
    final_qa = {}
    in_final_qa = False

    for line in lines:
        m = PASS_RE.match(line)
        if m:
            num = int(m.group(1))
            current = {
                "number": num,
                "title": line.lstrip("# ").strip(),
                "fields": {},
                "line_start": None,
                "line_end": None,
            }
            if num not in passes:
                order.append(num)
            passes[num] = current
            in_final_qa = False
            continue
        if SECTION_RE.match(line):
            current = None
            if line.strip().lower().startswith("## final qa"):
                in_final_qa = True
            else:
                in_final_qa = False
            continue
        fm = FIELD_RE.match(line)
        if not fm:
            continue
        key = fm.group(1).strip()
        value = fm.group(2).strip()
        if current is not None:
            for known in PASS_FIELDS:
                if key.lower() == known.lower():
                    current["fields"][known] = value
                    break
        elif in_final_qa:
            final_qa[key] = value
        else:
            header[key] = value

    return header, passes, order, final_qa


def get_ci(mapping, key):
    for k, v in mapping.items():
        if k.strip().lower() == key.strip().lower():
            return v
    return None


def analyze(text):
    header, passes, order, final_qa = parse_ledger(text)
    issues = []
    warnings = []
    rows = []

    for n in PASS_NUMBERS:
        if n not in passes:
            issues.append("Pass %d: section is missing." % n)
            rows.append({"pass": n, "status": "MISSING", "ok": False, "problems": ["section missing"]})
            continue
        sec = passes[n]
        fields = sec["fields"]
        for f in PASS_FIELDS:
            if f not in fields:
                issues.append("Pass %d: field '%s' is missing." % (n, f))
        status_raw = fields.get("Status", "")
        try:
            status = normalize_status(status_raw) if clean_value(status_raw) else "TODO"
        except ValueError:
            status = clean_value(status_raw).upper()
            issues.append("Pass %d: invalid status '%s'." % (n, status_raw))
        problems = []
        evidence = fields.get("Evidence", "")
        checks = fields.get("Checks", "")
        perf = fields.get("Perf", "")
        notes = fields.get("Notes", "")

        if status == "DONE":
            if is_placeholder(evidence):
                problems.append("DONE requires Evidence")
            if is_placeholder(checks):
                problems.append("DONE requires Checks")
            if is_placeholder(perf, allow_na=True):
                problems.append("DONE requires Perf (use N/A if not applicable)")
        elif status in ("UNVERIFIED", "SKIPPED"):
            if is_placeholder(notes):
                problems.append("%s requires a reason in Notes" % status)
        elif status not in ALLOWED_STATUSES:
            problems.append("unknown status")

        for p in problems:
            issues.append("Pass %d: %s." % (n, p))
        rows.append({
            "pass": n,
            "title": sec["title"],
            "status": status,
            "evidence": evidence,
            "checks": checks,
            "perf": perf,
            "notes": notes,
            "ok": not problems,
            "problems": problems,
        })

    # Setup warnings
    for key in SETUP_FIELDS:
        val = get_ci(header, key)
        if val is None or is_placeholder(val, allow_na=True):
            warnings.append("Setup field '%s' is empty or TODO." % key)
    if not header.get("Engine"):
        warnings.append("Engine is not set.")

    # Final QA warnings
    for key, val in final_qa.items():
        if is_placeholder(val, allow_na=True):
            warnings.append("Final QA field '%s' is empty or TODO." % key)
    if not final_qa:
        warnings.append("Final QA section is missing or empty.")

    done = sum(1 for r in rows if r["status"] == "DONE" and r["ok"])
    complete = done == len(PASS_NUMBERS) and not issues
    return {
        "complete": complete,
        "done_count": done,
        "total": len(PASS_NUMBERS),
        "passes": rows,
        "issues": issues,
        "warnings": warnings,
        "header": header,
        "final_qa": final_qa,
        "pass_order": order,
    }


def format_report(result):
    lines = []
    lines.append("Pass ledger: %d/%d DONE" % (result["done_count"], result["total"]))
    lines.append("")
    lines.append("Pass  Status       Evidence / issue")
    lines.append("----  -----------  ------------------------------------------")
    for r in result["passes"]:
        status = r["status"]
        detail = r.get("evidence") or ""
        if r["problems"]:
            detail = "; ".join(r["problems"])
        if len(detail) > 64:
            detail = detail[:61] + "..."
        lines.append("%-4d  %-11s  %s" % (r["pass"], status, detail))
    if result["issues"]:
        lines.append("")
        lines.append("Errors:")
        for item in result["issues"]:
            lines.append("  - " + item)
    if result["warnings"]:
        lines.append("")
        lines.append("Warnings:")
        for item in result["warnings"]:
            lines.append("  - " + item)
    lines.append("")
    if result["complete"]:
        lines.append("Result: COMPLETE (all ten passes DONE with evidence, checks, and perf).")
    else:
        lines.append("Result: INCOMPLETE (%d pass(es) still need work)." % (result["total"] - result["done_count"]))
    return "\n".join(lines)


def cmd_init(args):
    tpl_path = template_path()
    if not tpl_path.exists():
        print("Error: template not found: %s" % tpl_path, file=sys.stderr)
        return 2
    out = Path(args.ledger)
    if out.exists() and not args.force:
        print("Error: ledger already exists: %s (use --force to overwrite)" % out, file=sys.stderr)
        return 2
    text = read_text(tpl_path)
    mapping = {
        "{{ENGINE}}": clean_value(args.engine) or "TODO",
        "{{SUBJECT}}": clean_value(args.subject) or "TODO",
        "{{DATE}}": clean_value(args.date) or date.today().isoformat(),
    }
    for k, v in mapping.items():
        text = text.replace(k, v)

    overrides = {
        "Baseline evidence": args.baseline,
        "Target hardware / budget": args.budget,
        "Palette swatches (baseline)": args.palette,
        "Contact set": args.contacts,
        "Weather states": args.weather,
    }
    for key, value in overrides.items():
        if value:
            text = re.sub(
                r"(?m)^(-\s+%s:\s*).*$" % re.escape(key),
                lambda m: m.group(1) + clean_value(value),
                text,
            )

    out.parent.mkdir(parents=True, exist_ok=True)
    write_text(out, text)
    print("Created pass ledger: %s" % out)
    print("Next: fill setup fields, then set pass status with:")
    print('  python "%s" set "%s" 1 --status done --evidence "..." --checks "..." --perf "..."' % (Path(__file__).name, out))
    return 0


def cmd_set(args):
    ledger = Path(args.ledger)
    if not ledger.exists():
        print("Error: ledger not found: %s" % ledger, file=sys.stderr)
        return 2
    if args.pass_number < 1 or args.pass_number > 10:
        print("Error: pass number must be 1-10.", file=sys.stderr)
        return 2
    updates = {}
    if args.status is not None:
        try:
            updates["Status"] = normalize_status(args.status)
        except ValueError as exc:
            print("Error: %s" % exc, file=sys.stderr)
            return 2
    for field, value in (
        ("Evidence", args.evidence),
        ("Checks", args.checks),
        ("Perf", args.perf),
        ("Notes", args.notes),
    ):
        if value is not None:
            updates[field] = clean_value(value) or "TODO"
    if not updates:
        print("Error: provide at least one of --status, --evidence, --checks, --perf, --notes.", file=sys.stderr)
        return 2

    text = read_text(ledger)
    lines = text.splitlines()
    # Locate the pass section.
    start = None
    end = len(lines)
    for i, line in enumerate(lines):
        m = PASS_RE.match(line)
        if m and int(m.group(1)) == args.pass_number:
            start = i
            break
    if start is None:
        print("Error: Pass %d section not found in %s" % (args.pass_number, ledger), file=sys.stderr)
        return 2
    for j in range(start + 1, len(lines)):
        if SECTION_RE.match(lines[j]):
            end = j
            break

    # Update existing fields.
    seen = set()
    for i in range(start + 1, end):
        m = FIELD_RE.match(lines[i])
        if not m:
            continue
        key = m.group(1).strip()
        for known in PASS_FIELDS:
            if key.lower() == known.lower() and known in updates and known not in seen:
                lines[i] = "- %s: %s" % (known, updates[known])
                seen.add(known)
                break

    # Append missing fields before trailing blank lines of the section.
    missing = [f for f in PASS_FIELDS if f in updates and f not in seen]
    if missing:
        insert_at = end
        while insert_at > start + 1 and lines[insert_at - 1].strip() == "":
            insert_at -= 1
        new_lines = ["- %s: %s" % (f, updates[f]) for f in missing]
        lines[insert_at:insert_at] = new_lines

    new_text = "\n".join(lines) + ("\n" if text.endswith("\n") else "")
    write_text(ledger, new_text)

    result = analyze(new_text)
    row = next((r for r in result["passes"] if r["pass"] == args.pass_number), None)
    if row and row["problems"]:
        print("Updated Pass %d, but it is not valid yet:" % args.pass_number)
        for p in row["problems"]:
            print("  - " + p)
        return 1
    print("Updated Pass %d (%s). Ledger: %d/%d DONE." % (args.pass_number, row["status"] if row else "?", result["done_count"], result["total"]))
    return 0


def cmd_check(args):
    ledger = Path(args.ledger)
    if not ledger.exists():
        print("Error: ledger not found: %s" % ledger, file=sys.stderr)
        return 2
    result = analyze(read_text(ledger))
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(format_report(result))
    if result["issues"]:
        return 1
    if args.strict and result["warnings"]:
        return 1
    return 0 if result["complete"] else 1


def build_parser():
    parser = argparse.ArgumentParser(description="Create, update, and validate the /realistic pass ledger.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Create a new pass ledger from the bundled template.")
    p_init.add_argument("ledger", help="Path to the ledger markdown file to create.")
    p_init.add_argument("--engine", default="", help="Engine name (e.g. Three.js, Godot, Unity HDRP, Unreal 5).")
    p_init.add_argument("--subject", default="", help="Hero subject / scene.")
    p_init.add_argument("--date", default="", help="Date (default: today, YYYY-MM-DD).")
    p_init.add_argument("--baseline", default="", help="Baseline evidence path/commit.")
    p_init.add_argument("--budget", default="", help="Target hardware / frame budget.")
    p_init.add_argument("--palette", default="", help="Palette swatches.")
    p_init.add_argument("--contacts", default="", help="Contact set.")
    p_init.add_argument("--weather", default="", help="Weather states.")
    p_init.add_argument("--force", action="store_true", help="Overwrite an existing ledger.")
    p_init.set_defaults(func=cmd_init)

    p_set = sub.add_parser("set", help="Update fields for one pass.")
    p_set.add_argument("ledger", help="Path to the ledger markdown file.")
    p_set.add_argument("pass_number", type=int, help="Pass number 1-10.")
    p_set.add_argument("--status", default=None, help="TODO, IN PROGRESS, DONE, UNVERIFIED, or SKIPPED.")
    p_set.add_argument("--evidence", default=None, help="Evidence paths/links.")
    p_set.add_argument("--checks", default=None, help="Acceptance checks passed and measurements.")
    p_set.add_argument("--perf", default=None, help="Measured performance or N/A.")
    p_set.add_argument("--notes", default=None, help="Caveats, reason for UNVERIFIED/SKIPPED, next steps.")
    p_set.set_defaults(func=cmd_set)

    p_check = sub.add_parser("check", help="Validate the ledger and report progress.")
    p_check.add_argument("ledger", help="Path to the ledger markdown file.")
    p_check.add_argument("--json", action="store_true", help="Print machine-readable JSON.")
    p_check.add_argument("--strict", action="store_true", help="Treat setup/Final QA warnings as failures.")
    p_check.set_defaults(func=cmd_check)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
