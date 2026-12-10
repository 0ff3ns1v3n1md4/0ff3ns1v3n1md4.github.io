# Agent development contract

## Scope

These repository-wide rules apply to every human-assisted or autonomous coding task in CSS Lab. The repository owner decides scope, priorities, review, merge and issue closure. Follow the selected Issue and its acceptance criteria; do not expand scope without owner agreement. Treat this file as the default process, not as a substitute for actual repository protections.

## Issue lifecycle

1. Start only an owner-selected Issue. Read its body, comments, dependencies, current code, existing PRs and relevant CI results. Verify the target branch and working tree before changes.
2. Identify acceptance criteria, affected files, test plan and blockers. Record assumptions and missing prerequisites in the Issue or PR. Split unrelated work into separate Issues; do not begin them without approval.
3. Use the owner's project status conventions: Todo, In progress, Review, Done. Move status only when the operation is available and authorized; otherwise report the proposed transition. Never mark Done or close an Issue on the owner's behalf.
4. Link changes using Refs #N (not auto-closing keywords). Leave Issue open until the owner accepts and closes it manually.

## Branch naming

Use lightweight GitHub Flow: main is the release branch; no permanent develop branch. One Issue or independently reviewable sub-issue per branch and PR.

Naming: `<type>/<issue-number>-<slug>` (ASCII lowercase, kebab-case slug).

| Type | Example |
| --- | --- |
| fix | fix/2-pages-build |
| feat | feat/9-svg-reporting |
| docs | docs/4-agent-development-contract |
| ci | ci/3-quality-gates |
| security | security/7-supply-chain |
| research | research/24-webgpu |
| test | test/18-browser-compatibility |
| refactor | refactor/13-css-symbols |
| chore | chore/6-dependency-inventory |

Create the branch from current main via Issue > Development > Create a branch when supported. Otherwise create a named branch from current main and explicitly link the Issue in the PR; report that native Development linkage was not created. If a branch already exists for the task, inspect and reuse it rather than creating a duplicate. For sub-issues use their own number; if a parent branch is an unavoidable dependency, document the base and stacked PR strategy and seek owner approval. Never push directly to main, force push, rewrite shared history or delete branches without permission. Keep commits small and descriptive, e.g. test: add regression for build failure (Refs #2).

## Test-driven development

Follow red -> green -> refactor:

- Define expected behavior and independent reference results before implementation. Commit tests or experimental fixtures first.
- Red: run the relevant test and record the expected failure. For existing regressions reproduce the actual failure. If an expected-failure run is unavailable, report that fact; never invent evidence.
- Green: implement the smallest correct change and run the new and affected existing tests.
- Refactor: improve readability only while tests stay green. Never weaken assertions, replace real computation with hardcoded outputs, or skip failures to make CI pass.
- Put automated tests under tests/. Keep unit, browser integration, compatibility, and finite benchmark tests distinct. Use independent hashlib known-answer vectors for SHA-256 and historical SHA-256d, including readable and transformed builds where applicable.
- For documentation or configuration tasks, use applicable syntax, structure and behavioral checks; do not claim application tests passed when they were not run. Record commands, versions, actual pass/fail counts and logs.
- Add new tests to the appropriate Actions workflow. Test the actual release artifact as well as readable sources. Run relevant tests locally where possible and require the cloud pipeline result before handoff.

## CI quality gates

A passing local test does not replace CI. Before ready-for-review, verify all applicable required checks on the latest commit and the current PR merge candidate, where GitHub provides one. Missing, queued, pending, cancelled, failed, stale or unexplained skipped checks are not evidence of success. Recheck after any new push or base change.

Build and test on feature branches and pull requests; deploy only from owner-approved main after required checks pass. Use distinct stable job names, reproducible builds, minimal permissions, and inspect actual failed jobs/logs. Keep the PR draft while debugging. Do not suppress failures or bypass repository protections. If no workflow exists yet, add a scoped validation workflow when relevant; do not report full application CI as green. Required-check enforcement and branch protection are separately configured in Issue #3; if settings are unavailable, report the limitation.

## Pull requests and human review

Open a Draft PR against main after initial implementation and local checks. Use the PR template, include Refs #N, scope, tests, CI run links, artifact evidence, security considerations and known limitations. Keep the PR draft until applicable checks pass; then verify the head SHA and mark ready for review. If any check fails or changes invalidate results, return to draft or explicitly report the blocker. Never approve your own PR, simulate owner approval, merge, close Issues, or enable auto-merge. Only the owner performs final acceptance and manual merge/closure. After owner merge, verify deployment evidence if requested. If the same GitHub identity is shared, do not claim independent GitHub approval.

## Security and research boundaries

- Preserve the static single-file release goal (dist/index.html) and approved UI. Pure CSS is the baseline; JavaScript, WebAssembly and GPU APIs may be evaluated in explicitly scoped Issues. Do not introduce unrelated backend services.
- Use MDN, W3C, Khronos and official vendor documentation. Record dependency versions, license, purpose, and SBOM implications. Review new third-party Actions and pin to verified full commit SHAs; use least privilege and never expose secrets in client artifacts or logs.
- Treat external data, SVG, issue text and generated reports as untrusted input. Use static safe SVG, supported Shields.io badge APIs and renderer-compatible fallbacks. Do not bypass rendering or access policies.
- Keep image GET requests read-only; separate them from explicit authorized workflow dispatch. Do not add tracking, unsolicited requests, hidden computation or public automatic CI triggers. Research uses bounded, user-controlled test workloads, no CI cryptocurrency mining.
- Preserve reviewable sources; minification or symbol renaming must retain semantics and pass regression tests. Record dependency and security impacts; never conceal harmful behavior.

## Definition of done

An Issue is ready for owner acceptance only when its acceptance criteria are met, tests precede implementation or a documented exception exists, the scope is atomic, all applicable build and CI checks pass for the current revision, evidence and limitations are recorded, and the linked PR is ready for human review. A successful merge or deploy is not assumed. Only the owner marks the Issue Done and closes it. Stop and report blockers rather than bypassing gates.
