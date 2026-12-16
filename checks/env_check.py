# -*- coding: utf-8 -*-
"""Env contract and hard-coded local URL checks."""
import os
import re

from ._util import finding, iter_sources, read_text, rel

ENV_PATTERNS = [
    re.compile(r"process\.env\.([A-Z0-9_]+)"),
    re.compile(r"process\.env\[\s*[\"']([A-Z0-9_]+)[\"']\s*\]"),
    re.compile(r"os\.environ(?:\.get)?\s*[\(\[]\s*[\"']([A-Z0-9_]+)"),
    re.compile(r"os\.getenv\s*\(\s*[\"']([A-Z0-9_]+)"),
]
BUILTIN_ENV = {
    "NODE_ENV", "NEXT_RUNTIME", "CI", "VERCEL", "VERCEL_ENV", "PATH", "HOME",
    "PWD", "TZ", "LANG", "PORT",
}
LOCALHOST = re.compile(r"https?://(?:localhost|127\.0\.0\.1|0\.0\.0\.0)(?::\d+)?")
TEST_HINT = re.compile(r"(?:^|/)(?:tests?|__tests__|spec|e2e)(?:/|$)|\.(?:test|spec)\.")
ENV_FILES = (".env.example", ".env.sample", ".env.template")


def _example_keys(root):
    for name in ENV_FILES:
        path = os.path.join(root, name)
        if not os.path.isfile(path):
            continue
        keys = set()
        for line in read_text(path).splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            keys.add(line.split("=", 1)[0].strip())
        return keys, name
    return None, None


def find_env_issues(root):
    findings = []
    keys, example = _example_keys(root)
    used = {}
    for path in iter_sources(root):
        name = rel(path, root)
        for number, line in enumerate(read_text(path).splitlines(), 1):
            for pattern in ENV_PATTERNS:
                for variable in pattern.findall(line):
                    if variable not in BUILTIN_ENV:
                        used.setdefault(variable, (name, number))

    if keys is not None:
        for variable, (name, number) in sorted(used.items()):
            if variable not in keys:
                findings.append(finding(
                    "ENV-01", "HIGH", name, number,
                    "env var %s is used but missing from %s" % (variable, example)))
    elif used:
        findings.append(finding(
            "ENV-02", "MEDIUM", ".", 0,
            "no .env.example - %d variable(s) are undocumented" % len(used)))

    env_present = [name for name in os.listdir(root)
                   if name.startswith(".env") and name not in ENV_FILES]
    if env_present:
        gitignore = os.path.join(root, ".gitignore")
        ignored = False
        if os.path.isfile(gitignore):
            for line in read_text(gitignore).splitlines():
                if line.strip().rstrip("/") in (".env", ".env*", "*.env"):
                    ignored = True
                    break
        if not ignored:
            findings.append(finding(
                "ENV-03", "HIGH", ".gitignore", 0,
                "a .env file exists but is not git-ignored (%s)" % ", ".join(env_present[:3])))
    return findings


def find_url_issues(root):
    findings = []
    for path in iter_sources(root):
        name = rel(path, root)
        if TEST_HINT.search(name):
            continue
        for number, line in enumerate(read_text(path).splitlines(), 1):
            match = LOCALHOST.search(line)
            if match:
                findings.append(finding(
                    "URL-01", "MEDIUM", name, number,
                    "hard-coded local URL: " + match.group(0), line))
    return findings
