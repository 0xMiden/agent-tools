---
name: rust-sdk-source-guide
description: Guide for advanced Miden smart contract development using source repo exploration. Covers AI development practices (Plan Mode, verification-driven development, context engineering, sub-agents) and maps Miden source repositories for discovering advanced patterns. Use when building complex multi-contract applications, novel note flows, or anything beyond basic SDK patterns.
---

# Advanced Miden Development: Source-Guided Context Engineering

## Development Approach

### 1. Plan Mode First

For any non-trivial smart contract application, start in Plan Mode before writing code.

- Explore Miden source repos to understand existing patterns
- Design the account/note architecture and present it to the user before implementing
- Identify which standard components can be reused vs what needs to be custom
- Map out the note flow: which accounts exist, what notes flow between them, what storage each needs

Rule of thumb: if the task involves more than one contract or a pattern not covered by the basic skills, plan first.

### 2. Verification-Driven Development

This is the single highest-leverage practice for AI-assisted Miden development.

**MASM counter.** In [project-template](https://github.com/0xMiden/project-template/tree/d179ff9589ba08427fa917d596c4216599731f60),
read `contracts/{counter-account,increment-note}/miden-project.toml` and
`integration/src/packages.rs`. The native host supplies MASM core `0.36` and
protocol `0.17.2` from the locked VM `0.36.7` and protocol `0.19.0` crates.
After editing either project, run `cargo run --release --locked --bin assemble`
at the workspace root. The host writes both packages to `contracts/target/`.
Run `cargo test -p integration --release --locked` for MockChain. This build
needs no guest SDK, `cargo-miden` or `miden-toolchain.toml`.

**Rust guest build loop.** After a Rust guest edit, run `cargo miden build --release` from the contract directory. In projects with a separate `contracts/rust-toolchain.toml`, `rustup` selects the contract nightly there. Running from the project root with `--manifest-path` still selects the host toolchain. `cargo miden` has three subcommands — `new`, `build`, `test` — and `build` forwards its arguments to `midenc`'s compiler parser, so `--manifest-path` and the profile flags (`--release` / `--debug`) are understood. The output is a `.masp` package written under `<target_dir>/<profile>/`. If your project has a build hook configured, it may run this automatically. If the build fails:
1. Read the error message
2. Translate obvious SDK/compiler errors first:
   - `.as_u64()` -> `.as_canonical_u64()`
   - `Recipient::compute(...)` -> `note::build_recipient(...)`
   - `Value` -> `StorageValue<T>`
   - `StorageMap` -> `StorageMap<K, V>`
   - `active_note::get_assets()` -> `active_note::get_initial_assets()`
   - a trait method that a note or tx script cannot reach -> it is missing `#[account_procedure]`
3. Search the source repos for a working example of the pattern that failed
4. Adapt the working pattern to your use case
5. Rebuild

**Test loop**: Write tests alongside contracts. Run full repo checks with `cargo test` — or `make test` if the repo ships a GNU `Makefile`. In the protocol repo the `test` target runs `cargo nextest run --profile default --cargo-profile test-dev --features concurrent,testing,std` (siblings: `test-dev`, `test-release` / `testr`, `test-docs`, `lint`, `clippy`, `format`, `doc`). `cargo make test` needs a `Makefile.toml` configuring `cargo-make`; among the referenced repos only the compiler ships one — protocol, the client and the VM each ship a GNU `Makefile` and no `Makefile.toml`, while the compiler ships a `Makefile.toml` and no GNU `Makefile`. When tests fail:
1. Check the error — is it a build error, a runtime assertion, or a proof failure?
2. For assertion failures: check felt arithmetic (modular wrapping), storage slot naming, and whether the call is legal in its runtime context (`output_note::create` is account-context-only; `incr_nonce()` is auth-procedure-only)
3. For unexpected behavior: compare your code against the closest working example in source repos

Never submit code that doesn't compile and pass tests. The verification loop is your quality guarantee.

### 3. Context Engineering with Source Repos

The basic skills (rust-sdk-patterns, rust-sdk-testing-patterns, miden-concepts, rust-sdk-pitfalls) cover standard patterns. For anything beyond those patterns, Miden's source repositories are the knowledge base.

**How to use source repos effectively**:
- Don't load entire repos into context. Use sub-agents to explore — they search, read relevant files, and summarize findings without filling the main conversation context.
- Read source files only when you need a specific answer (progressive disclosure)
- Look for working examples first, then adapt. Working code that compiles is more reliable than documentation.
- When you find a useful pattern in source, extract just what you need — the exact API call, the exact data layout, the exact test setup.
- For v0.19 migrations from v0.17, review both intervening releases in the [protocol changelog](https://github.com/0xMiden/protocol/blob/v0.19.0/CHANGELOG.md) and [client changelog](https://github.com/0xMiden/rust-sdk/blob/v0.19.1/CHANGELOG.md). For the guest API, consult `compiler/sdk/sdk/MIGRATION.md` and `compiler/sdk/CHANGELOG.md` at the selected release tag. Verify exact signatures in `compiler/sdk/base-sys/src/bindings/*.rs`.

**Using sub-agents for exploration**:
- Launch an explore sub-agent with a specific question: "Find how the basic-wallet component creates an output note and moves an asset into it (`compiler/examples/basic-wallet/src/lib.rs`)"
- The sub-agent searches, reads the relevant files, and returns a focused summary
- Your main context stays clean for implementation

### 4. Iterative Multi-Stage Development

Break complex applications into stages. Complete each before starting the next:

1. **Design** (Plan Mode) — Architecture, note flows, storage design
2. **Implement accounts** — Component structs, storage, methods
3. **Implement notes** — Note scripts, cross-component calls, input parsing
4. **Implement tx scripts** — Initialization, admin operations
5. **Write tests** — MockChain setup, multi-step execution, state verification
6. **Integrate** — Connect pieces, end-to-end test

When stuck at any stage: search the source repos for a similar working pattern. Adapt it, don't guess.

---

## Which Version Is Which

Check each dependency against its own published release and the application lockfile.

| Line | Crates | Version | MSRV |
|---|---|---|---|
| Contract SDK (guest) | `miden`, `miden-base`, `miden-base-macros`, `miden-base-sys`, `miden-stdlib-sys`, `miden-sdk-alloc` | `0.15.0` | 1.99 + nightly `2026-09-01`, target `wasm32-wasip2` |
| Compiler / build tool | compiler workspace, `midenc`, `cargo-miden` | `0.11.0` | 1.99 |
| Protocol | `miden-protocol`, `miden-standards`, `miden-testing`, `miden-tx`, `miden-tx-batch`, `miden-block-prover`, `miden-agglayer`, `miden-objects` | `0.19.0` | 1.98.1 |
| Client | `miden-client`, `miden-client-proto`, `miden-client-sqlite-store`, `miden-client-cli` | `0.19.1` | 1.100.1 |
| Node and RPC | `miden-node`, `miden-node-proto-build`, `miden-note-transport`, `miden-remote-prover` | `0.18.4` | 1.100.1 |
| VM | `miden-assembly`, `miden-assembly-syntax`, `miden-core`, `miden-core-lib`, `miden-crypto`, `miden-mast-package`, `miden-processor`, `miden-project`, `miden-prover` | `0.36.7` | 1.96.1 |

**Distinguish final and prerelease requirements.** `miden = "0.15.0"` is a caret-compatible
requirement, not an exact pin; use `=0.15.0` only when exact resolution is required.
To select an RC, the requirement itself must name that prerelease. The examples use
published stable releases:
`miden = "0.15.0"`, `cargo-miden = "0.11.0"`, `miden-protocol = "0.19.0"`,
`miden-standards = "0.19.0"`, `miden-testing = "0.19.0"`,
`miden-client = "0.19.1"`, VM crates `"0.36.7"`.

[midenup channel `0.19.0`](https://0xmiden.github.io/midenup/v3/manifest.json)
ships `miden-client 0.19.0` and `miden-verify 0.9.0` for MASM.
Node and remote prover 0.18.4 are optional Docker components.

With midenup 1.3.0 or later, run `midenup install 0.19.0` and check the
bundled CLI with `miden +0.19.0 client --version`. The `+0.19.0` selector
overrides the project's compiler channel for that command.

Request test tokens from the [public Testnet faucet](https://faucet.testnet.miden.io/).
`miden client mint` issues assets from a faucet you control.

The [Rust client release](https://github.com/0xMiden/rust-sdk/releases/tag/v0.19.1)
adds guarded multisig tracking and updates SQLite. It also includes
`miden-web3signer-authenticator` and `miden-client-integration-tests` at 0.19.1.

For Rust guest builds, set the `[toolchain]` channel in `miden-toolchain.toml`
to `0.17.0` for `midenc` and `cargo-miden` 0.11.0. Keep `miden` 0.15.0 in
the contract crates and the v0.19 dependencies in the host workspace.
The [guest compiler lock](https://github.com/0xMiden/compiler/blob/sdk/v0.15.0/Cargo.lock)
uses protocol 0.17.0 and VM 0.35.0. Keep guest builds separate. Test generated
packages with the target host before using them. Package format 7.0.0 and
MAST wire version 0.0.4 stayed the same, but VM 0.36 uses debug info v4.
Preserve keys and private notes when replacing a v0.17 store. Its cached
RPC limits and serialized public foreign-account requests changed.

`protocol` tag `v0.19.0` and the published protocol, standards and testing
crates point to [7f98a1c](https://github.com/0xMiden/protocol/commit/7f98a1cd1969cbeadbf843a6adac809905fa436e).
The [MASM workspace](https://github.com/0xMiden/protocol/blob/v0.19.0/crates/miden-protocol/asm/miden-project.toml)
and [standards manifest](https://github.com/0xMiden/protocol/blob/v0.19.0/crates/miden-standards/asm/standards/miden-project.toml)
still declare 0.17.2 internally and depend on core 0.36. Use the Cargo
versions above for Rust. The upstream locks resolve different VM patches
([protocol](https://github.com/0xMiden/protocol/blob/v0.19.0/Cargo.lock) 0.36.1,
[client](https://github.com/0xMiden/rust-sdk/blob/v0.19.1/Cargo.lock) 0.36.2).
The consumer checker compares against this bundle's explicit 0.36.7 pin.

### Host VM and proof integrations

See the [VM 0.36 changelog](https://github.com/0xMiden/miden-vm/blob/v0.36.7/CHANGELOG.md)
for embedded execution and package changes.

- `MmrPeaks::verify` derives the position from the peaks' forest and checks
  the path length. Test invalid positions and mismatched path depths.
- Handle the result of `Package::strip_debug_info()`. A kernel nested inside
  another embedded kernel is rejected. Use `PackageDebugInfo::to_bytes_with_standard_limits`
  when encoding debug data for a standard reader.
- Execute through `FastProcessor::new_with_options(...)?` and `execute_sync` /
  `execute`; the free execution functions are removed. Construction can return
  `AdviceError`.
- Configure `Prover` instead of `ProvingOptions`. `Prover::new()` uses Blake3_256,
  while `LocalTransactionProver::default()` uses Poseidon2; choose explicitly for
  custom transaction provers.
- `Verifier::new().verify(&claim, &proof)` returns `VerificationOutcome`. A
  successful result may still have outstanding precompile work: require
  `is_complete()` for a fully proven claim, or settle that work before accepting
  it. Configure the application's required security level explicitly.
- `CoreLibrary::package()` now includes precompiles; remove the separate
  `miden-precompiles` package and compiler link flag. `mast_forest()` still exists.
  Custom transaction hosts also need the matching standards package for linked
  standard procedures.
- Package readers ending in `_trusted` skip validation. Use validating readers
  for external packages; do not mechanically replace `_unchecked` with `_trusted`.
  `Package::digest()` is replaced by layered commitments: choose code identity
  or full package identity deliberately.
- `Word` and Merkle types no longer implement serde, and VM crates no longer
  expose the old `serde` / `bus-debugger` features. Use supported encoding
  adapters or explicit byte/hex representations for application wire formats.

---

## Miden Source Repository Map

Clone these repos alongside your project for reference. Claude will explore them when needed for advanced patterns.

```bash
# Required: protocol layer — standard note types and account components (crate: miden-protocol)
git clone --branch v0.19.0 https://github.com/0xMiden/protocol.git ../protocol

# Required: client API for deployment and chain interaction (crate: miden-client)
git clone --branch v0.19.1 https://github.com/0xMiden/rust-sdk.git ../rust-sdk

# Required: the Rust SDK macros and compiler; sdk/* names the guest SDK release.
git clone --branch sdk/v0.15.0 https://github.com/0xMiden/compiler.git ../compiler

# Optional: the VM / assembler / package format, when you need MASM or `.masp` internals
git clone --branch v0.36.7 https://github.com/0xMiden/miden-vm.git ../miden-vm
```

`--depth 1` is intentionally omitted so you can check out other refs later if needed.

### `compiler/` — The Rust-to-MASM Compiler and the Guest SDK

Contains the SDK that powers the `#[component_storage]`, `#[component]`, `#[account_procedure]`, `#[auth_script]`, `#[account]`, `#[note]`, `#[note_script]` and `#[tx_script]` macros.

- **`compiler/examples/`** — guest SDK examples

  | Example | Shows |
  |---|---|
  | `compiler/examples/counter-contract/` | account component with `StorageMap`, `#[account_procedure]`, full `miden-project.toml` |
  | `compiler/examples/basic-wallet/` | asset in/out, `output_note::create` wrapped as an account procedure |
  | `compiler/examples/storage-example/` | `StorageValue` + `StorageMap<Word, AssetAmount>`, `miden::generate!()` + `bindings::export!` over a hand-written WIT interface |
  | `compiler/examples/auth-component-no-auth/` | minimal `#[auth_script]` auth component, `incr_nonce()` |
  | `compiler/examples/auth-component-rpo-falcon512/` | signature-checking auth component, transaction-summary hashing |
  | `compiler/examples/p2id-note/` | typed `#[note]` struct decoded from note storage, `#[account(basic_wallet::BasicWallet)]` wrapper |
  | `compiler/examples/p2ide-note/` | manual `active_note::get_storage()` parsing, `BlockNumber` timelock comparison |
  | `compiler/examples/counter-note/` | note script calling a component through generated bindings, with no `#[account(..)]` wrapper |
  | `compiler/examples/basic-wallet-tx-script/` | `#[tx_script]`, advice-provider input loading, calling wallet procedures |
  | `compiler/examples/collatz/`, `compiler/examples/fibonacci/`, `compiler/examples/is-prime/` | plain compute programs, no account context |

  There is no faucet example here. For faucet reference use
  `protocol/crates/miden-standards/src/account/faucets/fungible/mod.rs` (the `FungibleFaucet`
  component) or the compiler's own `compiler/tests/integration/src/sdk/base/faucet.rs` binding test.

- **`compiler/sdk/`** — the guest SDK at `sdk/v0.15.0`. Start with these files.
  - `compiler/sdk/sdk/MIGRATION.md` — guest API migration notes for this compiler tag
  - `compiler/sdk/CHANGELOG.md`
  - `compiler/sdk/base-sys/src/bindings/` — the exact signature of every kernel binding
    (`active_account.rs`, `native_account.rs`, `active_note.rs`, `input_note.rs`, `output_note.rs`,
    `note.rs`, `faucet.rs`, `tx.rs`, `types.rs`, `asset.rs`, `storage.rs`)
  - `compiler/sdk/base/src/types/storage.rs` — `StorageValue` / `StorageMap` / `WordKey` / `WordValue`
  - `compiler/sdk/base-macros/src/` — macro behaviour and, importantly, the exact error messages
    (`component_macro/mod.rs`, `component_macro/storage.rs`, `component_macro/sibling.rs`,
    `foreign_account.rs`, `note.rs`, `script.rs`, `wit_world.rs`)

- **`compiler/tests/integration-network/src/mockchain/`** — end-to-end multi-contract MockChain flows
  (counter contract under three auth components, FPI in many shapes, asset transfer), including
  the live storage-slot-name strings in `compiler/tests/integration-network/src/mockchain/support/helpers.rs`.

**WARNING**: Do NOT explore the compiler's own internals — `compiler/codegen/`, `compiler/hir/`, `compiler/hir-analysis/`, `compiler/hir-transform/`, `compiler/frontend/`, `compiler/midenc-compile/`, `compiler/midenc-session/` — they are implementation details that will confuse the agent and lead to incorrect code.
The one narrow exception is `compiler/frontend/wasm/src/component/` when you need the exact wording of a
call-boundary (16-felt) diagnostic.

**Explore when**: Writing any new contract type, checking an exact binding signature, or finding working code for a pattern not covered by skills.

### `protocol/` — Protocol Layer and Standard Library

The protocol repo (`github.com/0xMiden/protocol`; primary crate `miden-protocol`). Contains the protocol specification, standard components, and standard note types. Workspace crates include `miden-agglayer`, `miden-block-prover`, `miden-objects`, `miden-protocol`, `miden-protocol-build-utils`, `miden-standards`, `miden-testing`, `miden-tx`, `miden-tx-batch` and `miden-usdcx`.

- **`protocol/crates/miden-standards/`** — Standard note types (`P2idNote`, `P2ideNote`, `SwapNote`,
  `PswapNote`, `BurnNote`, `MintNote` under `protocol/crates/miden-standards/src/note/`) and standard account
  components (BasicWallet, FungibleFaucet, authentication components). Standard notes are built with
  typed `bon` builders — e.g.
  `P2idNote::builder().sender(..).target(..).serial_number(..).asset(..).build()?` — and convert via
  `impl From<P2idNote> for Note`; there is no `XNote::create(..)`. Each type also exposes the
  associated function `script_root() -> NoteScriptRoot`.
- **`protocol/crates/miden-protocol/asm/`** — the MASM. Four things live here, and the split matters:
  - `protocol/crates/miden-protocol/asm/kernels/transaction/lib/api.masm` — **the syscall surface**. This
    directory also contains `dispatcher.masm`. Start here for a procedure's signature, stack
    contract, and its context assertions (`exec.memory::assert_native_account`,
    `exec.authenticate_account_origin`, `exec.assert_auth_procedure_origin`). The kernel binaries
    are `protocol/crates/miden-protocol/asm/kernels/transaction/bin/main.masm` and
    `protocol/crates/miden-protocol/asm/kernels/transaction/bin/tx_script_main.masm`.
  - `protocol/crates/miden-protocol/asm/kernels/transaction-core/src/` — **the implementations**:
    `mod.masm`, `account.masm`, `account_update.masm`, `asset.masm`, `asset_vault.masm`,
    `callbacks.masm`, `constants.masm`, `epilogue.masm`, `faucet.masm`, `fungible_asset.masm`,
    `input_note.masm`, `link_map.masm`, `memory.masm`, `types.masm`, `note.masm`,
    `output_note.masm`, `prologue.masm`, `tx.masm`.
  - `protocol/crates/miden-protocol/asm/protocol/src/` — the userspace `miden::protocol::*` modules that the
    Rust SDK bindings actually map onto: `active_account.masm`, `active_note.masm`,
    `native_account.masm`, `note.masm`, `output_note.masm`, `input_note.masm`, `faucet.masm`,
    `tx.masm`, `asset.masm`, `auth.masm`, `account_id.masm`, `kernel_proc_offsets.masm`,
    `input_note_internal.masm`, `note_internal.masm`,
    `types.masm`, `constants.masm`, `mod.masm`.
  - `protocol/crates/miden-protocol/asm/protocol_utils/src/` — shared helpers (`account_id.masm`,
    `asset.masm`, `constants.masm`, `mem.masm`, `note.masm`, `types.masm`, `mod.masm`).

  Separate kernel entrypoints live in `protocol/crates/miden-protocol/asm/kernels/batch/src/main.masm`
  and `protocol/crates/miden-protocol/asm/kernels/block/src/main.masm`.
- **`protocol/crates/miden-tx/`** — Rust execution engine (executor, prover, host). Orchestrates transaction execution but rarely needed for understanding contract behavior. Explore only if debugging execution infrastructure or host-level behavior.
- **`protocol/crates/miden-testing/`** — MockChain implementation internals:
  `protocol/crates/miden-testing/src/mock_chain/chain.rs` (`MockChain`),
  `protocol/crates/miden-testing/src/mock_chain/chain_builder.rs` (`MockChainBuilder`),
  `protocol/crates/miden-testing/src/mock_transaction/builder.rs` (`MockTransactionBuilder`).
  `protocol/crates/miden-testing/src/kernel_tests/tx/` is the
  canonical worked usage of the v0.19 API against a MockChain.

**Note on standard components**: `miden-standards` ships them as MASM
(`protocol/crates/miden-standards/asm/standards/wallets/basic.masm`,
`protocol/crates/miden-standards/asm/standards/notes/p2id.masm`,
`protocol/crates/miden-standards/asm/components/auth/singlesig/singlesig.masm`). A MASM
component participates in the account interface by annotating its exports `@account_procedure` or
`@auth_script`. Separately, the compiler now ships a **Rust** `basic-wallet` account component in
`compiler/examples/basic-wallet/`, and `compiler/examples/p2id-note/`, `compiler/examples/p2ide-note/` and
`compiler/examples/basic-wallet-tx-script/` call it through `#[account(basic_wallet::BasicWallet)]` — so a
Rust-compiled wallet component is callable from Rust. Explore `miden-standards` for note flows,
data layouts, and the canonical MASM shape.

**Explore when**: Understanding note flows, P2ID/SWAP/faucet data layouts, or what SDK functions actually do under the hood (via the kernel MASM).

### `rust-sdk/` — Client Library (crate `miden-client`)

The [Rust SDK](https://github.com/0xMiden/rust-sdk/tree/v0.19.1) publishes
`miden-client` from `rust-sdk/crates/rust-client/`.

- Rust client for building transactions, syncing state, managing accounts and notes
- Re-exports the protocol types you need at the boundary, e.g. `miden_client::note::P2idNote`,
  `miden_client::note::NoteScriptRoot`, `miden_client::asset::AssetId`
- `rust-sdk/bin/miden-cli/` builds the `miden-client` binary. Check `src/commands/new_transactions.rs` for note batching and `src/commands/exec.rs` for package inputs.
- `rust-sdk/crates/rust-client/src/sync/state_sync.rs` follows validator changes through `SyncChainMmrV2`. The matching node in `scripts/start-test-node.sh` comes from `miden-node-proto-build` in the client lockfile.

**Explore when**: Deploying contracts to a matching v0.19 network, submitting transactions, syncing state, managing notes on-chain.

### `miden-vm/` — VM, Assembler, and Package Format

Only needed for MASM or artefact-level questions, but authoritative for them:

- `miden-vm/crates/project/src/ast/target.rs` — the `miden-project.toml` schema (`[lib]` / `[[bin]]`
  targets, mandatory `path`, `deny_unknown_fields`)
- `miden-vm/crates/mast-package/src/package/` — the `.masp` package format (`Package`, magic `b"MASP\0"`)
- `miden-vm/crates/assembly/src/assembler.rs` — `Assembler::link_package` / `with_package` / `with_kernel`;
  `assemble_library` / `assemble_kernel` / `assemble_program` all return `Box<Package>`. `.masl`,
  `Library` and `KernelLibrary` no longer exist.
- `miden-vm/crates/lib/core/asm/debug.masm` — the `miden::core::debug` printers that replaced the removed
  `debug.*` decorators
- `miden-vm/docs/src/user_docs/assembly/code_organization.md` — module tree, `mod` / `pub(package) mod` / `pub mod` declarations,
  and the `use {a, b} from path` / `pub use {a} from path` import syntax

---

## What to Explore for Each Contract Type

| Building This | Explore These Paths | What to Look For |
|---|---|---|
| Account component with storage | `compiler/examples/counter-contract/`, `compiler/examples/storage-example/` | `StorageMap<K, V>` / `StorageValue<T>` patterns, `#[account_procedure]` on the trait, `miden-project.toml` shape |
| Note script | `compiler/examples/p2id-note/`, `compiler/examples/p2ide-note/`, `compiler/examples/counter-note/` | `#[note]` + `#[note_script]`, typed vs manual note-storage parsing, cross-component calls |
| Transaction script | `compiler/examples/basic-wallet-tx-script/` | `#[tx_script]`, `#[account(..)]` wrapper, advice-provider inputs |
| Authentication component | `compiler/examples/auth-component-no-auth/`, `compiler/examples/auth-component-rpo-falcon512/` | exactly one `#[auth_script]`, `project-kind = "authentication-component"`, `incr_nonce()`, tx-summary hashing |
| Faucet (token minting) | `protocol/crates/miden-standards/src/account/faucets/fungible/mod.rs`, `compiler/tests/integration/src/sdk/base/faucet.rs` | `FungibleFaucet::builder()`, `faucet::mint` / `faucet::burn` bindings, `supported-types = ["FungibleFaucet", "NonFungibleFaucet"]` |
| P2ID output notes | `compiler/examples/basic-wallet/src/lib.rs`, `protocol/crates/miden-standards/src/note/p2id.rs` | `note::build_recipient`, `P2idNote::script_root()`, `output_note::create` wrapped as an account procedure |
| Swap notes | `protocol/crates/miden-standards/src/note/swap.rs` | SwapNote data layout, tag construction, payback flow |
| Multi-step / multi-contract tests | `compiler/tests/integration-network/src/mockchain/`, `protocol/crates/miden-testing/src/kernel_tests/tx/` | MockChain setup, init → operate → verify flow, output-note verification, storage-slot names |
| Client deployment | `rust-sdk/crates/rust-client/` | TransactionRequestBuilder, sync, submit patterns |
| SDK binding signatures | `compiler/sdk/base-sys/src/bindings/*.rs`, `compiler/sdk/sdk/MIGRATION.md` | exact Rust signature and return type of every kernel binding |
| SDK function internals | `protocol/crates/miden-protocol/asm/kernels/transaction/lib/api.masm` → `protocol/crates/miden-protocol/asm/kernels/transaction-core/src/*.masm` → `protocol/crates/miden-protocol/asm/protocol/src/*.masm` | `api.masm` for signatures + context assertions, `protocol/crates/miden-protocol/asm/kernels/transaction-core/src/` for implementations, `protocol/crates/miden-protocol/asm/protocol/src/` for the userspace wrappers the bindings call |

---

## Common Advanced Patterns

These patterns go beyond what the basic skills cover. For each, the source repos contain working implementations.

### Multi-Component Accounts
Accounts compose several components at creation time: custom logic plus an authentication component, and optionally a standard component. Every account needs exactly one authentication component, whose single `#[auth_script]` procedure is the only place `incr_nonce()` may be called. `compiler/tests/integration-network/src/mockchain/counter/` builds the same counter account against three different auth components and is the clearest worked example. Standard components can be MASM (`miden-standards`) or Rust (`compiler/examples/basic-wallet/`); in both cases the interface is defined by `@account_procedure` / `#[account_procedure]` annotations on the exported procedures.

### Output Note Creation from Contracts
Create output notes (like P2ID) from within contract code: build a recipient with `note::build_recipient(serial_num, script_root, storage)`, call `output_note::create(tag, note_type, recipient)` for the index, then move assets in with `native_account::remove_asset(asset)` + `output_note::add_asset(asset, note_idx)`.

Both `output_note::create` and `native_account::remove_asset` are **account-context-only at
runtime**, so the whole sequence has to live inside an account-component procedure. A tx script or
note script that calls them directly compiles and then fails during execution.
`compiler/examples/basic-wallet/src/lib.rs` is the reference: it exposes
`#[account_procedure] fn create_note(..) -> NoteIdx` and
`#[account_procedure] fn move_asset_to_note(asset, note_idx)`, and
`compiler/examples/basic-wallet-tx-script/src/lib.rs` drives them from the script side.

### Note Storage Protocol
A note's storage is exposed to its `#[note_script]` as a `Vec<Felt>` via `active_note::get_storage()`. Two styles:

- **Typed (preferred)** — give the `#[note]` struct fields and the macro auto-decodes them: it
  generates a `TryFrom<&[Felt]>` that reads each field via `FromFeltRepr` and then calls
  `ensure_eof()`, so trailing felts are a decode error rather than ignored padding. A zero-sized
  `#[note]` struct skips `get_storage()` entirely. See `compiler/examples/p2id-note/src/lib.rs`
  (`#[note] struct P2idNote { target_account_id: AccountId }`).
- **Manual** — read `active_note::get_storage()` and index it yourself, asserting the length. See
  `compiler/examples/p2ide-note/src/lib.rs`, which asserts `inputs.len() == 4` and then builds
  `AccountId` and `BlockNumber` values out of the felts.

Attached assets are separate from storage and are read with `active_note::get_initial_assets()`.

### Atomic Swaps
The standard SwapNote in `protocol/crates/miden-standards/src/note/swap.rs` creates a payback P2ID note automatically when consumed. Explore the `SwapNote` `bon` builder and `SwapNote::script_root()` to understand tag construction, storage layout, and the payback mechanism.

### Account Initialization
Use `#[tx_script]` to run setup or admin operations against an account before or between note flows. The signature is validated by the macro: at most two parameters, the first literally typed `Word`, the second a reference to an `#[account(...)]` wrapper type. `compiler/examples/basic-wallet-tx-script/src/lib.rs` is the reference — `fn run(arg: Word, account: &mut Wallet)`, loading its inputs from the advice provider and then calling account procedures.

### Token Creation (Faucets)
Faucet accounts mint and burn tokens. The `FungibleFaucet` standard component
(`protocol/crates/miden-standards/src/account/faucets/fungible/mod.rs`) is built with
`FungibleFaucet::builder().name(..).symbol(..).decimals(..).max_supply(..).build()?`, where the
required setters take `TokenName`, `TokenSymbol`, `u8` and `AssetAmount`, `build()` returns
`Result<FungibleFaucet, FungibleFaucetError>`, and `MAX_DECIMALS = 12`. Optional setters:
`token_supply` (`AssetAmount`), `description`, `logo_uri`, `external_link`,
`is_description_mutable`, `is_logo_uri_mutable`, `is_external_link_mutable`,
`is_max_supply_mutable`.

On the contract side only `faucet::mint(Asset)` and `faucet::burn(Asset)` exist — in-transaction
asset construction was removed, so build the `Asset` outside the transaction. There is no faucet
example in `compiler/examples/`; use `compiler/tests/integration/src/sdk/base/faucet.rs`, a
compile-only binding test (it ends at `test.compile_package()`) that also shows the faucet manifest
(`supported-types = ["FungibleFaucet", "NonFungibleFaucet"]`).

### P2ID with Expiration (P2IDE)
Send assets with a deadline — the sender can reclaim after the block height passes. `compiler/examples/p2ide-note/src/lib.rs` and `protocol/crates/miden-standards/src/note/p2ide.rs` show the timelock pattern. Note that the example works in typed `BlockNumber` values (`BlockNumber::try_from(inputs[n]).unwrap()`, then plain `>=` comparison), not raw felts, because `BlockNumber` orders as an integer.
