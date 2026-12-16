# -*- coding: utf-8 -*-
"""Shared helpers for the VibeAuditBaran checks."""
import os

SOURCE_EXT = (".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte",
              ".py", ".html")
SKIP_DIRS = {
    ".git", "node_modules", "__pycache__", ".next", "dist", "build", ".venv",
    "venv", "coverage", ".turbo", ".cache", "target", ".output", ".svelte-kit",
}
MAX_BYTES = 512 * 1024


def iter_sources(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            if not name.lower().endswith(SOURCE_EXT):
                continue
            full = os.path.join(dirpath, name)
            if os.path.islink(full):
                continue
            try:
                if os.path.getsize(full) <= MAX_BYTES:
                    yield full
            except OSError:
                continue


def read_text(path):
    with open(path, "r", encoding="utf-8", errors="ignore") as fh:
        return fh.read()


def rel(path, root):
    return os.path.relpath(path, root).replace(os.sep, "/")


def finding(rule, severity, path, line, title, snippet=""):
    return {
        "rule": rule,
        "severity": severity,
        "file": path,
        "line": line,
        "title": title,
        "snippet": (snippet or "").strip()[:160],
    }
