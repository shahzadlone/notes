# Bay workstation experiments

Which local runtime can keep 50 independent projects saved, run 25 at once, and reopen the right checkout **and** conversation after a cold move? Five sandbox backends completed that lifecycle on the test laptop. The host-folder control also completed it but provided no guest boundary. None of these trials was an independent-machine recovery test or security certification.

| Slot | Backend | Measured outcome |
|---|---|---|
| [1](1/RESULTS.md) | Host folders, Herdr + omp | 25 original IDs and destination working directories recovered with pack/unpack; not isolation. |
| [2](2/result.md) | Incus VMs | Passed with compatible pool, external project disks and operator-managed daemon. |
| [3](3/RESULTS.md) | Raw microsandbox | Passed after transferring the exact base image and regranting the model socket. |
| [4](4/README.md) | Docker Sandboxes | Signed-out mountless creation blocked before enrollment. |
| [5](5/RESULTS.md) | Terrarium | Passed with staggered admission; native exports restored into a fresh registry. |
| [6](6/RESULTS.md) | agents-sandbox | Partial: later waves reached 25; initial and repo-only waves had losses. |
| [7](7/result.md) | QEMU/KVM + libvirt | Passed after transferring the base, writable disks and per-domain state. |
| [8](8/result.md) | microvm.nix | Passed after recovery and correcting a copy permission. |
| [9](9/README.md) | E2B Embed | Full cohort blocked by host pressure; one-project recovery tested separately. |
| [10](10/RESULTS.md) | CubeSandbox | 25 sandboxes but 22 first-turn proofs before the guard stopped the wave; a separate one-project recovery passed. |

[Results and timing definitions](RESULTS.md) · [Recommendations and independent review](DECISION.md) · [One-project adoption](ADOPTION.md). The [original brief](original-overview.md), [upstream comparison](research/comparison.md), [feasibility plan](feasibility-plan.md) and [proposed Bay workflow](BAY-WORKFLOW.md) are design records, not implementation claims. For supported commands use [Bay](https://github.com/shahzadlone/bay) or [Session Map](https://github.com/shahzadlone/session-map).

## Reproduce or hand off

For development, start a new session in the **Bay** checkout for the VM runtime or the **Session Map** checkout for the picker, and read that repository’s `AGENTS.md`. Keep comparative research here. Moving a checkout does not move an existing omp or Herdr conversation. The operator’s exact paths are recorded privately in `local/original-workspace/migration-handoff.md`.

Start with the [protocol](SKILL.md) and [authority and safety limits](SAFETY.md). The public fixture was [defradb.rs at `9ec3af48`](https://github.com/sourcenetwork/defradb.rs/tree/9ec3af48c07d655bb974ca1f13e332ce1df5bcb3), with omp 19.4.11 and Herdr 0.9.5. The host had 16 logical CPUs, about 31 GiB RAM, Btrfs and KVM. Use disposable hardware or an isolated lab, synthetic edits, a fresh project namespace and budgeted local inference. Run one backend at a time. Check concurrent working directories, completed turns, identity after shutdown, and staged/dirty/untracked content after restore separately. Record failures, guard stops and host differences rather than extrapolating from a pilot.

This Git tree contains reports, procedures, aggregate evidence and runner source, **not a turnkey lab**. Unlinked logs, disks, checkouts, snapshots and observation paths in the historical reports describe the original runs; they are not shipped or required. Start any new benchmark in a disposable workspace with new inputs, namespaces and keys. The small private kit at `local/fixtures/` contains only the verified model and server, Herdr, microsandbox runtime and firmware, the exact Defra seed bundle and the pinned offline image base. No historical guest registry or project disk is part of that kit.

**Archive footprint, not install size.** The original ten trials occupied about 531 GiB (`du` before migration). About 200 GiB was shared lab data, 99 GiB was Terrarium, and 74 GiB was CubeSandbox. The bulk archive was retired after the [independent kit recovery drill](https://github.com/shahzadlone/bay/blob/main/docs/acceptance.md); the retained kit occupies about **1.15 GiB**. The old allocation record is private at `local/original-workspace/RETENTION.txt`. A compatibility link under the former `.lab/microtools/` path lets existing Bay test receipts locate the retained runtime and firmware; it is not a second copy of the experiments.

During removal, available HDD filesystem space increased by 559,615,803,392 bytes (about 521 GiB). This is an observed before/after change, not a sum of exclusive Btrfs extents.

- [QEMU process wrapper](2/qemu-exec.py): takes the absolute executable and its arguments; changes transparent-huge-page policy for that process, not the host.
- [Dirty checkout fixture](4/fixture.sh): guest-only; `init` consumes a prepared seed bundle and writes synthetic changes. Default mode verifies them.
- [Terrarium recipe](5/recipe.yaml.in) and [Nix runner](8/flake.nix) with [locked inputs](8/flake.lock): build inputs, not complete projects; supply disposable payloads and volumes.
- [Microsandbox/Terrarium summarizer](3/summary.py) and [Cube summarizer](10/summarize.py) require private-format observation trees. Run in a scratch bench: the former writes its slot’s `result.json`, the latter prints JSON. Missing inputs do not establish a successful run. Published summaries are historical measurements; slot 6’s JSON retains only aggregate numeric fields.

The [historical runner source and manifest](runner-source/README.md) preserves the shared cohort driver and all ten slots’ adapters in their original relative layout. It is reference code, not a supported installer. Read the manifest before adapting it: some guest-only stages format storage or change networking, and the public copy contains neither the lab nor the inputs those stages assume.
