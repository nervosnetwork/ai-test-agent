# Automation and maintenance

1. Reuse project instructions, source checkout, affected rows, mappings and current gate confirmations.
   Follow [workflow-gates.md](workflow-gates.md): G1 requires completed documents, B review and human
   approval; then implement only the first Case and stop at G2 for standards confirmation.
2. Follow [Minimal-change placement and reuse](#minimal-change-placement-and-reuse) before adding any
   new test file, class, fixture or helper. After G2 confirmation, implement the remaining confirmed
   Cases automatically using that example. Implement direct, readable tests with native
   runners/fixtures. Avoid abstraction that hides assertions which prove the expected behavior. Keep
   setup/action/oracle visible; group shared setup.
3. Synchronize all affected inputs, actions, assertions, mappings and scenario checkboxes. Remove obsolete
   mappings after merges/deletions. Wording-only changes need alignment inspection, not automatic rewrites.
4. Run focused deterministic tests, `check_test_design.py --review <path>` and
   `check_test_map.py --review <path>` once after the batch. Broaden
   for affected shared dependencies, not by default. Bound live-network retries; inspect CI once.

## Minimal-change placement and reuse

Prefer the smallest code and harness change that cleanly proves the new Case. Project-owned
placement rules in root `AGENTS.md` decide where tests belong (directories, naming, base classes);
they do not waive the scan and justification required before creating a new file, class or harness:

1. **Extend an existing test in place** when an existing test in the target area shares the same
   operation and oracle. Add the new inputs or assertions there while keeping existing assertions,
   Case IDs and `TEST-MAP` comments intact.
2. **Add into an existing test class, module or file** when the scenario is independent and a
   compatible test class, module or file already exists in the target directory. "Compatible" means
   same base class and fixture lifecycle, no changes required to existing setup, no impact on
   existing tests, order-independent and runnable solo, and acceptable CI job duration. Share its
   class/module environment setup, helpers and CI entry rather than creating another file or
   cluster/node harness.
3. **Create a new file, test class, fixture or CI job only as a last resort** when existing classes
   have incompatible configuration/fixtures or no suitable home exists in the target directory. State
   which existing files/classes were checked and why each cannot be reused.

Before creating a new test file, class or harness, **do not stop after keyword-grepping one API or
feature name**. List target-directory files and test classes, and inspect their class declarations,
base classes, setup/config overrides, shared helpers and CI collection entry points rather than
reading every file in full. Reuse existing wait, query, setup, restart and assertion helpers as well
as existing CI jobs and their preinstalled dependencies/binaries instead of duplicating helpers or
adding ad-hoc orchestration scripts. For every newly added test, class, file or directory, verify
that the test runner and CI's actual test selector collect it (for example, class- or
selector-filtered CI jobs will silently skip a new isolated class added to an existing file).

Use `verification-quality.md` to check oracle independence, actual entry/observation and rejection
layer before counting a Case as validated. When execution results are requested, use the existing
full PR-v2 runner or the compact native receipt in `execution-evidence.md`; no full PR-v2 setup is
needed merely to record a command. Keep association, reported execution and proven behavior separate.

Report changed IDs, command/result/exit status and any actual gap or next decision. Mapping presence
is not assertion coverage or execution. Avoid per-case success explanations and extra summary files.
Never weaken expectations or modify product code merely to turn a run green.

Follow-up renames, moves, style cleanups and runner fixes that keep intent and assertions stay on this
compact path even inside a PR-v2 scope: no G1, B call, freeze or report. Edit, run focused tests, hand off.

For ordinary PR impact use the compact route in `pr-analysis.md`. For an active or explicitly requested
full PR-v2 scope, follow `coverage-review.md` after G2 and batch implementation: freeze implementation,
independent B coverage evidence and frozen execution, without a final human gate.
Changed design returns to G1; changed test dependencies return to B coverage review automatically.
Compact work claims only its actual B design review, not independently reviewed implementation coverage.

## Test comment format

For Python mapped tests, keep `# TEST-MAP: <CASE-ID>` above the test definition (above any decorators).
Start the function with a Chinese docstring listing the scenario steps as `1.`, `2.`, `3.`, …:
describe setup/actions and the observable checks, not implementation trivia. Before each corresponding
code block, add a concise `# 1. …`, `# 2. …`, … comment with matching numbering and meaning.
Use as many steps as the scenario needs; three is an example, not a fixed count. Separate step blocks
with blank lines. Keep comments aligned when actions or assertions change; retain Case IDs and behavior
for comment-only edits. Other languages use native comments for the same structure.

Format example (ellipses stand for existing test code, not an executable test implementation):

```python
# TEST-MAP: VT2-45
def test_locally_rejected_slow_transaction_recovers_when_conflict_is_replaced(self):
    """
    1. 慢交易 A 网络超时后隔离对端；快速交易 B 占用 A 的输入。
    2. 本地提交 A，检查手续费不足以替换 B 而返回 RBFRejected。
    3. 交易 C 替换 B 后释放 A 的输入；不重交 A，检查它自动恢复并确认。
    """
    # 1. 构造 A 超时后隔离对端、B 占用 A 输入的状态。
    ...

    # 2. 本地提交 A，断言因替换手续费不足而返回 RBFRejected。
    ...

    # 3. 用 C 替换 B；不重交 A，断言 A 自动恢复并确认。
    ...
```
