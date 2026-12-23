# PR analysis

For an explicitly requested security review of a cross-component PR, map the
changed producer-consumer contracts as described in `security-review.md`.
Ordinary PR impact analysis does not automatically authorize a security audit.

## Existing-coverage sufficiency and criticality

Before designing new Cases, opening a test PR or requesting extra tests from a PR author, inspect the
PR's own tests, existing regression suites and verified run/CI results so already-covered behavior is
not overlooked.

- **Close without new Cases or a PR when existing coverage suffices:** if no reproducible bug or
  behavioral regression is found, existing regression tests sufficiently cover the core fix and
  realistic usage paths, and no material boundary or cross-component gap remains (only `Low`/`Info`
  malformed-input edge cases, doc nits or optional assertions under existing guards):
  - Do not add new Cases or open a test PR.
  - Do not post non-blocking test-addition requests on the upstream PR.
  - Post one concise comment on the **linked PR tracking task** (when authorized) recording the
    verified PR/commit SHA, the existing regression/CI basis, the verdict that existing regression
    tests sufficiently cover the core fix with no merge blocker and no new Cases/PR needed, and any
    `Low`/`Info` observations kept internally as non-blocking.
- **Grade criticality and distinguish blockers from optional improvements:** label every reported
  issue or coverage gap explicitly:
  - `Critical` / `High` (blocker): reproducible bug, data/funds/consensus corruption, broken core
    fix, or a core behavior change with no regression coverage.
  - `Medium` (actionable): realistic usage defect, material integration/boundary blind spot, or
    meaningful contract mismatch.
  - `Low` (non-blocking): malformed/unrealistic input or doc/consistency nit; record internally by
    default rather than opening a test PR or nudging the upstream author.
  - `Info` (optional): extra boundary coverage where protection already exists; do not open a PR or
    comment upstream.
- **Upstream PR hygiene:** open new test PRs or comment on an upstream PR only for reproducible bugs,
  realistic usage scenarios or material missing coverage (`Critical`/`High`/`Medium`). Re-check all
  PR test files before commenting, state upfront whether any item blocks merge, and avoid reporting
  low-impact edge cases after every fix.

## Default: compact impact review

Reuse the known checkout and revision; inspect the diff summary, affected behavior, PR tests and
existing cases. Apply the sufficiency gate above first: if existing regression tests already cover
the core fix with no material gap, close on the linked tracking task without creating review files,
a B call or a test PR. Otherwise, state which changed behavior is testable under the project's Case
preferences ([case-preferences.md](case-preferences.md)) before listing Cases; the rest is reported,
not designed. Read only needed source ranges. Update selected reviews with scope/source, a short
before → after note, required Spec → 测试树 → 用例 and changed rows using `templates/test-review.md`.
Validate the selected design and mark unread branches and resume points. Complete B design review
before G1, then use the first-Case G2 in [workflow-gates.md](workflow-gates.md) if automation was
requested. An impact-only question needs a short answer, not new review files or a B call.
Do not hash a whole workspace or create full-flow reports for this path. Use `execution-evidence.md`
for requested runner receipts; a compact receipt is not full-PR acceptance or independent coverage review.

## Full PR-v2: explicit request or existing project requirement

Use the rest of this reference only for explicitly requested full PR-v2 evidence or a controlled
PR-v2 workflow. Continue active scope state without repeating completed stages; never switch modes
to bypass gates. Use `templates/test-review-full.md`; all existing checks below remain required.


Keep the skill's reviewer-first gates. Reuse the product checkout; never overwrite a conflicting path.
For large PRs, present a change overview and select one observable-behavior slice. Label other slices
and cross-boundary effects unanalysed. Whole-PR acceptance requires aggregation, not renaming a slice.
Keep that overview hierarchical and recursively expand the selected slice using
[decomposition.md](decomposition.md). A large diff is not a reason to flatten
states, conditions and distinct outcomes into first-level cases. Preserve unfinished branches with
specific missing evidence and resume points; scope selection limits breadth, not depth.
The complete frozen diff remains B's coverage denominator even for a slice: each change needs a Spec
mapping, a justified non-behavior disposition, or a visible gap/exclusion. Selecting fewer Cases must
not remove changes from the diff inventory. See `test-design.md` for the diff→Spec gate.

Fix both repositories: product PR, base tip, head, merge-base/diff base; test-project revision,
selected reviews and Case set, uncommitted tests, shared helpers/fixtures, build/runner config,
raw PR description, requirements, test command and environment constraints. A branch/PR number
is an index, not an immutable version. Preserve raw materials for B rather than only A's summary.

Write purpose, actual edits, before/after observable behavior, direct/indirect impact, compatibility,
and unread inputs. Keep PR-description/diff conflicts visible. Each Spec rule needs condition,
expected behavior, observation and cited basis. Classify its Source as `explicit` (a requirement,
protocol or confirmed rule), `observation` (what code does), or `inference` (candidate expectation).
These are provenance categories, not subjective confidence scores. Observation is not a requirement.
Do not discard a plausible defect just because no Spec yet exists; show evidence and ask for a decision.
Accepted limitations have a specific scope and do not excuse newly discovered effects.

## Controlled local entry

After fetching raw PR materials through available project tools, save them in the test project.
The script does not fetch PRs, change the product checkout or automatically discover every dependency.
It hashes the entire nonignored dirty product tree, selected reviews, declared dependencies and all
suite/test inputs. Explicitly include root-level runner, lockfile and build inputs; changes in unknown
dependencies warrant conservative re-review.

```sh
python3 scripts/pr_workflow.py --root . analyze \
  --scope connection-limit --pr '<PR URL>' --product source/product \
  --base '<base commit>' --head '<head commit>' \
  --review reviews/p2p/connection-limit.md \
  --material inputs/pr-description.md --material inputs/requirements.md \
  --dependency pyproject.toml --dependency scripts/run_unittest.py \
  --scope-boundary 'Connection admission only; handshake accounting unanalysed' \
  --command '["python3","scripts/run_unittest.py","discover","-s","suites/p2p/tests"]'
```

`--review`, `--material`, `--dependency`, `--require-case` repeat. The runner command is JSON argv,
not a shell command. A unique scope has one current state; `prepare` refreshes its design rather than
creating per-run archives. The current product checkout must match head. Inspect
`reports/<scope>/input-index.json` and `product.diff`, then follow [test-design.md](test-design.md).
