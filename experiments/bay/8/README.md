# 8 — microVM.nix on nested KVM

[Measured outcome, failures, and cold archive](result.md).

## Measured preparation (no guest workload)

* Source checked out from [microvm-nix/microvm.nix at `b3d2fae`](https://github.com/microvm-nix/microvm.nix/tree/b3d2faec8b67921d5ddbd424c52bef040f5d17d7). `flake.lock` also pins nixpkgs `02c087f` and transitive Spectrum `77d2389`; the QEMU runner does not use Spectrum's graphics package. Nix was provided only inside the disposable Ubuntu 24.04 outer VM via the Noble `nix-bin` package. No Nix installer, registry addition, daemon or provider account on the personal machine.
* `prerequisites.log`: at preparation the outer lab advertised 8 vCPUs, 12,246,824 KiB RAM, zero swap, 152 GiB free disk, with HTTP 200 for the upstream source and official cache. `kvm.log`: outer Linux 6.8, Nix 2.18.1, io_uring enabled; dropping to an unprivileged identity with just the `kvm` group returned KVM API version 12 and a successful `KVM_CREATE_VM` ioctl. This is not a successful guest boot.
* Ran `nix --extra-experimental-features 'nix-command flakes' flake lock`, then `nix ... build --dry-run --no-write-lock-file .#default` in `/root/bay/nix8/recipe`. Only `flake.nix` and the lockfile belong in this directory; never import a directory containing disks, SSH identities, or transcript evidence as a Nix path input. Time for lock creation: 16.966 s. The first dry run refused a locked administrative account; the recipe explicitly opted into no root/wheel login rather than adding a privileged SSH key. Final evaluation succeeded in 10.035 s: **239 derivations planned, 551 cached paths, 774.91 MiB compressed / 2,386.73 MiB unpacked** (`plan.log`). These are Nix estimates, not measured VM disk size, download time or proof the runner built. Repo flake's published microvm.cachix.org key was passed explicitly alongside the official cache, without disabling signatures. No image or kernel build was started during baseline measurement.

## Execution procedure

Only after the #7 operator releases the lab and the #8 dispatcher grants GO:

```sh
cd experiments/8
./dispatch.sh GO-8
```

The guard checks free space and actual available RAM (14,368 MiB for 25 × 512 MiB plus QEMU/outer headroom), the selected free local inference endpoint, scope and owned runtime paths. `run.sh` builds one immutable read-only NixOS/QEMU runner. `enroll.sh` creates 50 independently checked-out pinned Git clones from the lab bundle (no linked object alternates), each in a separate sparsely allocated 1 GiB ext4 image, with a staged and an unstaged README edit and a project-specific untracked note. For the 25 active disks, an unprivileged user runs each QEMU process. Only the per-project volume is writable; a small read-only tool disk carries standalone omp and the verification program. Each project has its own SSH host key. No mounts from the personal computer, no agent forwarding, no default route and no broad Internet access: a restricted private SLIRP segment exposes just a loopback-only SSH port. Herdr starts genuine SSH PTYs; each forwards only the local model port. One throwaway SSH controller is generated specifically for this run. No project code is run on the controller.

`trial.py` waits for real SSH from each guest, records 25 different kernel boot IDs, watches the guest transcript (previous turn markers, session ID and real assistant role), and requires a live `/payload/omp` with the expected guest `/proc/<pid>/cwd`. It reads the edition and rust-version from Cargo.toml. Transcript continuity and answer correctness are evaluated separately. Boot times are staggered, **two concurrent boots**; Herdr task timings start at submission. Each phase's cgroup includes its QEMU, SSH and private Herdr, not the model. A transport process on the outer host is not counted as an agent.

`guard.py` reads personal-host headroom, full-memory PSI avg10 and swap I/O every 2 seconds. It prevents admission below 5 GiB or above 5% full stall; it stops only #8 units in the disposable lab after three consecutive samples below 5 GiB, at or above 5% full stall, or at/above 32 MiB/s swap I/O, and immediately below 3 GiB. These are safety cutoffs, not attribution of system-wide pressure to QEMU. An emergency kill is not a clean export.

Shutdown attempts QMP ACPI poweroff via the supplied runner and waits for each actual QEMU child. A forced shutdown or remaining control socket fails the cold-export gate. Continued/migrated phases must match **all** original session IDs, dirty/staged data hashes, notes and actual guest cwd. `relocate.sh` fences the source directory, copies the complete stopped disks (not RAM), copies the read-only tools separately, hashes every private disk, and exports/imports the runner's Nix closure. A different lab `new/` directory and new Herdr registry exercise cold relocation with stable in-guest paths. Destination is on the **same physical laptop** and Nix store: successful import here would not prove restoration on a fresh physical host/empty store. The flake lock describes a reproducible system, not a backup of unpublished changes, model, mutable volumes, host access grants or agent history. Source-only clone/flake regeneration is not an acceptable substitute for transferred state. This protocol uses the full declared guest export (not a repository-only partial copy).

## Retention

`/root/bay/nix8/evidence` contains the small per-phase evidence. Only aggregate, redacted evidence belongs here; raw JSONL/panes, the repo bundle, VM media and the disposable SSH identity are private. Do not remove the shared model, Nix store, baseline fixture, shared lab, or other numbered participants. Full-cohort timing/accuracy, cold recovery and cross-host recovery are not established by the preparation above.
