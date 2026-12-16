# -*- coding: utf-8 -*-
"""Tests for VibeAuditBaran - standard library only."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import vibeaudit_baran as va  # noqa: E402
from checks import checkout_gate, deps_check, env_check, stubs  # noqa: E402


def write(root, rel_path, text):
    path = os.path.join(root, rel_path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


class VibeAuditTests(unittest.TestCase):
    def test_stub_handler(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, "src/App.tsx",
                  "export function A(){return <button onClick={() => {}}>x</button>}")
            found = stubs.find_stubs(tmp)
        self.assertEqual(found[0]["rule"], "STUB-01")
        self.assertEqual(found[0]["severity"], "HIGH")

    def test_mock_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, "src/List.tsx", "const mockData = [{id: 1}]\n")
            self.assertIn("STUB-03", {f["rule"] for f in stubs.find_stubs(tmp)})

    def test_env_missing_but_builtins_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, ".env.example", "NEXT_PUBLIC_API_URL=\n")
            write(tmp, "src/a.ts",
                  "const a=process.env.NEXT_PUBLIC_API_URL;"
                  "const b=process.env.SECRET_KEY;"
                  "const c=process.env.NODE_ENV;\n")
            found = env_check.find_env_issues(tmp)
        text = json.dumps(found)
        self.assertIn("ENV-01", text)
        self.assertIn("SECRET_KEY", text)
        self.assertNotIn("NODE_ENV", text)

    def test_env_without_example(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, "src/a.py", "import os\nx = os.getenv('API_KEY')\n")
            self.assertIn("ENV-02", {f["rule"] for f in env_check.find_env_issues(tmp)})

    def test_env_gitignore(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, ".env", "X=1\n")  # only the file name is inspected
            self.assertIn("ENV-03", {f["rule"] for f in env_check.find_env_issues(tmp)})
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, ".env", "X=1\n")
            write(tmp, ".gitignore", ".env\n")
            self.assertNotIn("ENV-03", {f["rule"] for f in env_check.find_env_issues(tmp)})

    def test_localhost_outside_tests_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, "src/api.ts", 'const u = "http://localhost:3000/api"\n')
            write(tmp, "tests/api.test.ts", 'const u = "http://localhost:3000/api"\n')
            found = env_check.find_url_issues(tmp)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["file"], "src/api.ts")

    def test_phantom_dependency(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, "package.json", json.dumps({"dependencies": {"lodash": "^4.0.0"}}))
            write(tmp, "package-lock.json", json.dumps({"packages": {
                "": {}, "node_modules/react": {"version": "19.0.0"}}}))
            rules = {f["rule"] for f in deps_check.find_dependency_issues(tmp)}
        self.assertIn("DEP-02", rules)

    def test_unpinned_spec_and_missing_lock(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, "package.json", json.dumps({"dependencies": {"x": "latest"}}))
            rules = {f["rule"] for f in deps_check.find_dependency_issues(tmp)}
        self.assertIn("DEP-01", rules)
        self.assertIn("DEP-03", rules)

    def test_requirements_unpinned_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, "requirements.txt", "flask==2.0.0\nrequests>=2\n")
            found = deps_check.find_dependency_issues(tmp)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["line"], 2)

    def test_checkout_live_key_and_missing_catch(self):
        live = "sk_" + "live_ABCDEFGHIJKLMNOPQRST"
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, "src/app/checkout/page.tsx",
                  '"use client"\nconst k = "%s"\nfetch("/api/checkout")\n' % live)
            rules = {f["rule"] for f in checkout_gate.find_checkout_issues(tmp)}
        self.assertIn("PAY-01", rules)
        self.assertIn("PAY-04", rules)

    def test_error_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, "src/app/page.tsx", "export default function Page(){return null}\n")
            self.assertIn("ERR-01", {f["rule"]
                                     for f in checkout_gate.find_error_handling(tmp)})
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, "src/app/error.tsx", '"use client"\n')
            self.assertNotIn("ERR-01", {f["rule"]
                                        for f in checkout_gate.find_error_handling(tmp)})

    def test_evaluate_scores_ready_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, "src/app/error.tsx", '"use client"\n')
            result = va.evaluate(tmp)
        self.assertEqual(result["score"], 30)
        self.assertEqual(result["grade"], "READY")
        self.assertEqual(result["max"], 30)

    def test_category_scoring(self):
        self.assertEqual(va.score_category([{"severity": "CRITICAL"}]), 0)
        self.assertEqual(va.score_category([{"severity": "HIGH"}]), 3)
        self.assertEqual(va.score_category(
            [{"severity": "MEDIUM"}, {"severity": "LOW"}]), 4)

    def test_render_html(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, "src/a.tsx", "onClick={() => {}}\n")
            result = va.evaluate(tmp)
            page = va.render_html(result)
        self.assertIn("VibeAuditBaran", page)
        self.assertIn(str(result["score"]), page)
        self.assertIn("STUB-01", page)

    def test_main_writes_html_and_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, "src/app/error.tsx", '"use client"\n')
            out = os.path.join(tmp, "report.html")
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                code = va.main([tmp, "--html", out, "--json"])
            self.assertEqual(code, 0)
            payload = json.loads(buffer.getvalue())
            self.assertEqual(payload["score"], 30)
            self.assertTrue(os.path.isfile(out))

    def test_fail_under(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, "src/a.tsx", "onClick={() => {}}\n")
            with contextlib.redirect_stdout(io.StringIO()):
                code = va.main([tmp, "--no-html", "--fail-under", "30"])
        self.assertEqual(code, 1)

    def test_missing_directory(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(va.main(["/definitely/not/here"]), 2)


if __name__ == "__main__":
    unittest.main()
