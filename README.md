# Notes

A personal notebook for research, experiments, rough ideas, and useful things I want to find again.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="assets/soundings.png">
  <img src="assets/soundings.gif" alt="A little survey boat crosses an ink-and-paper chart of a quiet inlet." width="900">
</picture>

Some entries start with a question; others start with a command I know I’ll forget. I keep the rough attempts alongside the references worth coming back to.

## Notebook

**[GitHub token permissions for coding agents](notes/github-token-permissions-for-coding-agents.md)**  
A reusable token setup for issues, reviews, pushes, and CI. Includes the prefilled GitHub form and a guide to what needs a separate credential.

## Artifacts

Download one HTML file and open it offline, or use **Read in a browser**. Each page includes its own media, data and controls. Links to other guides are optional.

### [Bay · Workspaces](artifacts/bay/workspaces/)

These guides describe the design. For implemented features and measured support, see the [Bay technical documentation](https://github.com/sourcenetwork/bay/tree/main/docs).

- [Console interaction study](artifacts/bay/workspaces/bay-workspaces-console.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/bay/workspaces/bay-workspaces-console.html) — Try the mode picker, search a sample workspace library and inspect simulated resource activity without touching your machine.

- [Coding agent walkthrough](artifacts/bay/workspaces/bay-workspaces-coding-agent-walkthrough.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/bay/workspaces/bay-workspaces-coding-agent-walkthrough.html) — Follow one project from its first terminal session to a reviewed change.
- [Workspace lifecycle specification](artifacts/bay/workspaces/bay-workspaces-lifecycle-specification.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/bay/workspaces/bay-workspaces-lifecycle-specification.html) — Search the design contract for terminals, saved state, permissions and recovery.
- [Programmable workspaces and the Source Network stack](artifacts/bay/workspaces/bay-workspaces-programmable-source-network-stack.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/bay/workspaces/bay-workspaces-programmable-source-network-stack.html) — Review how an agent’s private edit becomes a verified installation.
- [Private workspaces for coding agents](artifacts/bay/workspaces/bay-workspaces-private-coding-agents.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/bay/workspaces/bay-workspaces-private-coding-agents.html) — An illustrated working day with DefraDB sharing, terminal examples and the experiments behind the design.

### [Bay · Isolation](artifacts/bay/isolation/)

- [Dynamic barriers across five runtimes](artifacts/bay/isolation/bay-isolation-dynamic-barriers.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/bay/isolation/bay-isolation-dynamic-barriers.html) — Explore what changes when a workspace switches its isolation boundary.
- [WebAssembly task permissions](artifacts/bay/isolation/bay-isolation-webassembly-task-permissions.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/bay/isolation/bay-isolation-webassembly-task-permissions.html) — Narrow a tool’s access to just the files and capabilities it needs.
- [Workspace portability lab](artifacts/bay/isolation/bay-isolation-workspace-portability-lab.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/bay/isolation/bay-isolation-workspace-portability-lab.html) — Compare native migration and file portability across 25 routes.

### [Bay · Design history](artifacts/bay/design-history/)

- [Product field guide](artifacts/bay/design-history/bay-design-history-product-field-guide.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/bay/design-history/bay-design-history-product-field-guide.html) — An earlier working day with two coding workspaces, draft and live modes, and sharing.
- [Workspace barrier comparison](artifacts/bay/design-history/bay-design-history-workspace-barrier-comparison.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/bay/design-history/bay-design-history-workspace-barrier-comparison.html) — Compare proposed boundaries, migration and policy defaults.
- [Workspace defaults review](artifacts/bay/design-history/bay-design-history-workspace-defaults-review.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/bay/design-history/bay-design-history-workspace-defaults-review.html) — The original preference decisions, preserved for reference rather than a new vote.
- [Engineering decisions review](artifacts/bay/design-history/bay-design-history-engineering-decisions-review.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/bay/design-history/bay-design-history-engineering-decisions-review.html) — Seven settled engineering decisions and the alternatives considered.

### [Gentrix · Desktop evaluation](artifacts/gentrix/desktop/evaluation/)

- [GUI field guide](artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-gui-field-guide.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-gui-field-guide.html) — Start here for the desktop decision, all 16 builds, four product architectures and a guide to the original studies.

- [After a restart](artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-after-a-restart.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-after-a-restart.html#receipt) — Follow one operation through a host crash, then inspect agent permissions and Unicode terminal history.

- [Session continuity](artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-session-continuity.html) · [Follow the Android experiment](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-session-continuity.html#phone) — Compare the next write after Vim exits, a native Gents reader on X11 and Wayland, and an Android note with a missing receipt.
- [Workspace limits](artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-workspace-limits.html) · [Open the five studies](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-workspace-limits.html#terminal) — Check a terminal’s next write after resize, Gents GUI integration, authenticated phone reads, Pinyin and screen reader behavior, GPU composition and DefraDB upgrades.

- [One live workspace](artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-joined-workspace.html) · [Open the illustrated journey](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-joined-workspace.html#workspace) — See all five experiments in one session. Follow a row into an embedded Gents review, lose a phone reply and recover the original workspace.

- [Integration trials](artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-integration-trials.html) · [Explore five experiments](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-integration-trials.html#sdk) — Compare two one-row providers, select Unicode text in a native grid, check a Gents pack from Chromium, drop a phone reply and interrupt a DefraDB commit.

- [Native workbench](artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-native-workbench.html) · [Follow the selected row](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-native-workbench.html#studio) — Open Files and a table beside one live shell, share a row with a phone reader, then replace the provider, coordinator and native window. See what DefraDB restores and what it must not.

- [Workspace rehearsal](artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-workspace-rehearsal.html) · [Compare the native windows](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-workspace-rehearsal.html#studio) — Scrub docking and parking, compare Rust terminal rendering and Linux update costs, and see what happens when a monitor disappears or a phone switches panes during composition.

- [One terminal, three windows](artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-native-terminal-surface.html) · [Compare Qt Widgets, egui and GPUI](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-native-terminal-surface.html) — See where a half-composed word lands, compare accelerated and software output, and follow a browser, Gents and a delayed phone handoff.

- [Workspace specialization](artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-workspace-specialization.html) · [Compare 16 builds](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-workspace-specialization.html#decision) · [Inspect changed regions](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-workspace-specialization.html#layers) — Follow a live draft, 34 PTYs, assisted input, renderer crashes and a delayed phone handoff. Includes lossless captures and data.

- [GPUI revisited](artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-gpui-revisited.html) · [Try phone to home](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-gpui-revisited.html#phone) · [See the workspace](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-gpui-revisited.html#workspace) — Compare stock and patched GPUI with egui and Qt, then inspect four delayed TCP sessions.

- [Native controls](artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-native-controls.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-native-controls.html) — Inspect five workspace states in 16 builds, filter by measured capabilities and follow focus, speech, guest and storage recovery trials.

- [Desktop qualification](artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-desktop-qualification.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-desktop-qualification.html) — Compare direct and bridged virtual displays, keyboard input, screen-reader speech, interrupted installs and rollback.

- [Toolkit decision brief](artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-toolkit-decision-brief.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-toolkit-decision-brief.html) — The original shortlist and trade-offs.
- [Browser and terminal lab](artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-browser-terminal-lab.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-browser-terminal-lab.html) — The underlying browser, terminal, accessibility, workspace and recovery experiments.
- [Qt, Electron and Rune prototypes](artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-qt-electron-rune-prototypes.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-qt-electron-rune-prototypes.html) — Compare Qt Quick, Electron and Rune at the same step. Replay a divider drag and see which drafts survive.
- [Wayland and input field trials](artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-wayland-input-trials.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-wayland-input-trials.html) — Native Wayland scale changes, Orca and Pinyin, browser controls, offline upgrades and six interactive pressure traces for Qt, Electron and Rune.
- [Fifteen-host workspace comparison](artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-fifteen-host-comparison.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/evaluation/gentrix-desktop-evaluation-fifteen-host-comparison.html) — 45 workspace captures, Gents and Pi Roam bridge experiments, concurrent terminals, crash recovery and platform evidence.

### [Gentrix · Desktop interaction](artifacts/gentrix/desktop/interaction/)

- [Living workspace](artifacts/gentrix/desktop/interaction/gentrix-desktop-interaction-living-workspace.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/interaction/gentrix-desktop-interaction-living-workspace.html) — Scrub a measured park and return, visit real guest components and compare 60 and 120 Hz offers across 15 desktop candidates plus Qt Quick.

- [Browser pane boundaries](artifacts/gentrix/desktop/interaction/gentrix-desktop-interaction-browser-pane-boundaries.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/interaction/gentrix-desktop-interaction-browser-pane-boundaries.html) — Replay 252 drags and compare what moves, when the pages repaint, and which accessible fields survive a renderer failure.
- [Semantic pane selection](artifacts/gentrix/desktop/interaction/gentrix-desktop-interaction-semantic-pane-selection.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/interaction/gentrix-desktop-interaction-semantic-pane-selection.html) — Rex design notes, a hands-on selection race and a 150,000-row viewer replacement trial across Electron, GPUI, GTK 4, Qt Quick and Rune. No toolkit selected.
- [Gents composer integration](artifacts/gentrix/desktop/interaction/gentrix-desktop-interaction-gents-composer-integration.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/interaction/gentrix-desktop-interaction-gents-composer-integration.html) — Two Gents composers inside five workspace hosts, 15 measured presenters, 19 platform profiles and a local overnight log viewer.
- [Motion and input effects](artifacts/gentrix/desktop/interaction/gentrix-desktop-interaction-motion-and-input.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/interaction/gentrix-desktop-interaction-motion-and-input.html) · [Try the motion desk](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/interaction/gentrix-desktop-interaction-motion-and-input.html#studio) — Reversible parking, cursor shadows, permanent endings and Space entry. Compare 15 native editors, screen-reader output, GPU surface transfer and sustained mixed work.
- [Live composition and frame deadlines](artifacts/gentrix/desktop/interaction/gentrix-desktop-interaction-live-composition-deadlines.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/interaction/gentrix-desktop-interaction-live-composition-deadlines.html) · [Try Prism](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/interaction/gentrix-desktop-interaction-live-composition-deadlines.html#prism) · [Compare deadlines](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/interaction/gentrix-desktop-interaction-live-composition-deadlines.html#explore) — 15 desktop hosts, programmable effects, typing during split changes, two live guests, renderer recovery and Linux display routes.
- [Display scaling and accessibility](artifacts/gentrix/desktop/interaction/gentrix-desktop-interaction-display-scaling-and-accessibility.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/interaction/gentrix-desktop-interaction-display-scaling-and-accessibility.html) — Compare 15 clients at fractional scales, inspect real title crops and interrupt a zoom while testing focus events and GPU preview sharing.

### [Gentrix · Desktop recovery](artifacts/gentrix/desktop/recovery/)

- [Workspace endurance](artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-workspace-endurance.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-workspace-endurance.html) — Scrub individual memory and response samples, inspect failed interactions and compare immediate key delivery with a post-focus frame.

- [Session engineering](artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-session-engineering.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-session-engineering.html) — Start the Rust keeper, inspect a virtual power cut, compare terminal engines and restore 14,796 records in SQLite and DefraDB.rs.

- [Interruptions and undo](artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-interruptions-and-undo.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-interruptions-and-undo.html) · [Undo a park in flight](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-interruptions-and-undo.html#motion) · [Compare all 15 clients](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-interruptions-and-undo.html#compare) — Replay a gesture across two panes, follow a shortcut between real windows and recover a guest, GPU reader, terminal history or pending review.

- [Runtime replacement and storage recovery](artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-runtime-and-storage.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-runtime-and-storage.html) — Rust keeper replacement, SQLite and DefraDB.rs crash recovery, GPUI qualification and Qt input adaptations.
- [Workspace transfers and interrupted connections](artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-workspace-transfers.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-workspace-transfers.html) — Replay exact selections, compare 30 two-window workspaces and follow a verified transfer after a broken connection. Includes five clients, an offline Bay Process Draft and raw events.
- [Failure trials under load](artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-failure-trials-under-load.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-failure-trials-under-load.html) — Replay display loss and compare terminal input, screen readers, browser crashes, Bay transfers and repeated load across all five clients.
- [Workspace continuity and crash replay](artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-workspace-continuity.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-workspace-continuity.html) · [Compare 15 hosts](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-workspace-continuity.html#compare) · [Replay a Gents crash](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-workspace-continuity.html#checkpoint) — Follow a key through screen-reader review, resizing, guest updates, display changes and parking.
- [Workspace handoffs and late input](artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-workspace-handoffs.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-workspace-handoffs.html) · [Replay a late key](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-workspace-handoffs.html#handoff) · [Compare 15 clients](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-workspace-handoffs.html#compare) — Inspect a frozen switch, interrupted draft saves, accessible editing, remote review, guest updates and terminal recovery.
- [Input and draft resilience](artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-input-and-draft-resilience.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-input-and-draft-resilience.html) · [Replay a moving split](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-input-and-draft-resilience.html#hit) · [Compare 15 clients](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop/recovery/gentrix-desktop-recovery-input-and-draft-resilience.html#compare) — Follow a click, composition, GPU snapshot, parked draft and delivery receipt through a failure. Includes the first interruption in the long-running monitor.

### [Verification · Rust](artifacts/verification/rust/)

- [Ephyra and Specular structure map](artifacts/verification/rust/verification-rust-ephyra-specular-structure-map.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/verification/rust/verification-rust-ephyra-specular-structure-map.html) — Trace a property through generated tests, fuzzing, TLA+ model checking and Lean proofs to a finding.

### Publishing a new artifact

- Put each page in `artifacts/<project>/<topic>/`. Add a subtopic for a larger collection, such as `gentrix/desktop/recovery/`. Name the file after the project, topic and subject, and use the same terms in the browser title and the page itself. Link to one copy rather than duplicating a guide. Keep Bay guides here, not in the Bay code repository.
- Inline CSS, JavaScript and SVG. Embed raster images, animations, stills, fonts and local data as needed using `data:` URLs or inline data. Include `srcset`, print and reduced-motion alternatives, and anything selected by a play/pause control. Reuse embedded content instead of loading a filename on click.
- No companion assets, CDN, network request or local server may be required to display or use the page. Keep reusable originals in the source project. Ordinary links to other pages and citations are fine.
- Before publishing, open each HTML file alone in an empty folder with networking disabled. Check images, interactive controls, pause/resume, reduced motion and the browser console.

## Experiments

**[Bay sandbox experiments](experiments/bay/README.md)**  
Ten trials comparing isolation, session continuity and recovery for coding agents, with measured results, rerun procedures and links to the separate Bay and Session Map projects.
