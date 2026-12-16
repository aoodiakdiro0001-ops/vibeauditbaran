#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""vibeaudit_baran.py - production readiness for AI-built apps.

Scans a Next.js / React / Vite / Python project for the things that break
after launch even when the local tests are green: stub handlers, fake data,
undocumented env vars, hard-coded localhost, phantom dependencies, checkout
code without error handling and Stripe keys in the wrong place.

Prints a 0-30 readiness score and writes one interactive local HTML report.

Python 3.8+ standard library only.

Usage:
    python3 vibeaudit_baran.py ./my-app
    python3 vibeaudit_baran.py ./my-app --json --fail-under 20
"""
import argparse
import html
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from checks import MAX_SCORE, run_checks  # noqa: E402

VERSION = "1.0.0"
TEMPLATE = os.path.join(HERE, "report_template.html")
GRADES = [(27, "READY"), (20, "ALMOST"), (12, "RISKY"), (0, "NOT READY")]
SEVERITIES = ("CRITICAL", "HIGH", "MEDIUM", "LOW")


def score_category(findings):
    if any(item["severity"] == "CRITICAL" for item in findings):
        return 0
    high = sum(1 for item in findings if item["severity"] == "HIGH")
    medium = sum(1 for item in findings if item["severity"] == "MEDIUM")
    return max(0, 5 - (2 * high + medium))


def evaluate(root):
    categories = run_checks(root)
    total = 0
    for category in categories:
        category["points"] = score_category(category["findings"])
        category["counts"] = {
            severity: sum(1 for item in category["findings"]
                          if item["severity"] == severity)
            for severity in SEVERITIES
        }
        total += category["points"]
    grade = next(label for threshold, label in GRADES if total >= threshold)
    return {
        "tool": "VibeAuditBaran",
        "version": VERSION,
        "project": os.path.abspath(root),
        "score": total,
        "max": MAX_SCORE,
        "grade": grade,
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "categories": categories,
    }


def bar(points):
    return "█" * points + "░" * (5 - points)


def render_card(result):
    lines = ["VibeAuditBaran %s - production readiness" % VERSION, "=" * 58,
             "project: " + result["project"],
             "score: %d/%d  ·  %s" % (result["score"], result["max"], result["grade"]),
             ""]
    for category in result["categories"]:
        lines.append("%-10s %s  %d/5   %d finding(s)" % (
            category["key"], bar(category["points"]), category["points"],
            len(category["findings"])))
    urgent = [item for category in result["categories"]
              for item in category["findings"]
              if item["severity"] in ("CRITICAL", "HIGH")]
    if urgent:
        lines += ["", "TOP FIXES"]
        for item in urgent[:10]:
            where = item["file"] + (":%d" % item["line"] if item["line"] else "")
            lines.append("  [%-8s] %-12s %s" % (item["severity"], where, item["title"]))
    return "\n".join(lines)


def render_html(result):
    with open(TEMPLATE, "r", encoding="utf-8") as fh:
        template = fh.read()

    category_rows = []
    for category in result["categories"]:
        color = ("#16a34a" if category["points"] >= 4 else
                 "#d97706" if category["points"] >= 2 else "#dc2626")
        category_rows.append(
            '<div class="cat"><span class="name">%s</span>'
            '<span class="bar" style="color:%s">%s</span>'
            '<span class="pts">%d/5</span>'
            '<span class="muted">%d finding(s)</span></div>' % (
                html.escape(category["label"]), color, bar(category["points"]),
                category["points"], len(category["findings"])))

    finding_rows = []
    for category in result["categories"]:
        for item in category["findings"]:
            where = item["file"] + (":%d" % item["line"] if item["line"] else "")
            finding_rows.append(
                '<tr data-sev="%s"><td><span class="sev %s">%s</span></td>'
                '<td class="mono">%s</td><td class="mono">%s</td>'
                '<td>%s<div class="snippet">%s</div></td></tr>' % (
                    item["severity"], item["severity"], item["severity"],
                    html.escape(item["rule"]), html.escape(where),
                    html.escape(item["title"]), html.escape(item["snippet"])))
    if not finding_rows:
        finding_rows.append('<tr><td colspan="4" class="muted">No findings. '
                             'Green across the board.</td></tr>')

    counts = {severity: sum(category["counts"][severity]
                            for category in result["categories"])
              for severity in SEVERITIES}
    replacements = {
        "{{VERSION}}": VERSION,
        "{{STAMP}}": result["generated_at"],
        "{{PROJECT}}": result["project"],
        "{{SCORE}}": str(result["score"]),
        "{{MAX}}": str(result["max"]),
        "{{GRADE}}": result["grade"],
        "{{CATEGORY_ROWS}}": "\n".join(category_rows),
        "{{FINDINGS_ROWS}}": "\n".join(finding_rows),
        "{{COUNTS}}": " · ".join("%s %d" % (severity, counts[severity])
                                for severity in SEVERITIES),
    }
    for token, value in replacements.items():
        template = template.replace(token, value)
    return template


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="vibeaudit_baran.py",
        description="Production readiness audit for AI-built web apps.")
    parser.add_argument("--version", action="version", version="VibeAuditBaran " + VERSION)
    parser.add_argument("path", nargs="?", default=".")
    parser.add_argument("--html", default="vibeaudit-report.html")
    parser.add_argument("--no-html", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--fail-under", type=int, default=0)
    args = parser.parse_args(argv)

    root = os.path.abspath(args.path)
    if not os.path.isdir(root):
        print("not a directory: " + root, file=sys.stderr)
        return 2

    result = evaluate(root)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(render_card(result))
    if not args.no_html:
        out = os.path.abspath(args.html)
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(render_html(result))
        if not args.json:
            print("\nreport: " + out)
    return 1 if result["score"] < args.fail_under else 0


if __name__ == "__main__":
    sys.exit(main())
