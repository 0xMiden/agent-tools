# Miden Agent Tools

Skills and commands for AI agents when working with the Miden ecosystem.

**Scope.** This repository is canonical for knowledge that spans the ecosystem:
Miden Assembly, the Rust SDK, protocol concepts, and the general-purpose slash
commands. Anything describing the `@miden-sdk/*` JavaScript API now lives in
[`0xMiden/web-sdk`](https://github.com/0xMiden/web-sdk) and ships inside the npm
packages. See [Web SDK and React](#web-sdk-and-react--now-shipped-with-the-sdk-itself).
Keep skills about `@miden-sdk/…` in that repository.

These skills target **Miden v0.19**. Each project has its own release cycle.
See the [source guide](skills/rust-sdk-source-guide/SKILL.md) for tags,
upstream lockfiles and package compatibility.

| Layer | Reference version |
|---|---|
| [midenup channel](https://0xmiden.github.io/midenup/v3/manifest.json) and bundled CLI | `0.19.0` |
| Rust guest build channel in `miden-toolchain.toml` | `0.17.0` |
| [Protocol, standards, testing](https://github.com/0xMiden/protocol/releases/tag/v0.19.0) | `0.19.0` |
| [Rust client, SQLite store and standalone CLI](https://github.com/0xMiden/rust-sdk/releases/tag/v0.19.1) | `0.19.1` |
| Node and remote prover | `0.18.4` |
| Host VM, assembler, MAST packages | `0.36.7` |
| [Web SDK, React, wallet adapters, Vite plugin and initializer](https://github.com/0xMiden/web-sdk/releases/tag/v0.19.1) | `0.19.1` |
| Guest Rust SDK and compiler examples | `0.15.0` and `0.11.0` |

With midenup 1.3.0 or later, run `midenup install 0.19.0` and check the
bundled CLI with `miden +0.19.0 client --version`.

To follow Testnet, run `midenup install testnet` for a new installation
or `midenup update testnet` to upgrade.

The [MASM counter](https://github.com/0xMiden/project-template/tree/d179ff9589ba08427fa917d596c4216599731f60)
uses the native Rust host to assemble both packages. From the template root run
`cargo run --release --locked --bin assemble`, then
`cargo test -p integration --release --locked` for MockChain.

Build Rust guest contracts with `midenc` and `cargo-miden` at `0.11.0` from channel `0.17.0`.
Keep the host on the released crate versions above.
Rebuild and test contracts on the target host even though the package format
remains `7.0.0`. See [rust-client-patterns](skills/rust-client-patterns/SKILL.md)
for store compatibility, validator changes and multisig fees.

## Skills

Skills are discoverable after installation; automatic selection depends on the agent and its configuration. Each skill is a `SKILL.md` file in a named directory under `skills/`.

### Rust SDK (Smart Contract Development)

- **rust-sdk-patterns** – Complete guide to `#[component]`, `#[note]`, `#[tx_script]` macros, storage patterns, native functions, asset handling, and cross-component calls
- **rust-sdk-testing-patterns** – MockChain testing workflow, account/note creation, storage verification, and multi-step test patterns
- **local-node-validation** – Validate contracts against a local Miden node after MockChain tests pass: node setup, Rust binary adaptation, state verification, and troubleshooting
- **miden-concepts** – Miden architecture from a developer perspective: actor model, accounts, notes, transactions, assets, privacy
- **account-code-upgrades** – Account upgrades, authority selection, direct client requests, network UpgradeNote delivery, storage compatibility, and result validation
- **rust-sdk-pitfalls** – Critical safety rules: felt arithmetic, comparison operators, stack limits, argument limits, storage naming, no-std
- **rust-sdk-source-guide** – Advanced development guide: AI practices (Plan Mode, verification-driven development, sub-agents, context engineering) and Miden source repository map for discovering patterns beyond basic skills

### Web SDK and React — now shipped with the SDK itself

Frontend skills are no longer kept here. They live in
[`0xMiden/web-sdk`](https://github.com/0xMiden/web-sdk) and ship inside the npm
packages they document. The [0.19.1 release](https://github.com/0xMiden/web-sdk/releases/tag/v0.19.1)
fixes IndexedDB batch writes and updates signer examples. The published
packages supply these skills.

| Skill | Read it at |
|---|---|
| `chain-anchored-execution`, `frontend-pitfalls`, `frontend-source-guide`, `observability`, `signer-integration`, `web-client-usage` | `node_modules/@miden-sdk/miden-sdk/skills/` |
| `react-sdk-patterns`, `testing-patterns` | `node_modules/@miden-sdk/react/skills/` |
| `wallet-adapter-integration` | `node_modules/@miden-sdk/miden-wallet-adapter-base/skills/` |
| `vite-wasm-setup` | `node_modules/@miden-sdk/vite-plugin/skills/` |

Run `npm create @miden-sdk@latest` in a project with the SDK packages installed.
The [initializer](https://github.com/0xMiden/web-sdk/blob/v0.19.1/packages/create/src/init.ts)
links the package guides above in `AGENTS.md`, copies skills into
`.claude/skills/` and adds a `prepare` script. Keep `@miden-sdk/create` installed
so the hook can find `miden-skills`. The initializer itself and the umbrella,
Miden, React and React UI wallet adapter packages also ship `AGENTS.md`.
They supply no skills, so the initializer adds no links to those five guides.
The optional native binary on Apple Silicon also has a guide and no skills.
Platform-specific binaries are outside the nine-package context check.

The [React patterns](https://github.com/0xMiden/web-sdk/blob/v0.19.1/packages/react-sdk/skills/react-sdk-patterns/SKILL.md#L8)
and [testing patterns](https://github.com/0xMiden/web-sdk/blob/v0.19.1/packages/react-sdk/skills/testing-patterns/SKILL.md#L8)
in both the tag and the published tarball still say `0.16.x`. The first also
quotes a core SDK peer range of `^0.16.1`. The [React package](https://github.com/0xMiden/web-sdk/blob/v0.19.1/packages/react-sdk/package.json)
requires `^0.19.1`. The [Web client guide](https://github.com/0xMiden/web-sdk/blob/v0.19.1/crates/web-client/skills/web-client-usage/SKILL.md#L10)
mentions the historical `0.16.1` pairing. The [Web SDK lock](https://github.com/0xMiden/web-sdk/blob/v0.19.1/Cargo.lock)
uses Rust client `0.19.1`. Check installed types and package metadata when
guidance disagrees. The hashes here cover the original published bytes.

**Why they moved.** These skills describe the `@miden-sdk/*` API. Kept in a
separate repository, nothing tied a skill to the API it documented, so an API
change and its documentation were always two PRs — and the copies here and in
`0xMiden/frontend-template` had drifted from each other and from the code.
Beside the source, they change in the same PR as the API. See
[web-sdk#310](https://github.com/0xMiden/web-sdk/pull/310).

`idxdb-patterns` and `wasm-bridge` moved for the same reason and now live in
web-sdk's own `.claude/skills/`. They document internals rather than the public
API, so they are deliberately not published to npm.

### Miden Assembly

- **masm-inline-comments** – Inline commenting conventions for .masm files (lowercase, avoid over-commenting)
- **masm-doc-comments** – Procedure documentation format (`#!` doc blocks with Inputs, Outputs, Where, Panics, Invocation)
- **masm-padding** – Stack padding conventions for `call` vs `exec` procedures
- **masm-formatting** – Orchestrator covering capitalization, `(N)` span notation, cross-repo doc-comment divergences, `Cycles:`, chained assertion style, and the `miden-format` formatter
- **masm-proc-type-signatures** – Type-signature conventions for `pub proc`: parameter and return types, semantic type aliases, struct/array/tuple types, and how a signature maps onto the operand stack

### Miden Client (Rust)

- **rust-client-patterns** – Rust conventions for `miden-client`, including error handling, `Store` implementations, `TransactionAuthenticator` and `Keystore`, `tonic` network constructors, sync, fees and `no_std` imports.

## Commands

Markdown workflow prompts for Claude Code. Invoke them with `/<command-name>` after registration, or read them as prompts in other agents. The descriptions below explain intended workflow outputs; this repository does not implement scanners, tracing services, or production dashboards. Execution depends on the agent, available tools, and project permissions.

### Available Commands

| Command | Purpose |
|---------|---------|
| [`/review-plan`](#review-plan) | Critical review of design documents and implementation plans |
| [`/review-security`](#review-security) | Security-focused code audit for web3/WASM/Rust/TS applications |
| [`/tdd-cycle`](#tdd-cycle) | Full test-driven development workflow with red-green-refactor discipline |
| [`/tech-debt`](#tech-debt) | Technical debt analysis with quantified impact and prioritized remediation |
| [`/deps-audit`](#deps-audit) | Dependency security scanning, license compliance, and update prioritization |
| [`/pr-enhance`](#pr-enhance) | Generate comprehensive PR descriptions with risk assessment and review checklists |
| [`/standup-notes`](#standup-notes) | Auto-generate daily standup notes from git activity and task trackers |
| [`/debug-trace`](#debug-trace) | Set up debugging environments, distributed tracing, and diagnostic tooling |

---

### review-plan

**Invoke:** `/review-plan <path-to-plan>`

**Example:**
```
/review-plan SimplifiedAPI.md
/review-plan docs/architecture-proposal.md
```

**What it does:** Performs a thorough critical review of a design document or implementation plan. The agent reads the specified file and evaluates it across six dimensions:

1. **Internal Consistency** — Checks that later sections don't contradict earlier ones, naming conventions are uniform throughout, and the summary table matches the detailed sections.
2. **Feasibility & Implementation** — Verifies that each proposed change can actually be implemented as described. For JS wrapper strategies, it checks whether Rust-side changes would really be needed. It flags proposals that depend on APIs that don't exist yet.
3. **API Design Quality** — Reviews parameter patterns for consistency (options objects vs positional args), evaluates whether defaults make sense, checks naming predictability, and identifies missing overloads or edge cases in type definitions.
4. **Completeness** — Looks for obvious missing APIs, gaps in type definitions, unaddressed error scenarios, and unspecified return types.
5. **Breaking Changes & Migration** — Identifies which changes are breaking vs additive and whether there's a clear migration path for existing users.
6. **Codebase Alignment** — Cross-references the plan against the actual source code to verify that "Current API" sections accurately reflect reality and flags anything outdated.

Each finding is tagged as `[ISSUE]`, `[SUGGESTION]`, `[QUESTION]`, or `[NITPICK]`. The review ends with a summary count and an overall readiness assessment.

**When to use it:** Before starting implementation of any design doc. Run it after writing or updating a plan to catch blind spots before you write code. Particularly valuable when the plan has been iterated on multiple times and may have accumulated internal inconsistencies.

---

### review-security

**Invoke:** `/review-security <path-to-code>`

**Example:**
```
/review-security crates/web-client/src/
/review-security crates/web-client/js/index.js
/review-security crates/idxdb-store/src/
```

**What it does:** Performs a security-focused audit tailored to the Miden stack (web3, WASM, TypeScript, Rust). The agent reads source files at the specified path and examines seven attack surfaces:

1. **Input Validation & Injection** — Checks whether user-supplied strings (hex IDs, bech32 addresses, amounts) are validated before reaching WASM/Rust. Looks for malformed input that could cause Rust panics propagating as unhandled JS exceptions, and numeric overflow risks in BigInt conversions.
2. **Key Material & Secrets** — Verifies that private keys are never logged, serialized to JSON, or exposed in error messages. Checks that seed material isn't stored in localStorage and that keystore callbacks can't leak secrets through stack traces.
3. **Transaction Safety** — Looks for parameter manipulation that could redirect funds, TOCTOU issues between building and submitting transactions, and precision loss through type coercion (string to number).
4. **WASM Boundary** — Examines JS-to-WASM interop for memory safety issues, JsValue conversion failures that could leave state inconsistent, and potential use-after-free when JS holds references to WASM objects.
5. **State & Storage** — Checks IndexedDB data integrity under concurrent tabs, race conditions in async operations that could cause double-spends, and whether store export/import could be used to replay old state.
6. **Network & RPC** — Evaluates whether RPC responses are validated before being trusted, whether a malicious endpoint could feed incorrect data, and whether TLS is enforced.
7. **Supply Chain & Dependencies** — Flags known vulnerable dependencies, checks WASM binary reproducibility, and reviews wasm-bindgen glue code.

Findings are graded by severity: `[CRITICAL]` (loss of funds / key compromise), `[HIGH]` (fix before production), `[MEDIUM]` (exploitable under specific conditions), `[LOW]` (defense-in-depth), or `[INFO]` (observation). Each finding includes the file and line number, a description, an attack scenario, and a recommended fix.

**When to use it:** Before merging any PR that touches authentication, key handling, transaction building, or WASM bindings. Also useful as a periodic audit of critical code paths.

---

### tdd-cycle

**Invoke:** `/tdd-cycle <feature-or-module-description>`

**Example:**
```
/tdd-cycle user authentication middleware
/tdd-cycle OutputNote.p2id() factory method
/tdd-cycle WebClient.create() options parsing
```

**What it does:** Executes a full Test-Driven Development workflow with strict red-green-refactor discipline across six phases:

1. **Test Specification & Design** — Analyzes requirements, defines acceptance criteria, identifies edge cases, and designs the test architecture (fixtures, mocks, test data strategy).
2. **RED Phase** — Writes failing unit tests covering happy paths, edge cases, and error scenarios. Critically, it verifies that all tests fail for the *right* reasons (missing implementation, not test errors). This is a hard gate — the workflow does not proceed until all tests fail appropriately.
3. **GREEN Phase** — Implements the minimum code needed to make tests pass. No extra features, no optimizations — just enough to go green. Another hard gate verifies all tests pass and coverage meets thresholds.
4. **REFACTOR Phase** — Improves code quality (SOLID principles, duplication removal, naming, performance) while keeping tests green. Also refactors the tests themselves for readability and maintainability.
5. **Integration & System Tests** — Follows the same red-green pattern for integration tests: write failing integration tests first, then implement the integration code to make them pass.
6. **Continuous Improvement** — Adds performance tests, additional edge cases, stress tests, and boundary tests. Ends with a final comprehensive code review.

**Configuration:** The command enforces minimum coverage thresholds (80% line, 75% branch, 100% critical path) and refactoring triggers (cyclomatic complexity > 10, method length > 20 lines, class length > 200 lines).

**Modes:**
- Default: full suite mode (write all tests, implement, refactor)
- Add `--incremental` to work one test at a time (write one failing test → make it pass → refactor → repeat)

**When to use it:** When implementing new features or modules where test quality matters. Especially valuable for core logic like transaction building, note creation, or store operations where bugs have high impact.

---

### tech-debt

**Invoke:** `/tech-debt <focus-area-or-requirements>`

**Example:**
```
/tech-debt crates/web-client - focus on API consistency and code duplication
/tech-debt full codebase scan, prioritize security-related debt
/tech-debt crates/rust-client/src/transaction/ - assess testing gaps
```

**What it does:** Performs a comprehensive technical debt analysis across five categories, then produces a prioritized remediation roadmap with ROI calculations:

1. **Debt Inventory** — Scans for code debt (duplication, high complexity, poor structure), architecture debt (missing abstractions, violated boundaries, monolithic components), testing debt (coverage gaps, flaky tests, missing integration tests), documentation debt (undocumented APIs, missing architecture diagrams), and infrastructure debt (manual deployment steps, missing monitoring).

2. **Impact Assessment** — Calculates the real cost of each debt item in developer hours and dollars. For example: "Duplicate validation logic in 5 files → 2 hours per bug fix × frequency = X hours/month." Includes risk stratification (critical/high/medium/low).

3. **Debt Metrics Dashboard** — Produces measurable KPIs: cyclomatic complexity scores, code duplication percentages, test coverage benchmarks, dependency health tracking, and trend projections.

4. **Prioritized Remediation Plan** — Structures improvements into three tiers:
   - **Quick wins** (week 1-2): high value, low effort, immediate ROI
   - **Medium-term** (month 1-3): significant refactoring with positive ROI after 2-3 months
   - **Long-term** (quarter 2-4): architectural improvements with compounding returns

5. **Prevention Strategy** — Recommends automated quality gates (pre-commit hooks, CI pipeline checks), debt budgets, and ongoing monitoring to prevent new debt accumulation.

**Output includes:** Debt inventory, impact analysis with cost calculations, prioritized roadmap with effort estimates, implementation strategy (incremental refactoring patterns), team allocation guidance, stakeholder communication templates, and success metrics for tracking progress.

**When to use it:** When planning a sprint or quarter and need to decide which cleanup work to prioritize. Also useful before major refactoring efforts to build the business case with concrete numbers.

---

### deps-audit

**Invoke:** `/deps-audit <focus-area-or-requirements>`

**Example:**
```
/deps-audit scan all Cargo.toml and package.json for vulnerabilities
/deps-audit check license compliance for MIT compatibility
/deps-audit prioritize updates for crates/web-client dependencies
```

**What it does:** Performs a comprehensive dependency audit covering security vulnerabilities, license compliance, outdated packages, bundle size impact, and supply chain risks:

1. **Dependency Discovery** — Scans all package manifests (Cargo.toml, package.json, yarn.lock, etc.) and builds a complete dependency tree including transitive dependencies. Detects circular dependencies.

2. **Vulnerability Scanning** — Checks dependencies against CVE databases (npm audit, RustSec, OSV). Calculates risk scores adjusted for exploit availability, public disclosure, and impact type (e.g., remote code execution gets 2x weight). Flags immediate action items for critical/high severity findings.

3. **License Compliance** — Analyzes every dependency's license for compatibility with the project license. Flags GPL/AGPL copyleft licenses that could require source disclosure, unknown licenses that need legal review, and any incompatible combinations. Produces a compliance report with a pass/fail status.

4. **Outdated Dependencies** — Identifies packages behind their latest version, categorized by severity (major/minor/patch). Prioritizes updates based on a weighted score considering security fixes, age, releases behind, and update effort. Fetches changelogs for breaking changes.

5. **Bundle Size Analysis** — Measures the size impact of each dependency (raw and gzipped). Flags packages over 1MB and identifies the top 10 size offenders with suggestions for lighter alternatives.

6. **Supply Chain Security** — Checks for typosquatting (packages with names similar to popular ones), recent maintainer changes, and suspicious behavioral patterns. Flags anything that warrants source code auditing.

7. **Automated Remediation** — Generates update scripts that apply fixes and run tests, reverting on failure. Can produce a PR with a detailed security update description, severity table, and review checklist.

8. **Monitoring Setup** — Provides a GitHub Actions workflow for daily automated dependency auditing with automatic issue creation for critical vulnerabilities.

**When to use it:** Before releases, during periodic security reviews, or when evaluating whether to add a new dependency. Particularly important for the web-client where bundle size matters and for any crate that handles cryptographic operations.

---

### pr-enhance

**Invoke:** `/pr-enhance <pr-number-or-requirements>`

**Example:**
```
/pr-enhance 1754
/pr-enhance generate description for current branch
/pr-enhance review and improve the PR description for the open PR
```

**What it does:** Analyzes your branch's changes and generates a comprehensive, review-friendly pull request. It goes well beyond a basic diff summary:

1. **Change Analysis** — Categorizes every changed file (source, test, config, docs, build) and generates statistics (files changed, insertions, deletions, net change). Groups related changes together for narrative coherence.

2. **PR Description Generation** — Produces a structured description with: executive summary, categorized change list with icons, the "why" extracted from commit messages, change type classification, test section, visual changes section, performance impact analysis, breaking changes identification, dependency changes, and review checklist.

3. **Smart Review Checklist** — Generates context-aware checklists based on what actually changed. Source changes get code quality checks, test changes get test quality checks, config changes get security and backwards-compatibility checks, and docs changes get accuracy and completeness checks. Security-sensitive changes automatically add security review items.

4. **PR Size Optimization** — If the PR is large (>20 files or >1000 lines changed), suggests logical splits with cherry-pick instructions. Groups changes by feature area and recommends independent PRs.

5. **Risk Assessment** — Calculates a risk score (1-10) across five dimensions: size, complexity, test coverage, dependencies, and security. Provides mitigation strategies for high-risk areas.

6. **Coverage Report** — Generates a before/after test coverage comparison table with color-coded diffs. Lists files with low coverage that need attention.

7. **PR Templates** — Generates format-appropriate descriptions for features (with user stories and acceptance criteria), bug fixes (with root cause analysis and verification steps), and refactors (with before/after metrics).

**When to use it:** When preparing any PR for review. Saves significant time writing descriptions and ensures reviewers have the context they need. Especially valuable for large PRs where the reviewer needs guidance on what to focus on.

---

### standup-notes

**Invoke:** `/standup-notes`

**Example:**
```
/standup-notes
```

**What it does:** Automatically generates daily standup notes by aggregating information from multiple sources:

1. **Git Activity** — Scans recent commits, branch activity, and merged PRs to identify what was accomplished yesterday and what's in progress today.

2. **Obsidian Integration** (if mcp-obsidian is configured) — Reads recently modified notes, daily notes, and project updates from your Obsidian vault. Extracts completed tasks, ongoing work, and action items.

3. **Jira Integration** (if Atlassian MCP is configured) — Queries Jira for:
   - Recently resolved/closed tickets (yesterday's accomplishments)
   - In-progress tickets (current work)
   - Upcoming/todo tickets in open sprints (today's plan)

4. **Output Format** — Generates clean standup notes:
   ```
   Morning!
   Yesterday:
   - [Completed tasks and milestones]

   Today:
   - [In-progress work]
   - [Planned tasks]

   Note: [Blockers, dependencies, or important context]
   ```

5. **Obsidian Save** (optional) — If the Obsidian connector is available, saves the notes to `Standup Notes/YYYY-MM-DD.md` in your vault. Otherwise, outputs directly in the chat.

**Prerequisites:** Works best with mcp-obsidian and Atlassian MCP providers configured, but degrades gracefully — it'll use whatever sources are available (even just git history).

**When to use it:** Every morning before standup. Run it and copy-paste into Slack, or let it save directly to Obsidian for your records.

---

### debug-trace

**Invoke:** `/debug-trace <what-to-debug-or-set-up>`

**Example:**
```
/debug-trace set up WASM debugging for web-client
/debug-trace configure distributed tracing for RPC calls
/debug-trace investigate memory leak in IndexedDB operations
/debug-trace add performance profiling to transaction execution
```

**What it does:** Helps set up comprehensive debugging environments and diagnostic tooling. This is the most extensive command, covering ten areas:

1. **Development Environment Debugging** — Generates VS Code launch.json configurations for Node.js, TypeScript, Jest, and attach-to-process debugging. Sets up Chrome DevTools helpers with performance markers, memory debugging, and enhanced console logging.

2. **Remote Debugging** — Configures remote debug servers with WebSocket connections for inspecting running applications. Includes Docker configurations with exposed debug ports.

3. **Distributed Tracing** — Sets up OpenTelemetry with Jaeger export, auto-instrumentation for HTTP/Express, custom span creation, and trace context propagation via middleware. Adds trace IDs to response headers for request correlation.

4. **Debug Logging Framework** — Implements structured logging with Winston, including development-mode colorized output, file transport for persistent logs, and Elasticsearch transport for production. Adds timing helpers, memory usage logging, and debug context managers for grouping related log entries.

5. **Source Map Configuration** — Configures Webpack for hidden source maps with Sentry upload, runtime source-map-support, and enhanced stack traces that map back to original TypeScript/source positions.

6. **Performance Profiling** — Provides CPU profiling (start/stop with file export), heap snapshots, function-level timing measurements via Proxy, and a memory leak detector that monitors heap trends and auto-captures snapshots when growth is detected.

7. **Debug Configuration Management** — Centralizes debug settings (levels, feature flags, endpoints, sampling rates) in a configuration object. Provides a middleware factory that conditionally enables tracing, profiling, and memory monitoring based on environment variables.

8. **Production Debugging** — Implements safe production debug tools with auth token and IP allowlist protection. Includes conditional breakpoints that take heap snapshots in production instead of actually breaking, and per-request debug context that captures all logs.

9. **Debug Dashboard** — Provides a real-time HTML dashboard with WebSocket updates for system metrics, memory usage charts, request traces, and live log streaming.

10. **IDE Integration** — Generates `.vscode/extensions.json` with recommended debug extensions and `.vscode/tasks.json` with debug server, profiling, and memory snapshot tasks.

**When to use it:** When you need to investigate a specific issue (memory leak, performance bottleneck, race condition) or when setting up debugging infrastructure for a new service or environment. Particularly useful for the WASM boundary where standard debugging tools don't always work.

---

## Installation and verification

Use Python 3.11+ from a checkout of **agent-tools**. Choose a reviewed commit
matching your project's release and keep that checkout for repeatable checks.
`release.json` records the v0.19 reference versions and the published Web SDK
context hashes. `knowledge_baseline` identifies the agent-tools commit this
update builds on. Check other patch releases separately.

```bash
git clone https://github.com/0xMiden/agent-tools.git
cd agent-tools
# Optional: git checkout <reviewed-commit>
python3 scripts/agent_tools.py list
python3 scripts/agent_tools.py check
```

`list` emits a deterministic JSON catalog: schema version, release versions,
prompt names, descriptions, paths, and SHA-256 hashes of bundled files. Entries
have `effect: "prompt"`: skills and commands are instructions the agent reads,
not MCP tools or executable transaction APIs. `check` without a project validates
the repository's prompt metadata; it does not run Rust, a node, or a network check.

### Project installation

Preview installation first. No target files or directories are created until
`--apply` is supplied. Use an existing project directory:

```bash
python3 scripts/agent_tools.py install --project /path/to/project --agent codex
python3 scripts/agent_tools.py install --project /path/to/project --agent codex --apply
python3 scripts/agent_tools.py check --project /path/to/project --agent codex
```

The installer copies skills into the selected agent's project directory:

| Agent | Skills directory | Discovery reference |
|---|---|---|
| Codex | `.agents/skills/` | [Codex local skills](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills) |
| Claude Code | `.claude/skills/` | [Claude Code skills](https://code.claude.com/docs/en/skills) |
| Cursor | `.cursor/skills/` | [Cursor skills](https://cursor.com/docs/skills) |

It adds a compact release baseline and skill index inside a
`miden-agent-tools` marked block in `AGENTS.md`. Content outside that block is
preserved, including Web SDK package pointers. This index makes the knowledge
available for agents that read `AGENTS.md`; automatic loading still depends on
your agent and its configuration. Claude Code users can explicitly reference
`AGENTS.md` from their existing `CLAUDE.md`; the installer does not change it.
The selected agent and skill set replace only the marked index, not previously
copied skills. Use the same selection when verifying it.

To install only selected skills, repeat `--skill`. Projects based on
`project-template` already have project-specific Rust skills in `.claude/skills/`.
Keep those copies and select missing skills such as `--skill masm-formatting`.
For projects without those Rust skills, you can include the optional Claude Code
commands with the following selection.

```bash
python3 scripts/agent_tools.py install --project /path/to/project --agent claude \
  --skill rust-sdk-patterns --skill rust-sdk-pitfalls --skill rust-sdk-testing-patterns \
  --commands
# Repeat with --apply after reviewing the JSON file plan.
```

Other agents can read `commands/*.md` as prompts. Slash-command registration and
`$ARGUMENTS` substitution are agent-specific; this tool does not simulate them.

### Effects and recovery

`list`, `check`, and installation preview read local files only. Installation
with `--apply` writes selected prompt copies and the marked context block only.
It does not install packages, execute commands from prompts, access credentials,
start a node, contact RPC, submit transactions, grant permissions, or deploy.
These boundaries describe this installer; invoking an installed prompt may ask
an agent to perform additional actions under that agent's permissions.

Existing different files, extra files inside a selected skill, malformed context
markers, and symlink destinations are refused before writing. Existing identical
copies are left alone. Errors go to stderr with a repair action and exit code 1;
invalid CLI arguments exit 2; successful checks and previews exit 0.

For an update collision, preserve your local copy and compare it against the
reviewed bundle. Move only the conflicting selected skill or command aside,
then preview and apply again. There is deliberately no force-overwrite flag.
Do not delete whole skill directories or wallet state to repair an installation.
Caught write failures roll back newly copied files and directories; an interrupted
process may leave partial copies. Compare the displayed paths, preserve any local
edits, and rerun the same selection. Keep one installer/editor writer at a time.

Verify installation again after changing the checkout, copied prompts, or selected
context. File hashes establish content identity against this checkout, not API
compatibility or runtime success. Web/React skills remain owned by installed
`@miden-sdk/*` packages as described above; they are not copied from this repo.

### Consumer release and context acceptance

Repository/installation checks alone do not prove that a consumer uses this
release. `check-consumer` reads the consumer's locks and installed context; it
never executes its scripts or contacts the network. Declare the documentation
release and channel explicitly:

```bash
python3 scripts/agent_tools.py check-consumer --project /path/to/frontend \
  --profile web --agent codex --docs-version 0.19 --docs-channel stable
python3 scripts/agent_tools.py check-consumer --project /path/to/rust-project \
  --profile rust --docs-version 0.19 --docs-channel stable
```

The Web profile requires the core SDK, React, Vite plugin and initializer at
`0.19.1`. It checks wallet adapters when present, including the dependencies
of `@miden-sdk/miden-wallet-adapter`. Direct dependencies must have exact pins.
`optionalDependencies` overrides matching `dependencies` entries. The check
requires installed context for a declared adapter, so an install that omits
optional packages fails if a declared adapter is absent.
Installed versions must match npm v2/v3 or Yarn v1 locks. The checker hashes
installed guides and skills against the published context recorded in `release.json`, then checks
copied skill bytes, root package-guide pointers, and the `prepare` declaration.
For `--agent claude`, it accepts either the `CLAUDE.md` import of `@AGENTS.md`
or the initializer's package-guide pointers directly in `CLAUDE.md`.
It preserves Web SDK ownership; only hashes are recorded here. Other package
versions or package-manager formats require separate validation, not an automatic
version bump or a claim that they are incompatible with Miden.

The Rust profile checks the root `Cargo.lock` against the host versions.
For the native MASM counter, pass the `project-template` root. The checker
requires the locked client, protocol, core, assembler, core library, package
registry and MAST package crates. It checks both `miden-project.toml` files
under `contracts/counter-account` and `contracts/increment-note`, their
package names, versions, library kinds, namespaces, nonempty source files
and dynamic dependencies. The account declares MASM core `0.36` and protocol
`0.17.2` inside the locked crates. The note pins the local account version.

The result lists both paths in `masm_manifests`. With no Rust guests or root
`miden-toolchain.toml`, `toolchain` is null. Any root pin is still checked.
`assembly_execution_verified` stays false. Run the assembler and MockChain
tests separately to verify linking and execution.

For Rust guests, each `contracts/*` directory with both `Cargo.toml` and
`miden-project.toml` uses its nearest `miden-toolchain.toml`, searching up to
the project root. Each existing guest lock must contain the checked crates
declared in that contract's `[dependencies]` and `[build-dependencies]`.
Fresh Rust guests without locks appear in `unverified_contracts`. Run the check
again after building to verify resolved versions.

The offline checker requires a `0.19.0` pin for client-only projects and root
toolchains that explicitly request client or network components. It cannot
resolve network aliases. A Rust client library in the host lock alone does
not require a separate network toolchain for a contract project.
The checker compares channel declarations offline. During a build,
[`MIDENUP_TOOLCHAIN`](https://github.com/0xMiden/midenup/blob/v1.3.0/src/toolchain.rs#L302-L324)
can override the nearest `miden-toolchain.toml`. The checker does not resolve
Cargo dependencies, verify channel availability or installed components, run
the compiler, or test stores or networks.

The checker requires the stable `0.19` documentation target and rejects
`current`/Next. [`release.json`](release.json) records the published v0.19
snapshot and its source. The checker runs offline, so it still reports
`docs_live_verified: false`. Verify the [public site](https://docs.miden.xyz/)
separately.

Run both checks against the v0.19 templates with their actual locks and
installed context. Run the frontend `prepare` hook and test the compiled
contracts in MockChain.

A matching hook declaration and correct copies cannot prove when the hook ran.
JSON deliberately reports `hook_execution_verified: false` and
`compiler_execution_verified: false` for the relevant read-only checks.
The initializer uses `miden-skills sync || exit 0`, so the hook can succeed
even if sync fails. The separate acceptance test below downloads
locked artifacts, runs the reviewed published initializer and consumer prepare
hook in a fresh temporary project, damages a copied skill, and proves the hook
regenerates ten skills byte for byte while preserving an agent-tools skill.

```bash
# Explicit network/child-process test; requires Node 20+, npm and Python 3.11+.
# PYTHON can select the Python executable.
node --test tests/consumer-artifacts.mjs
```

This acceptance test installs with `npm ci --ignore-scripts` and invokes only
the published initializer and fixture-owned prepare script. It does not run
SDK transactions or start services. It retains the printed temporary fixture
for diagnosis; remove that specific fixture after preserving needed evidence.
CI runs it separately from the dependency-free Python tests. The API returns
schema-versioned success JSON; repairs remain explicit, and errors exit 1.

### Reproducible repository tests

```bash
python3 -m unittest discover -s tests -v
python3 scripts/agent_tools.py check
```

The tests use temporary projects and cover preview, repeat installation, all
three agent paths, command boundaries, preservation of unrelated context/skills,
collisions, symlinks, metadata validation, drift detection, and write recovery.
The Python tests require no Miden SDK, credentials, funds, or network service. The separate published-artifact acceptance test downloads the locked npm fixture and exercises context generation only.

## Usage

**Skills** are applied automatically when the agent detects relevant tasks (editing, reviewing, or creating Miden code). You can also invoke them explicitly via most agent interfaces.

**Commands** are invoked explicitly with `/<command-name>` followed by arguments. The `$ARGUMENTS` placeholder in each command file is replaced with whatever you type after the command name.
