# -*- coding: utf-8 -*-
"""Stub and fake-UI detection: the button that only logs."""
import re

from ._util import finding, iter_sources, read_text, rel

PATTERNS = [
    ("STUB-01", "HIGH", re.compile(r"on[A-Za-z]+\s*=\s*\{\s*\(\)\s*=>\s*\{\s*\}\s*\}"),
     "empty event handler"),
    ("STUB-02", "MEDIUM", re.compile(r"on[A-Za-z]+\s*=\s*\{\s*\(\)\s*=>\s*console\.log"),
     "handler only logs"),
    ("STUB-03", "MEDIUM", re.compile(r"\b(?:mockData|dummyData|fakeData|placeholderData)\b"),
     "mock data in the UI"),
    ("STUB-04", "MEDIUM", re.compile(r"\b(?:TODO|FIXME)\b"), "unfinished marker"),
    ("STUB-05", "HIGH", re.compile(
        r"NotImplementedError|throw new Error\(\s*[\"']Not implemented"), "unimplemented function"),
    ("STUB-06", "LOW", re.compile(r"\balert\s*\("), "alert instead of UI feedback"),
]


def find_stubs(root):
    findings = []
    per_rule_file = {}
    for path in iter_sources(root):
        name = rel(path, root)
        for number, line in enumerate(read_text(path).splitlines(), 1):
            for rule, severity, pattern, title in PATTERNS:
                if not pattern.search(line):
                    continue
                key = (rule, name)
                if per_rule_file.get(key, 0) >= 3:
                    continue
                per_rule_file[key] = per_rule_file.get(key, 0) + 1
                findings.append(finding(rule, severity, name, number, title, line))
                if len(findings) >= 200:
                    return findings
    return findings
