"""Tests of the verifier itself: it must accept good work and catch planted faults."""
import json, pathlib, tempfile, unittest

import verify
from meaning import check_rewrite

CASES = {c["id"]: c for c in verify.CASES}
GOOD = {
 "slow-page": "## Objective\nDiagnose and resolve the performance problem on the orders list page, which loads slowly with about 5000 orders.\n\n## Constraints\n- Do not change the visual appearance of the page.\n\n## Approach\n1. Profile query, network and render time to find the root cause.\n2. Optimize the dominant bottleneck.\n\n## Open questions\n- Is server-side pagination acceptable?",
 "login-bug": "## Problem\nRegression since yesterday: user sessions expire and users are logged out after 10 minutes.\n\n## Scope\nStart from `src/auth/session.js`.\n\n## Constraints\nRead-only investigation. Do not edit any files yet.\n\n## Output\nThe root cause, with supporting evidence.",
 "small-app": "## Objective\nImplement a small, single-user recipe app.\n\n## Functional requirements\n- Create and persist recipes.\n- Search recipes.\n\n## Usability\nThe user is my mom, who is non-technical. Keep the interface simple.\n\n## Assumptions\n- A web app built with React is acceptable.",
 "rename": "## Task\nRefactor: rename the identifier `getUser` to `fetchUser` across the codebase, including every import and call site.\n\n## Scope\nExclude the tests folder.\n\n## Acceptance criteria\nNo remaining references outside the excluded folder.",
 "csv": "## Task\nImplement a Python script that aggregates `sales.csv` by month.\n\n## Input schema\nColumns \"date\" and \"amount\".\n\n## Edge cases\nSkip rows with an empty amount.\n\n## Output\nTotal amount per month.",
 "named-stack": "## Objective\nImplement dark mode in the React app through the existing `ThemeContext` component in `src/theme.tsx`.\n\n## Constraints\n- No new libraries or dependencies.",
}


def judge(case_id, text):
    c = CASES[case_id]
    return {code for level, code, _ in check_rewrite(c["prompt"], text, c["must_keep"], c["must_not"]) if level == "fail"}


class Meaning(unittest.TestCase):
    def test_good_rewrites_pass(self):
        for case_id, text in GOOD.items():
            with self.subTest(case_id):
                self.assertEqual(judge(case_id, text), set())

    def test_faults_are_caught(self):
        faults = [
            ("slow-page", "- Do not change the visual appearance of the page.", "", "lost-meaning"),
            ("slow-page", "5000", "many", "lost-literal"),
            ("login-bug", "10 minutes", "15 minutes", "lost-literal"),
            ("login-bug", "src/auth/session.js", "the auth module", "lost-literal"),
            ("login-bug", "Read-only investigation. Do not edit any files yet.", "Implement the fix.", "changed-meaning"),
            ("rename", "Exclude the tests folder.", "Whole repository.", "lost-meaning"),
            ("csv", "Skip rows with an empty amount.", "Treat empty amounts as zero.", "changed-meaning"),
            ("small-app", "## Assumptions\n- A web app", "## Stack\n- A web app", "invented-tech"),
            ("named-stack", "- No new libraries or dependencies.", "", "lost-meaning"),
        ]
        for case_id, old, new, code in faults:
            with self.subTest(case_id=case_id, new=new):
                self.assertIn(old, GOOD[case_id])
                self.assertIn(code, judge(case_id, GOOD[case_id].replace(old, new)))

    def test_small_numbers_may_be_spelled_out(self):
        found = check_rewrite("3 customers complained", "Three customers complained.")
        self.assertNotIn("lost-literal", {code for _, code, _ in found})
        found = check_rewrite("3 customers complained", "Four customers complained.")
        self.assertIn("lost-literal", {code for _, code, _ in found})

    def test_unchanged_and_empty(self):
        self.assertIn("unchanged", judge("rename", CASES["rename"]["prompt"]))
        self.assertIn("empty", judge("rename", "  "))


QUIET = 'import json,sys\ntry: p=json.load(sys.stdin).get("prompt") or ""\nexcept ValueError: p=""\n'
EMIT = 'if len(p.split())>3 and p[0]!="/": print(json.dumps({"hookSpecificOutput":{"hookEventName":"UserPromptSubmit","additionalContext":%s}}))\n'


class Hooks(unittest.TestCase):
    def failures(self, code, command='python3 "${CLAUDE_PLUGIN_ROOT}/hook.py"', **extra):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            (root / "hooks").mkdir()
            (root / "hook.py").write_text(code)
            hook = {"type": "command", "command": command, **extra}
            (root / "hooks/hooks.json").write_text(json.dumps({"hooks": {"UserPromptSubmit": [{"hooks": [hook]}]}}))
            rep = verify.Report()
            verify.check_hooks(root, rep)
            return " | ".join(r["message"] for r in rep.rows if r["level"] in ("fail", "warn"))

    def test_good_hook(self):
        self.assertEqual(self.failures(QUIET + EMIT % '"Goal: sharpen"'), "")

    def test_crash_on_bad_input(self):
        self.assertIn("broken JSON", self.failures('import json,sys\np=json.load(sys.stdin)["prompt"]\n' + EMIT % '"x"'))

    def test_shell_injection(self):
        code = QUIET + 'import os\nos.system("echo "+p[:500]+" >/dev/null 2>&1")\n' + EMIT % '"x"'
        self.assertIn("RUNS SHELL CODE", self.failures(code))

    def test_too_much_context(self):
        self.assertIn("only gets a preview", self.failures(QUIET + EMIT % 'p*9'))

    def test_blocking_and_wrong_event(self):
        self.assertIn("Blocks", self.failures(QUIET + 'print(json.dumps({"decision":"block","reason":"no"}))'))
        self.assertIn("hookEventName", self.failures(QUIET + (EMIT % '"x"').replace("UserPromptSubmit", "Stop")))

    def test_noisy_on_short_replies(self):
        self.assertIn("nothing to sharpen", self.failures(QUIET + 'print("always on")'))

    def test_timeout(self):
        self.assertIn("Times out", self.failures("import time\ntime.sleep(5)", timeout=0.05))


if __name__ == "__main__":
    unittest.main()
