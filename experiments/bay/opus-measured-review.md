# Sandbox ranking for this user's 25-session local setup

## Ground rules applied
- I rank only what the supplied evidence shows. CPU timings and move times come from different sources, some of them nested, and the prompts differed. So speed and model accuracy do not affect the order.
- A **full pass** means all of the following were shown together: private guest-owned clones, 25 concurrent real sessions in each wave, correct cwd, the original session IDs restored, and dirty work preserved.
- None of the nine options has evidence for:
  - strict network hard-off
  - scoped secret substitution
  - grant revocation
  - an adversarial isolation audit
  - cross-architecture portability
  - restore on independent hardware

  Those gaps apply to every option, so they do not separate them.

## Ranked list

**1. Incus VMs (full pass)**
- **Pros:**
  - 50 isolated VMs, each with its own project disk.
  - Every wave had its own kernels, cwds, exact continuation and restoration.
  - Mature, account-free, with a built-in instance, storage and network management API.
  - Native export works on the same Btrfs pool.
- **Tradeoffs:**
  - Needed paced boot: two pressure-guard aborts happened before pacing was added (nested run).
  - External volumes and authority state must be exported separately.
  - Still needs a Bay broker and a stable project-to-instance map.

**2. QEMU/libvirt (full pass)**
- **Pros:**
  - 50 private domains and disks, 3×25 concurrent sessions.
  - Original IDs restored on both reopens; dirty files preserved.
  - Mature and transparent, with no extra platform layer.
- **Tradeoffs:**
  - The portable bundle is the heaviest to maintain: base image, all writable overlays, volumes, UEFI vars and XML.
  - Network and access configuration must be regenerated on restore.
  - Bay would have to build most of the lifecycle and catalog tooling itself.

**3. microsandbox v0.8.4 (full pass)**
- **Pros:**
  - No host mounts and model-only vsock, which matches the top safety priority by design.
  - 50 private exports and imports, 25/25 sessions with correct cwd and ID in all three waves.
- **Tradeoffs:**
  - Restore failed with an empty image cache until the base image (~463 MiB) was bundled explicitly.
  - Requires a short AF_UNIX socket path.
  - Hard-off and secret substitution are untested.
  - The project is younger than #1 and #2.

**4. Terrarium v0.8.1-beta (full pass)**
- **Pros:**
  - The simplest portability shown: one archive per project, no extra base cache, ~23 GiB for all 50.
  - The dirty-state marker was proven in the source.
- **Tradeoffs:**
  - Beta software.
  - The first unpaced wave tripped the PSI guard; 3 s spacing between launches fixed it.
  - The model-only grant is not a strict off switch.
  - Secret substitution is weaker than documented broker designs.

**5. microvm.nix (full pass, but restore shown only on the same Nix store)**
- **Pros:**
  - 50 hash-verified disks and 25 separate kernels per wave.
  - 25/25 original IDs and work in progress kept; 75 clean shutdowns.
  - Problems were recovered without disabling the safety guards.
- **Tradeoffs:**
  - The flake alone does not capture dirty state, so the disks must travel too.
  - The runner closure is ~2.17 GB, and restore was only shown on the same Nix store; an empty machine is untested.
  - Adds a Nix operational dependency.

**6. Self-hosted E2B Embed (one project only)**
- **Pros:**
  - Firecracker, working control plane, a good worker API, no hosted dependency.
  - One project ran a full lifecycle: dirty work and the exact conversation recovered at a new cwd on a fresh registry.
- **Tradeoffs:**
  - 25 sessions did not fit:
    - 25 × 512 MiB needs a 12.5 GiB hugepage reservation, and the swap guard tripped before full launch.
    - At 384 MiB the guest OOM-killed omp.
  - The native snapshot returned 404 on a fresh backend, so it is not a portable backup.

**7. CubeSandbox v0.9.0 (one project only)**
- **Pros:**
  - One guest answered and resumed with the same ID.
  - After raising the cap, a census reported 25 running plus 25 paused sandboxes.
  - Has an E2B-style worker API.
- **Tradeoffs:**
  - The first full agent wave hit the low-memory safeguard, so 25 agents were not shown.
  - The default catalog cap blocked saved slots.
  - Pause/snapshot is not portable across independently provisioned nodes.
  - Not a durable project or session catalog.

**8. inoio/agents-sandbox v0.7.4 (not a strict pass)**
- **Pros:**
  - Ran near the target scale.
  - History recovery matched 25/25.
- **Tradeoffs:**
  - `/workspace` is a read-write host checkout, which conflicts with the guest-owned clone requirement.
  - Host config, potentially including credentials, is provisioned by default; it had to be explicitly disabled.
  - Only 24/25 original IDs were provable; the fresh repo-only move gave 18/25; 24/25 destination cwds in the sample.

**9. Docker sbx local v0.56 (no backend evidence)**
- **Pros:** Its credential broker is the strongest documented design among the nine.
- **Tradeoffs:**
  - Nothing ran: the first mountless create returned "not signed in to Docker".
  - Zero clones, agents, recovery or launch results.
  - Free local compute is not the same as account-free. That does not mean payment is required.

## Which of the top 3 to use when
| Option | Use when |
|---|---|
| **Incus** | Default for the 25 interactive project sessions. Managed lifecycle, per-project volumes and network profiles fit the three network modes. |
| **QEMU/libvirt** | Fallback behind the same broker interface. Also for when you want a minimal, fully inspectable stack, or to archive a single project with explicit control over every artifact. |
| **microsandbox** | Disposable child agents: no host mounts, model-only egress, lightweight. Treat it as a pilot for children, not as the durable project store. |

## Evidence limit most likely to change the winner
Network enforcement is untested on every option:
- strict offline mode
- the balanced mode with a scoped secret proxy
- revocation

Balanced mode is a stated core requirement. If Incus ACLs plus a Bay-owned proxy cannot prove hard-off and scoped secret injection, the ranking could shift:
- toward microsandbox, whose vsock-only design already narrows egress, or
- toward sbx's documented broker, if account-free local use becomes possible.

A second, lesser limit: Incus's pacing and restore results come from a nested setup, and its external-volume export is still a separate step.

## Proposed Bay engineering decision
1. **Adopt Incus VMs as the primary Bay backend** behind a backend-neutral broker. Keep QEMU/libvirt as the second implementation of the same interface.
2. **Storage and portability:**
   - The broker owns a stable map from project to instance and volume.
   - Each project gets a guest-owned private clone on its own volume, never a host mount of home, the vault or sibling projects.
   - Conversation portability uses `omp pack` / `unpack --cwd`; that path is proven, while raw JSONL copies are not.
3. **Safety and scope:**
   - Bay-owned instances get a label, and the broker touches only labeled instances, never other sessions.
   - Launch pacing and the host pressure guard are mandatory and are never disabled.
4. **Entry:** Herdr stays on the host and attaches via the broker. The entry argv is configurable per session (omp, pi, codex, claude, shell, arbitrary).
5. **Network:** three profiles, offline, balanced and full WAN. Balanced uses a host-side, per-project scoped secret proxy owned by Bay, not by the backend.
6. **Ship gates (none run yet):**
   - Strict offline egress test.
   - Secret-proxy scope and revocation test.
   - Restore of a full export, including external volumes, onto a freshly installed Incus.
   - Non-nested 25-agent paced wave on the laptop itself.

   If the network gates fail, re-evaluate microsandbox before committing further.

*No tools were run and no tests were performed in this review; it relies only on the supplied evidence.*
