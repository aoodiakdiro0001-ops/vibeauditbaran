# -*- coding: utf-8 -*-
"""Checkout safety and boundary error handling."""
import os
import re

from ._util import finding, iter_sources, read_text, rel

PAYMENT_HINT = re.compile(r"checkout|payment|billing|stripe|paddle|invoice|subscribe",
                          re.I)
ERROR_HANDLING = re.compile(
    r"try\s*\{|\bcatch\b|\.catch\s*\(|onError|try:|except\b|error\.tsx|ErrorBoundary",
    re.I)
CLIENT_HINT = re.compile(r"[\"']use client[\"']|NEXT_PUBLIC_")
LIVE_KEY = re.compile(r"sk_live_[0-9a-zA-Z]{10,}")
TEST_KEY = re.compile(r"sk_test_[0-9a-zA-Z]{10,}")
NETWORK_CALL = re.compile(r"\bfetch\s*\(|axios\.(?:get|post|put|patch|delete)")


def find_checkout_issues(root):
    findings = []
    for path in iter_sources(root):
        text = read_text(path)
        if not PAYMENT_HINT.search(path) and not PAYMENT_HINT.search(text):
            continue
        name = rel(path, root)
        client_side = bool(CLIENT_HINT.search(text))
        has_handling = bool(ERROR_HANDLING.search(text))
        for number, line in enumerate(text.splitlines(), 1):
            if LIVE_KEY.search(line) and client_side:
                findings.append(finding(
                    "PAY-01", "CRITICAL", name, number,
                    "Stripe LIVE secret key in client-exposed code", line))
            elif LIVE_KEY.search(line):
                findings.append(finding(
                    "PAY-02", "HIGH", name, number,
                    "Stripe LIVE secret key in source code", line))
            elif TEST_KEY.search(line):
                findings.append(finding(
                    "PAY-03", "MEDIUM", name, number,
                    "Stripe test key in source code", line))
            if NETWORK_CALL.search(line) and not has_handling:
                findings.append(finding(
                    "PAY-04", "HIGH", name, number,
                    "checkout network call without try/catch or .catch", line))
                break
    return findings


def find_error_handling(root):
    findings = []
    has_boundary = False
    has_api = False
    has_route_handling = False
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in
                       (".git", "node_modules", ".next", "dist", "build")]
        for name in filenames:
            if name in ("error.tsx", "error.jsx", "global-error.tsx",
                        "ErrorBoundary.tsx", "error.vue"):
                has_boundary = True
            is_api = name in ("route.ts", "route.js") or "api/" in dirpath.replace(os.sep, "/")
            if is_api and name.endswith((".ts", ".js", ".py")):
                has_api = True
                text = read_text(os.path.join(dirpath, name))
                if ERROR_HANDLING.search(text):
                    has_route_handling = True
    if not has_boundary:
        findings.append(finding(
            "ERR-01", "MEDIUM", "app/", 0,
            "no error boundary (error.tsx / ErrorBoundary) - a thrown error is a white screen"))
    if has_api and not has_route_handling:
        findings.append(finding(
            "ERR-02", "MEDIUM", "api/", 0,
            "no API route with explicit error handling"))
    return findings
