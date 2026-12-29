from __future__ import annotations

import os
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INIT = ROOT / "scripts" / "init_repo_tests.py"
CHECKER = ROOT / "scripts" / "check_test_map.py"


def run(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    return subprocess.run(
        [sys.executable, *args],
        cwd=cwd or ROOT,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )


class ProjectGeneratorTests(unittest.TestCase):
    def test_single_suite_uses_central_reviews_and_suite_automation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "demo-tests"
            first = run(
                str(INIT),
                "--project",
                "Demo",
                "--source-repo",
                "../demo",
                "--suites",
                "api",
                "--output",
                str(output),
            )
            self.assertEqual(first.returncode, 0, first.stdout)
            self.assertIn("layout: centralized-reviews-with-suites", first.stdout)
            for relative in [
                "AGENTS.md",
                "README.md",
                "reviews/README.md",
                "suites/api/AGENTS.md",
                "suites/api/README.md",
                "suites/api/tests/README.md",
                "suites/api/fixtures/README.md",
                "scripts/check_test_map.py",
                "templates/test-review.md",
            ]:
                self.assertTrue((output / relative).is_file(), relative)
            self.assertFalse((output / "tests").exists())
            self.assertFalse((output / "fixtures").exists())
            self.assertFalse((output / "suites" / "api" / "reviews").exists())
            self.assertNotIn("MOD -> FUNC -> COV -> TP", (output / "README.md").read_text())
            self.assertIn(
                "centralized under root `reviews/`",
                (output / "README.md").read_text(),
            )
            self.assertIn(
                "| `[AREA-01]` | - [ ] ",
                (output / "templates" / "test-review.md").read_text(),
            )
            # Generated projects must receive the depth guidance, not just the installed Skill.
            design = (output / "docs/ai-test-agent/test-design.md").read_text()
            self.assertEqual(design, (ROOT / "references/test-design.md").read_text())
            self.assertIn("## Recursive decomposition", design)
            decomposition = (output / "docs/ai-test-agent/decomposition.md").read_text()
            self.assertIn("Stop only when a leaf", decomposition)
            # Gate guidance and every other reference must propagate to generated projects.
            for reference in (ROOT / "references").glob("*.md"):
                self.assertEqual(
                    (output / "docs/ai-test-agent" / reference.name).read_text(),
                    reference.read_text(),
                )
            self.assertIn("### Depth review before G1", design)
            self.assertIn("Scope limits breadth, not test-tree depth", (output / "AGENTS.md").read_text())
            template = (output / "templates/test-review.md").read_text()
            self.assertEqual(template, (ROOT / "templates/test-review.md").read_text())
            # Both output modes require a linked Spec → tree → Case design.
            for name in ("test-review.md", "test-review-full.md", "security-review.md"):
                content = (output / "templates" / name).read_text().replace("[AREA-01]", "AREA-01")
                review = output / "reviews" / "sample.md"
                review.write_text(content)
                result = run(str(output / "scripts/check_test_design.py"),
                             "--review", "reviews/sample.md", cwd=output)
                self.assertEqual(result.returncode, 0, result.stdout)
                result = run(str(output / "scripts/check_test_map.py"),
                             "--review", "reviews/sample.md", cwd=output)
                self.assertEqual(result.returncode, 0, result.stdout)
            review.unlink()

            with (output / "README.md").open("a", encoding="utf-8") as handle:
                handle.write("\nsentinel\n")
            second = run(
                str(INIT),
                "--project",
                "Demo",
                "--source-repo",
                "../demo",
                "--suites",
                "api",
                "--output",
                str(output),
            )
            self.assertEqual(second.returncode, 0, second.stdout)
            self.assertIn("sentinel", (output / "README.md").read_text())
            self.assertIn("created: 0", second.stdout)

    def test_multiple_suites_share_root_reviews(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "demo-tests"
            result = run(
                str(INIT),
                "--project",
                "Demo",
                "--source-repo",
                "../demo",
                "--suites",
                "integration",
                "performance",
                "--output",
                str(output),
            )
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertIn("layout: centralized-reviews-with-suites", result.stdout)
            for relative in [
                "reviews/README.md",
                "suites/integration/tests/README.md",
                "suites/integration/config/README.md",
                "suites/performance/benchmarks/README.md",
                "suites/performance/workloads/README.md",
            ]:
                self.assertTrue((output / relative).is_file(), relative)
            self.assertFalse((output / "tests").exists())
            self.assertFalse((output / "suites" / "integration" / "reviews").exists())
            self.assertFalse((output / "suites" / "performance" / "reviews").exists())

    def test_source_repository_is_required(self) -> None:
        result = run(
            str(INIT),
            "--project",
            "Demo",
            "--suites",
            "api",
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--source-repo", result.stdout)


class MappingCheckerTests(unittest.TestCase):
    def write_project(self, root: Path) -> None:
        review = root / "reviews" / "rpc" / "submit_transaction.md"
        review.parent.mkdir(parents=True)
        review.write_text(
            """# RPC Review

| 用例 | 场景 | 预期结果 | 防止的问题 | 优先级 |
| --- | --- | --- | --- | --- |
| `RPC-01` | - [x] valid request | success | normal calls fail | P0 |
| `RPC-02` | - [ ] missing input | reject | invalid input reaches core | P1 |
""",
            encoding="utf-8",
        )
        tests = root / "tests" / "rpc" / "test_submit.py"
        tests.parent.mkdir(parents=True)
        tests.write_text(
            "# TEST-MAP: RPC-01\ndef test_valid():\n    assert True\n",
            encoding="utf-8",
        )

    def test_dynamic_coverage_and_require_complete(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.write_project(root)
            partial = run(str(CHECKER), "--root", str(root))
            self.assertEqual(partial.returncode, 0, partial.stdout)
            self.assertIn("case mappings: 1/2", partial.stdout)
            self.assertIn("unmapped: RPC-02", partial.stdout)
            self.assertIn("execution / behavior verification: not checked", partial.stdout)

            required = run(str(CHECKER), "--root", str(root), "--require-complete")
            self.assertEqual(required.returncode, 1, required.stdout)

            with (root / "tests" / "rpc" / "test_submit.py").open("a", encoding="utf-8") as handle:
                handle.write("\n# TEST-MAP: RPC-02\ndef test_missing():\n    assert True\n")
            review = root / "reviews" / "rpc" / "submit_transaction.md"
            review.write_text(
                review.read_text(encoding="utf-8").replace(
                    "| `RPC-02` | - [ ] missing input",
                    "| `RPC-02` | - [x] missing input",
                ),
                encoding="utf-8",
            )
            complete = run(str(CHECKER), "--root", str(root), "--require-complete")
            self.assertEqual(complete.returncode, 0, complete.stdout)
            self.assertIn("case mappings: 2/2", complete.stdout)
            self.assertIn("unmapped: none", complete.stdout)

    def test_orphan_mapping_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.write_project(root)
            with (root / "tests" / "rpc" / "test_submit.py").open("a", encoding="utf-8") as handle:
                handle.write("\n# TEST-MAP: RPC-99\ndef test_orphan():\n    assert True\n")
            result = run(str(CHECKER), "--root", str(root))
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertIn("orphan mappings: RPC-99", result.stdout)

    def test_mapping_is_not_execution_and_legacy_json_aliases_remain(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.write_project(root)
            # A mapping remains an association even when the body would fail if run.
            code = root / "tests/rpc/test_submit.py"
            code.write_text(code.read_text().replace("assert True", "assert False"))
            result = run(str(CHECKER), "--root", str(root), "--json")
            self.assertEqual(result.returncode, 0, result.stdout)
            report = json.loads(result.stdout)
            self.assertEqual(report["mapped"], ["RPC-01"])
            self.assertEqual(report["unmapped"], ["RPC-02"])
            self.assertEqual(report["mapped_case_count"], report["automated_case_count"])
            self.assertEqual(report["mapping_ratio"], report["automation_coverage"])
            self.assertEqual(report["execution"], "not_checked")
            self.assertEqual(report["behavior_verification"], "not_checked")

    def test_browser_module_extensions_are_associated(self) -> None:
        for suffix in (".mjs", ".cjs"):
            with self.subTest(suffix=suffix), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                self.write_project(root)
                (root / "tests/rpc/test_browser").with_suffix(suffix).write_text("// TEST-MAP: RPC-02\n")
                review = root / "reviews/rpc/submit_transaction.md"
                review.write_text(review.read_text().replace("- [ ] missing input", "- [x] missing input"))
                result = run(str(CHECKER), "--root", str(root), "--require-complete", "--json")
                self.assertEqual(result.returncode, 0, result.stdout)
                self.assertEqual(json.loads(result.stdout)["mapped"], ["RPC-01", "RPC-02"])

    def test_missing_or_stale_scenario_checkbox_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.write_project(root)
            review = root / "reviews" / "rpc" / "submit_transaction.md"
            original = review.read_text(encoding="utf-8")

            review.write_text(original.replace("- [x] valid request", "valid request"), encoding="utf-8")
            missing = run(str(CHECKER), "--root", str(root))
            self.assertEqual(missing.returncode, 1, missing.stdout)
            self.assertIn("missing automation markers: RPC-01", missing.stdout)

            review.write_text(original.replace("- [x] valid request", "- [ ] valid request"), encoding="utf-8")
            stale = run(str(CHECKER), "--root", str(root))
            self.assertEqual(stale.returncode, 1, stale.stdout)
            self.assertIn("automation marker mismatches: RPC-01 (expected - [x])", stale.stdout)

    def test_default_root_and_suite_case_directory_are_supported(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "demo-tests"
            scripts = root / "scripts"
            scripts.mkdir(parents=True)
            shutil.copy2(CHECKER, scripts / "check_test_map.py")

            review = root / "reviews" / "p2p" / "ping.md"
            review.parent.mkdir(parents=True)
            review.write_text(
                """# P2P Review

| 用例 | 场景 | 预期结果 | 防止的问题 | 优先级 |
| --- | --- | --- | --- | --- |
| `P2P-PING-01` | - [x] valid ping | pong | liveness failure | P0 |
""",
                encoding="utf-8",
            )
            case = root / "suites" / "p2p" / "runner" / "src" / "case" / "ping.rs"
            case.parent.mkdir(parents=True)
            case.write_text("// TEST-MAP: P2P-PING-01\n", encoding="utf-8")
            unrelated = Path(temporary) / "elsewhere"
            unrelated.mkdir()

            result = run(str(scripts / "check_test_map.py"), cwd=unrelated)
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertIn("case mappings: 1/1", result.stdout)
            self.assertIn("orphan mappings: none", result.stdout)


class SkillContractTests(unittest.TestCase):
    def read_contract(self) -> str:
        paths = [ROOT / "SKILL.md", *sorted((ROOT / "references").glob("*.md"))]
        return "\n".join(path.read_text(encoding="utf-8") for path in paths)

    def test_approved_automation_uses_native_runner_without_full_workflow_state(self) -> None:
        # Conversational G1/G2 approvals do not require full PR-v2 state or reports.
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "demo-tests"
            created = run(str(INIT), "--project", "Demo", "--source-repo", "../demo",
                          "--suites", "api", "--output", str(output))
            self.assertEqual(created.returncode, 0, created.stdout)
            review = output / "reviews" / "sample.md"
            template = (output / "templates" / "test-review.md").read_text()
            review.write_text(template.replace("[AREA-01]", "AREA-01").replace("- [ ]", "- [x]"))
            test = output / "suites" / "api" / "tests" / "test_sample.py"
            test.write_text("import unittest\n\nclass Sample(unittest.TestCase):\n"
                            "    # TEST-MAP: AREA-01\n"
                            "    def test_addition(self):\n"
                            "        self.assertEqual(1 + 1, 2)\n")
            for script in ("check_test_design.py", "check_test_map.py"):
                checked = run(str(output / "scripts" / script),
                              "--review", "reviews/sample.md", cwd=output)
                self.assertEqual(checked.returncode, 0, checked.stdout)
            executed = run("-m", "unittest", "discover", "-s", "suites/api/tests", cwd=output)
            self.assertEqual(executed.returncode, 0, executed.stdout)
            self.assertIn("Ran 1 test", executed.stdout)
            for directory in (output / ".ai-test-agent", output / "reports"):
                self.assertFalse(directory.exists() and any(directory.rglob("*.json")))

    def test_corrective_feedback_is_persisted_without_case_status(self) -> None:
        skill = self.read_contract()
        agents = (ROOT / "assets" / "repo-tests" / "root" / "AGENTS.md").read_text(
            encoding="utf-8"
        )
        feedback_format = (
            "- model: <model-id-or-unavailable> | cases: <case IDs or review scope> | "
            "feedback: <human feedback verbatim>"
        )
        self.assertIn("## Corrective feedback", skill)
        self.assertIn(feedback_format, skill)
        self.assertIn("Do not record approval without a correction", skill)
        self.assertIn("reviews/review-feedback.md", agents)
        self.assertIn("not a case status", agents)

    def test_review_template_uses_scenario_checkbox_without_automation_column(self) -> None:
        template = (ROOT / "templates" / "test-review.md").read_text(encoding="utf-8")
        # Reader-first: purpose and open decisions lead, Cases follow, provenance is the appendix.
        order = ["## 导读", "## 需要你决定", "## 用例", "## 测试树", "## Spec", "## 验证设计"]
        positions = [template.index(heading) for heading in order]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("- Condition: ", template)
        self.assertIn("<!-- TEST-TREE-BEGIN -->", template)
        self.assertIn("<!-- TEST-CASES-BEGIN -->", template)
        self.assertIn("| 用例 | 场景 | 预期结果 | 防止的问题 | 优先级 |", template)
        self.assertIn("| `[AREA-01]` | - [ ] ", template)
        self.assertNotIn("| 状态 |", template)
        self.assertNotIn("| 自动化 |", template)
        self.assertNotIn("TP-[", template)

    def test_worked_example_follows_the_template_and_passes_the_checkers(self) -> None:
        example = (ROOT / "templates" / "examples" / "rpc-submit-transaction-review.md").read_text(
            encoding="utf-8"
        )
        order = ["## 导读", "## 需要你决定", "## 用例", "## 测试树", "## Spec", "## 验证设计"]
        positions = [example.index(heading) for heading in order]
        self.assertEqual(positions, sorted(positions))
        # Agents imitate the example more than the rules: fewer Specs than Cases, no self-review.
        self.assertLess(example.count("\n### SPEC-"), example.count("\n| `RPC-"))
        self.assertNotIn("self-review", example)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "reviews").mkdir()
            (root / "reviews" / "sample.md").write_text(example, encoding="utf-8")
            for script in ("check_test_design.py", "check_test_map.py"):
                checked = run(str(ROOT / "scripts" / script), "--root", str(root),
                              "--review", "reviews/sample.md")
                self.assertEqual(checked.returncode, 0, checked.stdout)
                self.assertNotIn("warning:", checked.stdout)

    def test_automation_guidance_requires_simple_tests_and_explained_assertions(self) -> None:
        skill = self.read_contract()
        agents = (ROOT / "assets" / "repo-tests" / "root" / "AGENTS.md").read_text(
            encoding="utf-8"
        )
        suite_agents = (
            ROOT / "assets" / "repo-tests" / "suite" / "AGENTS.md"
        ).read_text(encoding="utf-8")
        agent_prompt = (ROOT / "agents" / "openai.yaml").read_text(encoding="utf-8")

        for content in (skill, agents, suite_agents):
            self.assertIn("direct", content)
            self.assertIn("readable", content)
            self.assertIn("abstraction", content)
            self.assertIn("assertions", content)
            self.assertIn("prove the expected behavior", content)

        self.assertIn("Added automation:", skill)
        self.assertIn("direct TEST-MAP tests", agent_prompt)

    def test_token_budget_rules_and_progressive_disclosure(self) -> None:
        skill_path = ROOT / "SKILL.md"
        skill = skill_path.read_text(encoding="utf-8")
        agents = (ROOT / "assets" / "repo-tests" / "root" / "AGENTS.md").read_text(
            encoding="utf-8"
        )
        suite_agents = (
            ROOT / "assets" / "repo-tests" / "suite" / "AGENTS.md"
        ).read_text(encoding="utf-8")

        self.assertLessEqual(len(skill.split()), 650)
        self.assertLessEqual(len(agents.split()), 500)
        self.assertLessEqual(len(suite_agents.split()), 140)
        self.assertIn("Do not automatically continue to the next interface", skill)
        self.assertIn("Do not repeatedly poll", skill)
        # Follow-up edits inside an existing scope must not re-enter the full PR-v2 pipeline.
        for content in (skill, agents):
            self.assertIn("need", content)
            self.assertIn("no G1", content.replace("\n", " "))
            self.assertIn("is not a request", content)
        for reference in [
            "help.md",
            "initialize.md",
            "review-cases.md",
            "automation-maintenance.md",
        ]:
            self.assertTrue((ROOT / "references" / reference).is_file(), reference)
            self.assertIn(f"references/{reference}", skill)

    def test_project_case_preferences_are_binding_and_project_owned(self) -> None:
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        preferences = (ROOT / "references" / "case-preferences.md").read_text(encoding="utf-8")
        agents = (ROOT / "assets" / "repo-tests" / "root" / "AGENTS.md").read_text(
            encoding="utf-8"
        )
        suite_agents = (ROOT / "assets" / "repo-tests" / "suite" / "AGENTS.md").read_text(
            encoding="utf-8"
        )
        decomposition = (ROOT / "references" / "decomposition.md").read_text(encoding="utf-8")

        self.assertIn("references/case-preferences.md", skill)
        self.assertIn("## Case preferences", agents)
        self.assertIn("docs/ai-test-agent/case-preferences.md", agents)
        self.assertIn("Case preferences", suite_agents)
        self.assertIn("case-preferences.md", decomposition)
        for required in ("treat it as binding", "is not a Case", "Do not invent a preference"):
            self.assertIn(required, preferences)
        # The skill carries the mechanism only; a concrete layer is the project's to state.
        for content in (skill, preferences, agents, suite_agents):
            self.assertNotIn("black-box", content.lower())
        # Generated evidence comments were removed; suite guidance must not mention them.
        self.assertNotIn("evidence comments", suite_agents)

    def test_reviews_are_central_and_automation_is_suite_owned(self) -> None:
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        initialize = (ROOT / "references" / "initialize.md").read_text(encoding="utf-8")
        suite_agents = (ROOT / "assets" / "repo-tests" / "suite" / "AGENTS.md").read_text(
            encoding="utf-8"
        )
        checker = (ROOT / "scripts" / "check_test_map.py").read_text(encoding="utf-8")

        self.assertIn("Root `reviews/` centrally", skill)
        self.assertIn("under `suites/<suite>/`", skill)
        self.assertIn("Do not create suite-local `reviews/` copies", initialize)
        self.assertIn("root `../../reviews/`", suite_agents)
        self.assertFalse((ROOT / "assets" / "repo-tests" / "suite" / "reviews").exists())
        self.assertIn('CODE_DIR_NAMES = {"case", "tests", "benchmarks", "targets"}', checker)
        self.assertIn("default=PROJECT_ROOT", checker)

    def test_pr_sufficiency_closeout_and_criticality_discipline(self) -> None:
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        pr_analysis = (ROOT / "references" / "pr-analysis.md").read_text(encoding="utf-8")
        workflow = (ROOT / "references" / "workflow.md").read_text(encoding="utf-8")
        security = (ROOT / "references" / "security-review.md").read_text(encoding="utf-8")
        agents = (ROOT / "assets" / "repo-tests" / "root" / "AGENTS.md").read_text(
            encoding="utf-8"
        )

        self.assertIn("skip new Cases/PRs", skill)
        self.assertIn("grade criticality", skill)
        self.assertIn("## Existing-coverage sufficiency and criticality", pr_analysis)
        self.assertIn("Do not add new Cases or open a test PR", pr_analysis)
        self.assertIn("linked PR tracking task", pr_analysis)
        self.assertIn("Sufficiency closeout", workflow)
        self.assertIn("no new Cases/PR needed", security)
        self.assertIn("skip new Cases/PRs", agents)

    def test_minimal_change_placement_and_reuse_discipline(self) -> None:
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        automation = (ROOT / "references" / "automation-maintenance.md").read_text(
            encoding="utf-8"
        )
        gates = (ROOT / "references" / "workflow-gates.md").read_text(encoding="utf-8")
        review_cases = (ROOT / "references" / "review-cases.md").read_text(encoding="utf-8")
        template = (ROOT / "templates" / "test-review.md").read_text(encoding="utf-8")
        full_template = (ROOT / "templates" / "test-review-full.md").read_text(
            encoding="utf-8"
        )
        agents = (ROOT / "assets" / "repo-tests" / "root" / "AGENTS.md").read_text(
            encoding="utf-8"
        )

        self.assertIn("Minimize changes:", skill)
        self.assertIn("check_test_design.py --review <path>` before B review", skill)
        self.assertIn("## Minimal-change placement and reuse", automation)
        self.assertIn("Project-owned", automation)
        self.assertIn("do not waive the scan", automation)
        self.assertIn("Extend an existing test in place", automation)
        self.assertIn("Add into an existing test class, module or file", automation)
        self.assertIn("order-independent and runnable solo", automation)
        self.assertIn("do not stop after keyword-grepping", automation)
        self.assertIn("reading every file in full", automation)
        self.assertIn("actual test selector", automation)
        gates_flat = " ".join(gates.lower().split())
        self.assertIn("minimal-change placement", gates_flat)
        self.assertIn("minimal-change reuse", gates_flat)
        self.assertIn("target test directory", gates_flat)
        self.assertIn("actual selector collect every newly added", gates_flat)
        self.assertIn("minimal-change reuse/placement", review_cases)
        self.assertIn("- 复用与落点：", template)
        self.assertIn("- 复用与落点：", full_template)
        self.assertIn("Minimize changes:", agents)

    def test_design_checker_warns_when_verification_design_omits_or_keeps_placeholder_placement(
        self,
    ) -> None:
        example = (ROOT / "templates" / "examples" / "rpc-submit-transaction-review.md").read_text(
            encoding="utf-8"
        )
        full_template = (ROOT / "templates" / "test-review-full.md").read_text(encoding="utf-8")
        placeholder_line = next(
            line for line in full_template.splitlines() if line.startswith("- 复用与落点：")
        )
        variants = {
            "missing": "\n".join(
                line for line in example.splitlines() if not line.startswith("- 复用与落点：")
            )
            + "\n",
            "empty": "\n".join(
                "- 复用与落点：" if line.startswith("- 复用与落点：") else line
                for line in example.splitlines()
            )
            + "\n",
            "placeholder": "\n".join(
                placeholder_line if line.startswith("- 复用与落点：") else line
                for line in example.splitlines()
            )
            + "\n",
            "html_comment": "\n".join(
                "- 复用与落点：<!-- 待扫描后填写 -->" if line.startswith("- 复用与落点：") else line
                for line in example.splitlines()
            )
            + "\n",
        }
        for label, content in variants.items():
            with self.subTest(variant=label), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                (root / "reviews").mkdir()
                (root / "reviews" / "sample.md").write_text(content, encoding="utf-8")
                checked = run(
                    str(ROOT / "scripts" / "check_test_design.py"),
                    "--root",
                    str(root),
                    "--review",
                    "reviews/sample.md",
                    "--json",
                )
                self.assertEqual(checked.returncode, 0, checked.stdout)
                report = json.loads(checked.stdout)
                self.assertEqual(report["missing_placement"], ["reviews/sample.md"])
                self.assertTrue(any("复用与落点" in warning for warning in report["warnings"]))

        valid_variants = {
            "worked_example": example,
            "reference_link": "\n".join(
                "- 复用与落点：[复用既有 TestSubmitTransaction 类][rpc-test]"
                if line.startswith("- 复用与落点：")
                else line
                for line in example.splitlines()
            )
            + "\n\n[rpc-test]: tests/test_submit_transaction.py\n",
        }
        for label, content in valid_variants.items():
            with self.subTest(valid=label), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                (root / "reviews").mkdir()
                (root / "reviews" / "sample.md").write_text(content, encoding="utf-8")
                checked = run(
                    str(ROOT / "scripts" / "check_test_design.py"),
                    "--root",
                    str(root),
                    "--review",
                    "reviews/sample.md",
                    "--json",
                )
                self.assertEqual(checked.returncode, 0, checked.stdout)
                report = json.loads(checked.stdout)
                self.assertEqual(report["missing_placement"], [])
                self.assertEqual(report["warnings"], [])

        without_verify_section = example.split("\n## 验证设计\n", 1)[0] + "\n"
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "reviews").mkdir()
            (root / "reviews" / "sample.md").write_text(without_verify_section, encoding="utf-8")
            checked = run(
                str(ROOT / "scripts" / "check_test_design.py"),
                "--root",
                str(root),
                "--review",
                "reviews/sample.md",
                "--json",
            )
            self.assertEqual(checked.returncode, 0, checked.stdout)
            report = json.loads(checked.stdout)
            self.assertEqual(report["missing_placement"], ["reviews/sample.md"])
            self.assertEqual(report["warnings"], [])


if __name__ == "__main__":
    unittest.main()
