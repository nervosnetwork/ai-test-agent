# {{PROJECT_NAME}} Test Project

## Target

- Source: {{SOURCE_REPOSITORY}}
- Checkout: `source/{{PROJECT_SLUG}}/`
- Revision and entry points: [fill after discovery]; stable commands: suite READMEs.

{{TEST_LAYOUT_DESCRIPTION}}

{{SUITE_LIST}}

## Case preferences

[Project-owned: test layer, required setup and observation, what not to generate, cost limits.]
Binding for design (`docs/ai-test-agent/case-preferences.md`): failing leaves are listed as
untestable, not designed.

## Workflow

Follow `docs/ai-test-agent/workflow.md` for scope and authorization; reuse completed confirmations.
`workflow-gates.md` defines two human stops: finish selected documents and independent B review,
address findings, then present G1. After approval, implement only the first Case and present G2
for standards confirmation, then finish remaining confirmed Cases, runs and fixes without extra
human gates. End-to-end scope is not gate approval.
Map-only requests stop at the map; unknown business rules block dependent Cases only.
If existing regression tests cover a PR's core fix, skip new Cases/PRs and sync to the linked task (`docs/ai-test-agent/pr-analysis.md`).

Use `templates/test-review.md` reader-first: 导读 and 需要你决定 lead, then 用例, 测试树 and Spec with
sourced rules, linked leaves and stable IDs.
Scope limits breadth, not test-tree depth. Keep unread branches and resume points explicit; use
`docs/ai-test-agent/decomposition.md` as needed. Migrate only selected legacy reviews for material
changes. Preserve `用例 | 场景 | 预期结果 | 防止的问题 | 优先级`; `[x]` means TEST-MAP only.
Write `待确认：<decision>` for unresolved expectations; paths/logs stay outside rows.

State independent oracle, actual entry, fresh observation and verification layer outside the
table (`docs/ai-test-agent/verification-quality.md`). Implement direct, readable tests; avoid
abstraction hiding assertions which prove the expected behavior. Security negatives keep signatures
and prerequisites valid until the intended checker. Requested audits use `security-review.md` and
`templates/security-review.md`: assets, authority, invariants and attack paths.

Use native runners, fixtures and style; isolated builds for authorized tests are allowed.
Minimize changes: extend matching tests or compatible classes/files before creating new ones
(`docs/ai-test-agent/automation-maintenance.md#minimal-change-placement-and-reuse`).
Never weaken expectations or change product code to pass. No production action is implied.
Intent-preserving follow-up edits need no G1, B call, freeze or report.
Use one `TEST-MAP: <CASE-ID>` per native comment; sync affected mappings and checkboxes.
Python mappings precede definitions; numbered Chinese docstring steps match code-block comments
(`docs/ai-test-agent/automation-maintenance.md#test-comment-format`).

Read root `reviews/review-feedback.md` before revisions. Append only human corrections:
`- model: <model-id-or-unavailable> | cases: <case IDs or review scope> | feedback: <human feedback verbatim>`.
Preserve wording, collapse line breaks and escape `|`; this is not a case status or approval ledger.

## Full PR-v2

Use `docs/ai-test-agent/pr-analysis.md` when requested or required. Existing `.ai-test-agent/`
state alone is not a request; never downgrade active scope to bypass gates. Preserve B design
review, diff→Spec accounting, A responses and G1. After first-Case G2, coverage review and execution
run automatically. Use `templates/test-review-full.md`, `test-design.md`, `coverage-review.md`
and `agent-adapters.md`. Transport tests are not host-attested independence.

## Verify

Run focused tests and `scripts/check_test_design.py --review <path>` plus
`scripts/check_test_map.py --review <path>` once per batch; broaden only for shared impact.
No repeated CI polling. Use `docs/ai-test-agent/execution-evidence.md` for requested native receipts.
Mapping, execution and behavior proof stay separate; unsupported outcomes stay unknown.
Keep derived `reports/<scope>/` and disposable `.ai-test-agent/current/<scope>/` state.
Report changed IDs, command/result/exit status and open decisions; no duplicate ledgers.
