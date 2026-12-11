Public Git: 49/49 newly completed; user supplied #1. Wall span 986s; per-clone median 50s, p95 128s (whole seconds).

| Stage | Accepted commands | Repo cwd live together | Answer records | Correct answer | Wait p50 / p95 s | Wall s | Peak scope MiB | Scope CPU s | Host busy % | Min host available MiB | Scope OOM kills |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| first | 25 | 25 | 25 | 25 | 21.475 / 30.805 | 33.26 | 7943.5 | 163.2 | 63.65 | 11002 | 0 |
| continued | 25 | 25 | 25 | 23 | 16.561 / 25.044 | 30.194 | 6202.4 | 103.1 | 59.95 | 12759 | 0 |
| fresh | 25 | 25 | 25 | 23 | 18.952 / 27.706 | 31.656 | 12288.0 | 144.7 | 58.47 | 18404 | 0 |
| recovered | 25 | 25 | 25 | 23 | 19.563 / 27.37 | 38.349 | 10126.3 | 94.1 | 51.31 | 19358 | 0 |

revision: 9ec3af48c07d655bb974ca1f13e332ce1df5bcb3, full_clones: 50, active_slots: 25, copy_seconds: 78.481, same_id_after_continue: 25, fresh_new_id: 25, exact_id_after_recovery: 25.
`du -sk` totals, source and destination (GiB): 11.930, 11.930. These are per-tree allocated block counts, not unique Btrfs physical bytes.
