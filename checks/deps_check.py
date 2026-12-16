# -*- coding: utf-8 -*-
"""Dependency integrity: declared vs locked, unpinned specs."""
import json
import os

from ._util import finding, read_text

DEP_FIELDS = ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies")


def _locked_names(lock):
    names = set()
    packages = lock.get("packages")
    if isinstance(packages, dict):
        for key in packages:
            if "node_modules/" in key:
                names.add(key.split("node_modules/")[-1])
        return names
    dependencies = lock.get("dependencies")
    if isinstance(dependencies, dict):
        names.update(dependencies.keys())
    return names


def find_dependency_issues(root):
    findings = []
    package = os.path.join(root, "package.json")
    lock = os.path.join(root, "package-lock.json")

    if os.path.isfile(package):
        try:
            with open(package, encoding="utf-8") as fh:
                data = json.load(fh)
        except ValueError:
            findings.append(finding("DEP-00", "HIGH", "package.json", 0, "invalid JSON"))
            data = {}
        declared = set()
        for field in DEP_FIELDS:
            for name, spec in (data.get(field) or {}).items():
                declared.add(name)
                if str(spec) in ("*", "latest", ""):
                    findings.append(finding(
                        "DEP-01", "MEDIUM", "package.json", 0,
                        "%s uses an unpinned spec: %s" % (name, spec)))
        if os.path.isfile(lock):
            try:
                with open(lock, encoding="utf-8") as fh:
                    locked = _locked_names(json.load(fh))
            except ValueError:
                locked = set()
                findings.append(finding("DEP-00", "HIGH", "package-lock.json", 0,
                                        "invalid JSON"))
            for name in sorted(declared - locked):
                findings.append(finding(
                    "DEP-02", "HIGH", "package.json", 0,
                    "phantom dependency (declared, not in the lockfile): " + name))
        else:
            findings.append(finding("DEP-03", "MEDIUM", "package.json", 0,
                                    "no package-lock.json - builds are not reproducible"))

    requirements = os.path.join(root, "requirements.txt")
    if os.path.isfile(requirements):
        for number, line in enumerate(read_text(requirements).splitlines(), 1):
            line = line.strip()
            if not line or line.startswith(("#", "-")):
                continue
            if "==" not in line:
                findings.append(finding(
                    "DEP-04", "MEDIUM", "requirements.txt", number,
                    "unpinned requirement: " + line, line))
    return findings
