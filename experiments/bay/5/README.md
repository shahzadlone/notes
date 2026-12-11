# 5 — Terrarium, named private Alpine boxes

**Procedure, not a success claim.** After 4 has stopped, preserve private runtime HOME and complete the same 50-checkout/25-agent workload as #3. The verified x86-64 [v0.8.1-beta](https://github.com/terrarium-sh/terrarium/releases/tag/v0.8.1-beta) distribution contains its own base and kernel; digest `42485eea5762418d45a1bd62585c738e36df80612a4c13cb65d8e572bad76e32`. Unlike raw msb no OCI registry or Docker daemon is required. Release tar's `terra` needed `chmod 755`; version then reported `0.8.1-beta+0e68770`.

```sh
# Shared, run once if not already prepared in experiment 3:
bash experiments/3/install.sh
bash experiments/3/prepare.sh
# Native Alpine agent, same upstream omp version:
bash experiments/5/prepare-musl.sh >experiments/5/prepare-musl.log 2>&1
bash experiments/3/launch.sh 5
```

`recipe.yaml.in` → `boxes/base.yaml`; actual commands and return codes go in `observations/`. `terra ./base.yaml setup --trust-recipe` builds once; only lab-generated tools and git bundle appear in setup's read-only share; setup has networking disabled. Then `terra base storage export base.terra`; import an independent disk for every numbered project. `terra BOX -d`, `terra BOX exec -- /usr/local/bin/inside init SLOT 5 model.bench`, `terra BOX stop`, `terra BOX -d` preserve the clone and home *inside* the VM; no workload host mounts. A declared DNS record resolves `model.bench` to `HOST_LOOPBACK`, with an allowlist for `model.bench:28746` only. This is not an air gap; no permission to other host services is intended. No actual agent API keys supplied. The experiment-provided config disables the interactive welcome wizard only in the disposable home.

Herdr runs outside guests and launches `terra BOX exec -t -- /usr/local/bin/inside PHASE SLOT 5` for each. `trial.py` requires independently stored assistant replies, not screen echoes, reads session IDs and guest process cwd, and records cgroup state, errors and timings. At migration, `terra BOX storage export new/exports/BOX.terra` then `terra --project NEW/boxes BOX storage import --trust-recipe ARCHIVE` with a new controller HOME and a different project path, followed by cold boot and `omp --continue` at the same guest path. No live RAM checkpoint claim; exports may contain sensitive environment/settings in ordinary use. Full box export, relocatable project manifest and allowlisted model bridge solve different problems. The recipe and CLI distribution accompany a real migration even when an archive imports standalone.

Clean up only `backend.sh 5 old stop SLOT`/`new stop SLOT`; inspect `backend.sh 5 old list 0` and `... new list 0`. Keep stopped storage and `.terra` archives when disk permits. No blanket `terra rm` or global policy changes. Versions, resource caps and limitations in [#3](../3/README.md); upstream [security](https://github.com/terrarium-sh/terrarium/blob/v0.8.1-beta/docs/security.md) and [storage](https://github.com/terrarium-sh/terrarium/blob/v0.8.1-beta/docs/usage.md#stop-storage-and-removal).
