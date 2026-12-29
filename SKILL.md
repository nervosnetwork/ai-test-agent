---
name: ai-test-agent
description: Design and validate standalone acceptance tests or requested security reviews with independent oracles, stable Case IDs and reproducible evidence. Use for case review, mapped-test maintenance or PR test impact; skip routine unit-test edits without review documents.
---

# AI Test Agent

Root `reviews/` centrally holds test intent; executable tests live under `suites/<suite>/`.
Case ID = Test Point ID. Preserve IDs; no duplicate case/status ledgers.

## Default: focused, compact

- Complete the requested scope through both gates. Do not automatically continue to the next interface.
- Use [workflow](references/workflow.md) for scope and authorization; end-to-end requests do not replace G1/G2.
- Read project instructions, affected rows/mappings and references; reuse existing design.
- Obey root `AGENTS.md` [Case preferences](references/case-preferences.md): failing leaves are untestable, not designed.
- If existing regression tests cover a PR's core fix, skip new Cases/PRs and sync to the linked task;
  grade criticality ([pr-analysis](references/pr-analysis.md)).
- Compact work includes B review, not full PR-v2 state unless requested or required.
  Existing `.ai-test-agent/` state alone is not a request; preserve active gates. Intent-preserving
  follow-up edits need no G1, B call, freeze or report.
- Use native runners, fixtures, style and bundled evidence tools (no ad hoc scripts);
  isolated builds are allowed.
- Scope limits breadth, not depth. Split distinct observable outcomes; group variations sharing
  setup/action/oracle; mark unread branches with resume points.
- Reviews require **Spec → 测试树 → 用例**. State oracle, entry, observation and layer
  outside the table; follow [verification quality](references/verification-quality.md).
- Run focused tests and checkers once; broaden only for shared impact. Bound retries.
  Do not repeatedly poll CI or reread unchanged files.

## Review and implementation

Use [templates/test-review.md](templates/test-review.md) reader-first (导读, 需要你决定, 用例, then tree/Spec) with its five-column Case table.

Rows state precondition/action and observable result. P0/P1/P2 mean blocker/important/edge.
Use `待确认：<decision>` for unresolved expectations. `[x]` means `TEST-MAP` exists, not pass.

Follow [workflow-gates](references/workflow-gates.md):
1. **G1 — documents:** complete selected documents and independent B review, address findings,
   then stop for user review. No automation yet.
2. **G2 — first case:** after G1 approval, implement only one representative Case;
   show code and focused check result, then stop for standards confirmation.
After G2 approval, implement, run and repair remaining confirmed Cases automatically—no per-Case
approval or final gate. Case-review-only requests end at G1. Read root feedback before revisions.

Implement direct, readable tests; avoid abstraction that hides assertions which prove the expected behavior.
Minimize changes: extend matching tests or compatible test classes/files, reusing fixtures and
helpers; scan target-directory classes before creating new files
([reuse](references/automation-maintenance.md#minimal-change-placement-and-reuse)).
Use one `TEST-MAP: <CASE-ID>` per native comment and sync affected checkboxes.
Python tests: mapping above definition; numbered Chinese docstring steps; matching numbered
code-block comments ([format](references/automation-maintenance.md#test-comment-format)).
Run `scripts/check_test_design.py --review <path>` before B review and
`scripts/check_test_map.py --review <path>` after automation. Migrate only selected legacy reviews
for material Case changes.
Never weaken expectations or change product code to pass.
`TEST-MAP` proves association only; runner outcomes do not prove security properties.
Use [execution evidence](references/execution-evidence.md) for requested results; unsupported counts
stay unknown. Never self-award independent B review.

## Read only the needed route

| Request | Reference |
| --- | --- |
| Help; no target | [help](references/help.md); no repository inspection |
| Initialize / migrate | [initialize](references/initialize.md) |
| Add / revise cases | [review-cases](references/review-cases.md) |
| Implement / maintain automation | [automation-maintenance](references/automation-maintenance.md) |
| PR impact / explicit full PR-v2 | [pr-analysis](references/pr-analysis.md) |
| Requested security audit / funds risk | [security-review](references/security-review.md) |
| CKB contracts | [ckb-contracts](references/ckb-contracts.md) |

## Output budget

Default Markdown: the template's sections; 导读 in plain words, no IDs.
Omit N/A lists and tool logs. Edit in place; no summary files.

Chat handoff: changed IDs + result + next decision, at most 3 bullets. Link documents;
G1 leads with 导读 and 需要你决定, then every changed row. Include verification (command, result, exit status);
expand failures or material uncertainty only.
Added automation: group IDs sharing an oracle. Keep mapping, independent review and execution distinct.
