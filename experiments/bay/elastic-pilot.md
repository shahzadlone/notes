# Elastic Defra workspaces: keep the operator boundary intact

**Updated question:** how close can a confined workspace get to ordinary folder behavior? Fleet counts below are historical, not the selection rule. The [new workspace contract](https://github.com/shahzadlone/bay/blob/main/docs/design/workspace-contract.md) keeps the barrier replaceable. [Three Linux process trials](https://github.com/shahzadlone/bay/blob/main/docs/design/process-pilot.md) ran two overlapping offline OMP sessions per launcher, each with a nested OMP worker. Direct Bubblewrap + seccomp was offline; Codex and SRT both demonstrated an approved HTTPS request and an explicit proxy refusal. No paid inference, production qualification or universal winner.

Question: can fifty saved projects use ordinary directories for private state, borrow unused RAM, and reach twenty-five **simultaneously live and independently witnessed** OMP sessions without trading away the desktop boundary? This experiment adds two candidates to the [original experiment ledger](DECISION.md). A stopped project, running container, visible OMP terminal, and persisted model reply are four different observations.

## Direct laptop test

Public `sourcenetwork/defradb.rs` at `9ec3af48c07d655bb974ca1f13e332ce1df5bcb3`, git bundle SHA-256 `e07e935300000b962cae43730ca2d5abd005bf67fad0a132c0d5ecdd3293cf0f`. Same offline Bay OMP 19.4.11 image `5471bc948a0e42013c9d023a382667f3f307ab79a307c281d413b2b9b4edb52b`. No paid calls, host checkouts, personal account files or preexisting Herdr sessions. Arch packages verified with distro signatures; runsc package digest verified against the signed [gVisor release index](https://storage.googleapis.com/gvisor/releases/dists/release/InRelease).

| Selected runtime | Podman | Image `load` | Container `run` | Defra cloned **inside** | Live OMP |
|---|---|---|---|---|---:|
| crun 1.31 | 6.2.1 rootless | exit 125 | exit 125 | No | 0 |
| runsc 20261207.4 | 6.2.1 rootless | exit 125 | exit 125 | No | 0 |

The direct tests used separately created private engine stores, explicitly selected runtime executables, an offline prebuilt image and `--network=none`. **Neither OCI executable received a workload.** Podman failed earlier: `newuidmap: Could not set caps`. The process inherited `NoNewPrivs: 1`, seccomp mode 2 and no effective capabilities. Both subordinate-ID files supplied 65,536 IDs. Mapping the caller's ID alone worked; mapping subordinate IDs failed independently of Podman. Thus simply installing Podman, switching `crun` to `runsc`, adding more RAM, or pacing launches differently does not address this result. This is evidence about the launcher context, not that rootless Podman can never work on this distribution.

Don't drop the caller's no-new-privileges restriction, connect to a privileged service, or request sudo as a fallback. The [Podman single-ID alternative](https://docs.podman.io/en/latest/markdown/podman.1.html#rootless-mode) can ignore chown failures and collapse ownership; the locked image includes `/etc/shadow` at `0:42`. That is a different permission model, not a pass. For an operator-configured compatible environment, also account for Podman's [attempt to move its pause process to a user-manager scope](https://github.com/containers/podman/blob/v6.2.1/libpod/runtime.go#L632-L640). Capping only a CLI process or hiding the container socket inside the guest doesn't establish that all helpers count against the fleet budget.

## Native control in a new checkout

One unprivileged process under its own `MemoryMax=3G`, no-swap, 512-task scope on Linux 7.3.8 and Btrfs. New public git clone, no agent on the bare host. Stages block until independently sampled. The file was filled with random data, synced, unlinked while still open, then closed. The process stayed alive through all six samples; it did not exit to release its allocation. Units MiB; whole-scope counters rounded down.

| Stage | Current | Anonymous | File cache | Open file allocated | Names pointing to file |
|---|---:|---:|---:|---:|---:|
| Before | 20 | 18 | 0 | — | — |
| Touched 256 MiB | 276 | 274 | 0 | — | — |
| After unmap | 20 | 18 | 0 | — | — |
| Wrote and synced 64 MiB | 85 | 18 | 64 | 64 | 1 |
| Unlinked, still open | 85 | 18 | 64 | 64 | 0 |
| Closed last descriptor | 21 | 18 | 0 | — | — |

Physical RAM charge moved with the live allocation. An open descriptor kept the file and its cache alive even after deletion. The host pool reported the same `f_bavail` at all six immediate observations: this trace **does not** demonstrate that the pool returned exactly 64 MiB at close. Reflinks, open handles, snapshots, delayed filesystem accounting and other writers must be separated in any disk claim. `du`, cgroup file cache and pool free bytes answer different questions.

## Independent test OS: a different result, still not a workload pass

A fresh two-vCPU KVM guest had its own package installation and subordinate-ID configuration. The ordinary guest account verified rootless Podman, overlay storage, cgroup v2 and UID map `0 → 1001` (one ID), `1 → 100000` (65,536 IDs). This validated the engine prerequisite without weakening the laptop caller. The project test had a 1,856 MiB/no-swap/448-task inner budget; a separate physical-host watchdog governed the outer VM. The fixtures and runtimes were staged, but the watchdog stopped the VM **before either container pilot**: physical memory `full avg10=1.22%` (cutoff 1.00%), 19,712 MiB available, ~2,562 MiB of scope headroom, zero OOM kills. No retry after that safety stop. [Sanitized samples](elastic-receipts.json).

**Decision: zero qualifying new runtimes for a 25-live ramp on this setup.** No new Defra guest clones, OMP PTY, returned container pages or migrated journals were witnessed on either candidate. No basis for extrapolating 25 from native directory tests or from idle `podman info`. Next comparable run: a dedicated or quieter operator-provisioned Linux machine with normal rootless mappings, an enforceable bounded storage pool and the same physical watchdog. Verify one complete project per runtime, disk/snapshot retention, memory reuse by a still-live sibling, then a paced growing cohort with persisted OMP replies. Do not reduce the watchdog sensitivity to turn this outcome into a pass.

## Follow-up: the shipped VM backend, with preparation separated

One new current-Bay trial on the same 31.3 GiB machine staged and verified all 25 private Defra VMs one at a time, stopped them all, then reopened them under the unchanged desktop guard. The preceding 60-second baseline qualified; sampled host full memory PSI stayed zero throughout preparation. During the reopen phase seven OMP pane leaders were individually verified, five rechecked together. The trial stopped before slot eight at 1.07% host full memory PSI, 0.00% in-scope, 19,556 MiB available, zero scope OOM kills. The host compositor's one-second protocol probes had a p95 of 0.067 ms at baseline and 0.124 ms during opens. They do not attribute the stall or prove smooth rendered frames. All 25 disks were stopped, no model loaded. [Timing, hashes, checkout and process receipts](https://github.com/shahzadlone/bay/blob/main/tests/e2e/prestage-receipt.json). Moving clone work out of the live ramp qualified the **saved-library** use case but did not qualify 25 concurrent agents under this guard.

## What did ship independently of the runtime choice?

Bay can queue an approved settings channel on explicit projects with one `bay profile-set defra @tools -- gents notes` operation. A scoped loopback test with real Pi 1.9.1, Bay's production project broker, and OMP 19.5.1's authentication gateway got a streaming reply from a **synthetic** account. It rejected a wrong model/account and admin routes; a quota error did not switch billing identities, and revocation took effect. This was an integration test, not a real subscription, new container network policy, subscription refresh test, or permission to read the operator's auth files. See Bay's [network and accounts reference](https://github.com/shahzadlone/bay/blob/main/docs/reference/network.md).

## Does reducing each isolated VM to 384 MiB get to 25?

No pass on the shared desktop. With the same Defra baseline and hard desktop limits, the first guest kernel killed OMP at 359,740 KiB anonymous RSS before Herdr could show a usable agent; the host still reported 21,431 MiB available. Separately, the Pi-image trial crossed the host-wide memory stall threshold (1.49% vs. a 1% stop) during first enrollment, **before Pi launched**. Neither result is a count of how many Pi sessions fit, nor does it imply the host cannot ever run 25. No model calls, no operator accounts. The trials used separate scopes and registries; both shutdown censuses showed their sole VM stopped, with no cleanup errors. Test disks were removed, small evidence files retained. See the [two receipts](https://github.com/shahzadlone/bay/blob/main/tests/e2e/compact-resident-receipt.json) and [reproduction flags](https://github.com/shahzadlone/bay/blob/main/docs/acceptance.md).

For the next comparison, keep the original host watchdog. Isolate **guest sizing** from **desktop contention**: first measure startup, a real turn, and representative tool use in one guest with enough headroom; then use that size for a quiet-host cohort. Don't lower the VM ceiling until OMP fails just to fit a nominal aggregate budget. Don't credit a cloned repo, a shell, or a dead pane as a working agent.

## Work-first OMP pilot at 640 MiB

The [work-first protocol](https://github.com/shahzadlone/bay/blob/main/docs/acceptance.md#measuring-25-open-project-terminals-before-adding-inference) requires a real local turn and an independent Rust source search before scaling. The first guest rendered OMP but lacked the `oom_kill` counter. The harness stopped with 387,436 KiB guest memory available. The revised console check distinguished that boot log from the preceding 384 MiB kill in offline verification. The next scope was denied at its first sample: host memory `full avg10` 1.43%, host available 16,985 MiB, scope charge 17 MiB, no VM started. This is evidence of host pressure **before any fleet load**, not proof of what caused it. No pilot turn or search completed. The only VM stopped and its disks were removed. Do not infer a capacity from this preflight refusal or retry in a loop. [Receipt](https://github.com/shahzadlone/bay/blob/main/tests/e2e/work-pilot-receipt.json).

## Relationship to the previous ranking

- Keep Bay/microsandbox for existing projects and as the verified local VM route. It has stronger tested recovery evidence than either new candidate, but the current release doesn't return writable guest disk blocks on a simple delete/stop. Don't market that as folder-like elasticity.
- Keep gVisor as the first **experiment** for an extra isolation layer with directory-backed private state. Keep crun as its Linux-compatibility control; a shared host kernel is not an automatic fallback from a requested stronger boundary. No desktop density ranking between these two follows from identical engine setup failures.
- Incus VMs or libvirt remain meaningful for an independently managed Linux host with per-project kernels. The older successful 25-project raw runtime experiments had different hosts/guards/workflows. They aren't new Bay evidence. The current Bay VM protocol witnessed five concurrent interactive agents on this desktop before pressure stopped further admissions. It did not demonstrate five concurrent builds, a hard ceiling of five, or twenty-five working agents.
- Keep fifty saved projects and start only the ones needed. For a twenty-five-live claim, use one protected aggregate memory and disk pool, budget all helpers, ensure rollback/cleanup, and use the same independent census before claiming density. A farm of twenty-five SSH connections into one shell is not a substitute.
