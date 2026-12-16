---
name: local-node-validation
description: Validates Miden contracts against a local node. Covers node setup, Rust binary adaptation, state verification, and troubleshooting. Use after MockChain tests pass to verify contracts work against a real node.
---

# Local Node Validation

Validates that contracts working in MockChain also work against a real Miden node. This catches known MockChain/live-node behavior gaps before they become harder to debug in production or the frontend.

## Why This Matters

MockChain simplifies execution in ways that hide real-world failures:

1. **No automatic block production** -- MockChain requires explicit `prove_next_block()`. A live node produces blocks on its own schedule.
2. **No network transport** -- MockChain does not simulate the network transaction builder (ntx-builder) that handles network notes.
3. **No RPC latency or timeouts** -- MockChain executes locally and instantly. Live nodes have gRPC round-trips with configurable timeouts.
4. **No RPC negotiation** -- A live client sends its own crate version in the `Accept` header and adds the genesis commitment once known. The [node RPC layer](https://github.com/0xMiden/node/blob/v0.18.4/crates/rpc/src/server/accept.rs) ignores the version parameter. The protobuf package versions the API. The node checks the media type and enforces genesis on selected methods.
5. **Different scheduling** -- MockChain has no block-production cadence, no RPC round-trip, and no rate limiting, so timing-dependent bugs do not reproduce.

## Prerequisites

- [ ] Your MockChain integration tests pass (e.g. `cargo test -p <your-integration-crate> --release`)
- [ ] Use the [Rust client helper](https://github.com/0xMiden/rust-sdk/blob/v0.19.1/scripts/start-test-node.sh) with the version of `miden-node-proto-build` in its lockfile. For client 0.19.1 this selects the [node 0.18.4 release](https://github.com/0xMiden/node/releases/tag/v0.18.4), which uses protocol 0.19.0 and serves `SyncChainMmrV2`. The helper installs `miden-genesis`, `miden-validator`, `miden-node`, `miden-ntx-builder`, `miden-remote-prover`, `miden-funding-service` and `miden-note-transport` with `cargo install --locked`.
- [ ] A working network/integration validation binary exists in your project that you can use as the starting template for the localhost variant

> **Use a network-isolated environment for the full helper.** It starts a [transaction prover](https://github.com/0xMiden/node/blob/v0.18.4/bin/remote-prover/src/server/mod.rs#L64-L74) that listens on all IPv4 interfaces (`0.0.0.0:50051`). The ntx-builder connects to it at `127.0.0.1:50051`. That URL does not restrict the listener. Verify the actual listening addresses before relying on isolation.

## Step 1: Clean State and Start Local Node

**Use a fresh, explicitly disposable test data directory for each validation session.** Stale stores can cause conflicts, deserialization errors, and misleading test results. Preserve existing stores, exports, and keystores. Do not reset a user wallet or an existing node to obtain clean test state. Use a disposable checkout of `0xMiden/rust-sdk` for the helper. It removes `target/test-node/data` and `data/funders` and overwrites account exports under `data/`. Check those paths and reserve the helper's ports before starting it.

Check that the v0.19 host can load and execute the contract package in MockChain first. VM 0.36 reads MAST wire format `[0, 0, 4]` and package format `[7, 0, 0]` with debug info v4. The separately released Rust guest compiler uses VM 0.35. See `rust-sdk-testing-patterns` for the build boundary.

### Public counter with local proving

For the fee-free counter, `ClientBuilder::for_localhost()` proves transactions locally.
Run `./scripts/start-test-node.sh --install-only` and follow the [startup sequence](https://github.com/0xMiden/rust-sdk/blob/v0.19.1/scripts/start-test-node.sh#L172-L328)
manually. Set `MIDEN_VERIFICATION_BASE_FEE=0` for `gen-genesis` and pass
`--verification-base-fee 0` to `miden-genesis build`. Bind the validator, sequencer RPC
and ntx-builder to loopback as below. Skip `miden-remote-prover` and point
`--tx-prover.url` at an unused loopback port. The ntx-builder may log a connection
warning. Network transactions require a working prover.

### Full stack in a network-isolated environment

The client's `make start-node` target runs `scripts/start-test-node.sh`, installs the locked binaries, generates genesis and starts the components including the prover.

```bash
# From the disposable rust-sdk checkout for your client release
make start-node              # foreground, streams logs; Ctrl+C stops
# or
make start-node-background   # returns once RPC is ready (used by CI)
```

This brings up the four-component topology and exposes the RPC on `127.0.0.1:57291` (the client default, `MIDEN_NODE_PORT`). The helper defaults to a verification base fee of 500 and disables the account allowlist for local tests. For a fee-free validation run:

```bash
MIDEN_VERIFICATION_BASE_FEE=0 make start-node-background
```

For fee-charging validation, fund accounts with the native fee asset before submission. To test account registration, set `MIDEN_ACCOUNT_ALLOWLIST=1`; the helper starts the funding service and requires a nonzero base fee. See the released client's [start-test-node.sh](https://github.com/0xMiden/rust-sdk/blob/v0.19.1/scripts/start-test-node.sh) for the matching commands.

The commands below outline the helper's startup sequence. The helper also creates the genesis configuration and supplies the validator keys, storage key file, batch-builder wallet ID and shared network-tx auth header. Check each binary's `--help` against the release you use.

```bash
# 0. Build the genesis block once with the standalone miden-genesis binary.
#    (The accounts.toml and .mac files it consumes are produced by the client's `gen-genesis` binary:
#     cargo build --release -p test-node-genesis --bin gen-genesis
#     MIDEN_VERIFICATION_BASE_FEE="$VERIFICATION_BASE_FEE" ./target/release/gen-genesis <data>/genesis-config)
#    Set VERIFICATION_BASE_FEE consistently here and below (500, or 0 for fee-free tests).
#    Generate the matching SIGNING_KEY, VALIDATOR_PUBLIC_KEY and ENCRYPTION_KEY
#    with `miden-validator keygen` before genesis.
miden-genesis build \
  --genesis-block-directory <data>/genesis --accounts-directory <data>/accounts \
  --accounts-config <data>/genesis-config/accounts.toml \
  --native-faucet <data>/genesis-config/native_faucet.mac \
  --funding-account <data>/genesis-config/funding_account.mac \
  --verification-base-fee "$VERIFICATION_BASE_FEE" \
  --timestamp "$(date +%s)" --validator.key "$VALIDATOR_PUBLIC_KEY"

# 1. Bootstrap each component from that genesis block. All three take --genesis.
#    Create each component's data directory first -- they open their SQLite DB
#    directly and do not mkdir it for you.
miden-validator   bootstrap --data-directory <data>/validator   --genesis <data>/genesis/genesis.dat
miden-node        bootstrap --data-directory <data>/node        --genesis <data>/genesis/genesis.dat
miden-ntx-builder bootstrap --data-directory <data>/ntx-builder --genesis <data>/genesis/genesis.dat

# 2. Start the components in order: validator, then sequencer (which carries the RPC)
#    and prover, then ntx-builder. The sequencer and ntx-builder must agree on the
#    network-tx auth header or the sequencer rejects the ntx-builder's transactions.
#    The validator requires signing, encryption and threshold storage-key material.
miden-validator start --listen 127.0.0.1:50101 --data-directory <data>/validator \
  --recovery.url http://127.0.0.1:57291 \
  --signing-key.hex "$SIGNING_KEY" --encryption-key.hex "$ENCRYPTION_KEY" \
  --storage-key.file "$STORAGE_KEY_FILE"

# Wait for the validator, then deploy the fee collector even on a fee-free chain.
miden-node fee-collector create --data-directory <data>/node
miden-node fee-collector deploy --data-directory <data>/node --validator.url http://127.0.0.1:50101

miden-node sequencer --rpc.listen 127.0.0.1:57291 --data-directory <data>/node \
  --validator.url http://127.0.0.1:50101 --ntx-builder.url http://127.0.0.1:50301 \
  --block.interval 3s --batch.interval 1s \
  --rpc.network-tx-auth-header-value "$NETWORK_TX_AUTH" \
  --batch.builder.wallet-account-id "$BATCH_BUILDER_WALLET" \
  --disable-account-allowlist

# Full stack only. This listens on 0.0.0.0:50051.
miden-remote-prover --kind=transaction --port=50051 --timeout 300s --capacity 8

miden-ntx-builder start --listen 127.0.0.1:50301 --rpc.url http://127.0.0.1:57291 \
  --tx-prover.url http://127.0.0.1:50051 --tx-prover.timeout 300s --data-directory <data>/ntx-builder \
  --rpc.auth-header-value "$NETWORK_TX_AUTH" --max-cycles $((1 << 18))
```

Things here bite hard if you skip them:

- **The validator will not start without threshold storage-key material.** Set `STORAGE_KEY_FILE` to the client’s test bundle at `scripts/testdata/insecure-golden-storage-key/storage-key.bundle` for disposable local runs only. The recovery URL points to the sequencer RPC.
- **The sequencer requires a fee collector and batch-builder wallet ID.** Deploy the collector after the validator is ready and before starting the sequencer, including on fee-free chains. The old `--rpc.rate-limit.*` flags are gone.
- **Account admission is enforced by default.** The skeleton uses `--disable-account-allowlist` for local tests; use the helper's allowlist mode when testing registration.
- **Fee-charging network transactions need the longer proving timeout.** The released helper uses 300s and prover capacity 8 so ntx-builder retries can complete.
- **Start ordering matters.** The script waits up to 30 seconds for the validator, deploys the fee collector, sleeps ~2s after starting the sequencer and prover, then starts ntx-builder and polls the RPC socket for up to 60 seconds.

Tear down with `make stop-node` (`scripts/stop-test-node.sh`), which kills by pid file and falls back to `pkill` on the installed binary paths.

### Private notes need a separate service

`ClientBuilder::for_localhost()` configures **no note transport**. Private-note flows against a local node therefore silently do nothing until you both run the transport service (`make start-note-transport`, which uses `miden-note-transport` from `0xMiden/node` 0.18.4) and point the client at it:

```rust
.note_transport(Arc::new(GrpcNoteTransportClient::new(url, timeout_ms)))
```

Relay private notes with `send_private_note_with_proof(note, &address, inclusion_proof)` after their creating transaction is committed and synced. `sync_state()` can log transport errors and still succeed, so verify delivery separately.

**This clean-start sequence is mandatory every time.** Do not attempt to reuse state from a previous session.

## Step 2: Add a localhost client helper

Add a `setup_local_client()` function to whichever helper module in your integration / test harness already hosts the network `setup_client()` equivalent. Name and location are up to you -- adjust to your repo's layout.

Enable the `tonic` feature of `miden-client` for the gRPC transport.

`.sqlite_store(..)` is **not** an inherent `ClientBuilder` method -- it comes from an extension trait in the `miden-client-sqlite-store` crate. You must bring it into scope or the call fails to compile (method not found):

```rust
use miden_client_sqlite_store::ClientBuilderSqliteExt; // required for .sqlite_store(..)
```

```rust
pub async fn setup_local_client() -> Result<ClientSetup> {
    let endpoint = Endpoint::localhost();          // http://localhost:57291
    let timeout_ms = 10_000;                        // DEFAULT_GRPC_TIMEOUT_MS

    // `.rpc()` uses the client AS PROVIDED. Wrap it, or you silently lose
    // response verification. (`.grpc_client(&endpoint, Some(timeout_ms))` and the
    // `for_*` constructors wrap for you.)
    let rpc_client = Arc::new(VerifyingRpcClient::new(GrpcClient::new(&endpoint, timeout_ms)));

    let data = std::path::PathBuf::from(std::env::var("TEST_DATA")?);
    let keystore_path = data.join("local-keystore");
    let keystore = Arc::new(FilesystemKeyStore::new(keystore_path)
        .context("Failed to initialize local keystore")?);

    let store_path = data.join("local-store.sqlite3");

    let client = ClientBuilder::new()
        .rpc(rpc_client)
        .sqlite_store(store_path)
        .authenticator(keystore.clone())
        .build()
        .await
        .context("Failed to build local Miden client")?;

    Ok(ClientSetup { client, keystore })
}
```

Imports: `use miden_client::rpc::{Endpoint, GrpcClient, VerifyingRpcClient};`.

**There is no debug-mode switch.** `ClientBuilder::in_debug_mode`, `Client::in_debug_mode`, the `DebugMode` type, the CLI `--debug` flag and the `MIDEN_DEBUG` environment variable do not exist — a `.in_debug_mode(..)` line will not compile. What replaced them is a debug adapter, and it is narrower than it sounds: the CLI has its own `dap` feature that is **not** enabled by default, so a stock `miden-client` binary exposes nothing. Built with it, `--start-debug-adapter <ADDR>` (optionally `--record <FILE>`) is accepted by exactly two commands — `exec` and `consume-notes`. Passing it to `mint`, `transfer`, `swap` or a PSWAP command is an unknown-argument error. MASM print-style debugging goes through the `miden::core::debug` procedures, which print unconditionally, so there is nothing to gate.

`build()` fails with `ClientInitializationError` if **either** the RPC client or the store is missing — they are two independent checks, so supplying only one is not enough.

Use separate paths (`local-keystore/`, `local-store.sqlite3`) to avoid contaminating testnet state.

## Step 3: Create a local validation binary

Add a local validation binary alongside your existing network/testnet validation binary, mirroring its structure but swapping in `setup_local_client()`. Pick any conventional name for it (for example `validate_local`) -- adjust to your repo's binary layout.

The binary must:
1. Call `setup_local_client()` instead of the network setup function
2. Sync state: `client.sync_state().await?`. This is **mandatory before the first submit**, not just good hygiene: transaction inputs are sealed against chain state, and a client that has not synced genesis and the chain tip cannot resolve the encryption key. It also needs the chain's `ProtocolConfig`, which selects the native fee asset.
3. Build contracts (same as the existing binary)
4. Create accounts, create notes, submit transactions
5. Sync again after each transaction submission
6. Poll `sync_state` with a deadline until the submitted transaction ID is committed. A local account update can still be pending. Report discarded transactions and timeouts.
7. Verify final state matches MockChain test expectations
8. Print clear pass/fail for each verification step

Key differences from the network binary:
- Localhost endpoint (port 57291)
- Separate keystore and store paths
- Must handle block production timing (sync + wait between submissions)

## Step 4: Run and Verify

Configure the binary with fresh test-only client paths before running (use the disposable node from Step 1). The helper in Step 2 reads the exported `TEST_DATA` variable. It is local to this example.
```bash
# Use new test-only paths instead of deleting an existing store or keystore.
# Configure the validation binary to use these paths before running it.
TEST_DATA="$(mktemp -d)" || exit 1
export TEST_DATA
mkdir -p "$TEST_DATA/local-keystore"
# SQLite will create "$TEST_DATA/local-store.sqlite3" on first use.
cargo run --bin <your-local-validation-binary> --release
```

### Verification Checklist

- [ ] `sync_state()` succeeds (node reachable, no version mismatch)
- [ ] Account creation succeeds (account appears after sync)
- [ ] Note publication succeeds (transaction accepted by node)
- [ ] Note consumption succeeds (state transitions as expected)
- [ ] Final state matches MockChain test expectations
- [ ] No RPC timeout errors
- [ ] Node logs show no errors

## Step 5: Inspect Node Logs

Run the node with verbose logging. The helper script honors `RUST_LOG` and writes a per-component log file per service; if you launch the binaries directly, set it on the process you want to inspect (the sequencer carries the RPC):

```bash
RUST_LOG=info make start-node
# or, running the sequencer directly:
RUST_LOG=info miden-node sequencer --rpc.listen 127.0.0.1:57291 --data-directory <data>/node \
  --validator.url http://127.0.0.1:50101 --ntx-builder.url http://127.0.0.1:50301 \
  --block.interval 3s --batch.interval 1s \
  --rpc.network-tx-auth-header-value "$NETWORK_TX_AUTH" \
  --batch.builder.wallet-account-id "$BATCH_BUILDER_WALLET" --disable-account-allowlist
```

Look for:
- Transaction acceptance/rejection messages
- Block production confirmations
- Error or warning lines

## Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| `Unavailable` RPC error | Node not running or wrong port | Start node, verify the sequencer's RPC is listening on 57291 |
| `RpcError::AcceptHeaderError` | Unsupported media type or missing or mismatched genesis commitment | Check the endpoint and genesis, then compare the node with `miden-node-proto-build` in the client lock. Client 0.19.1 pairs with node 0.18.4. |
| Sync fails at a validator configuration change | Outdated client or missing `SyncChainMmrV2` support | Use the v0.19 client and a node serving V2. Verify that the synced height advances across the change. |
| `miden-validator start` exits immediately | Missing validator or threshold storage-key material | Pass `--signing-key.hex`, `--encryption-key.hex`, `--storage-key.file` and `--recovery.url` as in the helper |
| Unknown-argument error on `bootstrap` | Using the old flag names | Genesis is its own `miden-genesis build` step with `--accounts-config`, `--native-faucet`, `--funding-account`, fee, timestamp and validator-key flags, and all three `bootstrap` commands take `--genesis <path>` (not `--file`, not `--genesis-config-file`) |
| Unknown `--rpc.rate-limit.*` argument | Removed v0.16 CLI flags | Remove them and use the sequencer flags above |
| Sequencer fails to start | Missing fee collector or batch-builder wallet ID | Create and deploy the fee collector, then pass `--batch.builder.wallet-account-id` |
| Account creation rejected by allowlist | Registration required | Use `MIDEN_ACCOUNT_ALLOWLIST=1` to test registration, or disable the allowlist for ordinary local validation |
| Private notes never arrive | No note transport configured | `ClientBuilder::for_localhost()` sets none — run `make start-note-transport` and pass `.note_transport(..)` |
| Transaction rejected | Invalid proof or state | Inspect the failing transaction, its input state and the node logs before retrying |
| Account not found after creation | Haven't synced | Call `sync_state()` after account creation |
| Store errors or deserialization failures | Stale state from previous session (or artifacts from an earlier protocol version, which do not round-trip) | Preserve existing data and bootstrap a new disposable directory with a matching genesis and fresh client paths |
| `.sqlite_store(..)` does not compile | Extension trait not in scope | `use miden_client_sqlite_store::ClientBuilderSqliteExt;` |
| Block not produced | Node produces blocks on the sequencer's configured cadence | Submit a transaction; check the sequencer's `--block.interval` (and `--batch.interval`) settings, or consult `miden-node sequencer --help` |
