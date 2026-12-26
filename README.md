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

Each artifact is a **single offline HTML file**. Download just the page you want and open it in a browser. Links to other guides and references are optional.

**[Gentrix · desktop engineering](artifacts/gentrix/)** — compare real desktop clients, independent Rust terminal owners and local storage. Each report includes its own screenshots and measurements.

- [Desktop interruptions](artifacts/gentrix/desktop-assurance.html) · [Undo a park in flight](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop-assurance.html#motion) · [Compare all 15 clients](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop-assurance.html#compare) — replay a gesture across two panes, follow a shortcut between real windows and recover a guest, GPU reader, terminal history or pending review.
- [Desktop resilience](artifacts/gentrix/desktop-resilience.html) · [Replay a moving split](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop-resilience.html#hit) · [Compare 15 clients](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop-resilience.html#compare) — follow a click, composition, GPU snapshot, parked draft and delivery receipt through a failure. Includes the first interruption in the long-running monitor.
- [Workspace handoffs](artifacts/gentrix/desktop-proof.html) · [Replay a late key](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop-proof.html#handoff) · [Compare 15 clients](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop-proof.html#compare) — inspect a frozen switch, interrupted draft saves, accessible editing, remote review, guest updates and terminal recovery.
- [Workspace continuity](artifacts/gentrix/desktop-continuity.html) · [Compare 15 hosts](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop-continuity.html#compare) · [Replay a Gents crash](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop-continuity.html#checkpoint) — follow a key through screen-reader review, resizing, guest updates, display changes and parking.
- [Live composition](artifacts/gentrix/desktop-composition.html) · [Try Prism](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop-composition.html#prism) · [Compare deadlines](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop-composition.html#explore) — 15 desktop hosts, programmable effects, typing during split changes, two live guests, renderer recovery and Linux display routes.
- [Motion and interaction](artifacts/gentrix/desktop-effects.html) · [Try the motion desk](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop-effects.html#studio) — reversible parking, cursor shadows, permanent endings and Space entry. Compare 15 native editors, screen-reader output, GPU surface transfer and sustained mixed work.
- [One desk, fifteen hosts](artifacts/gentrix/desktop-matrix.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop-matrix.html) — 45 workspace captures, Gents and Pi Roam bridge experiments, concurrent terminals, crash recovery and platform evidence.
- [Beyond the shell](artifacts/gentrix/desktop-wide.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop-wide.html) — two Gents composers inside five workspace hosts, 15 measured presenters, 19 platform profiles and a local overnight log viewer.

- [Under load](artifacts/gentrix/desktop-fieldwork.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop-fieldwork.html) — replay display loss and compare terminal input, screen readers, browser crashes, Bay transfers and repeated load across all five clients.

- [What survives?](artifacts/gentrix/desktop-workflows.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop-workflows.html) — replay exact selections, compare 30 two-window workspaces and follow a verified transfer after a broken connection. Includes five clients, an offline Bay Process Draft and raw events.
- [Beyond the terminal](artifacts/gentrix/desktop-panes.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop-panes.html) — Rex design notes, a hands-on selection race and a 150,000-row viewer replacement trial across Electron, GPUI, GTK 4, Qt Quick and Rune. No toolkit selected.
- [Runtime and desktop experiments](artifacts/gentrix/desktop-next.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop-next.html) — Rust keeper replacement, SQLite and DefraDB.rs crash recovery, GPUI qualification and Qt input adaptations.
- [Desktop field trials](artifacts/gentrix/desktop-qualification.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop-qualification.html) — native Wayland scale changes, Orca and Pinyin, browser controls, offline upgrades and six interactive pressure traces for Qt, Electron and Rune.
- [Browser boundaries](artifacts/gentrix/desktop-boundaries.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop-boundaries.html) — replay 252 drags and compare what moves, when the pages repaint, and which accessible fields survive a renderer failure.
- [Three working prototypes](artifacts/gentrix/desktop-prototypes.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop-prototypes.html) — compare Qt Quick, Electron and Rune at the same step. Replay a divider drag and see which drafts survive.
- [Desktop decision brief](artifacts/gentrix/desktop-brief.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop-brief.html) — the original shortlist and trade-offs.
- [Desktop lab](artifacts/gentrix/desktop-lab.html) · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/gentrix/desktop-lab.html) — the underlying browser, terminal, accessibility, workspace and recovery experiments.

**[Bay collection](artifacts/bay/)** · [Walkthrough](artifacts/bay/index.html) · [Searchable specification](artifacts/bay/specification.html) · [Programmable Bay](artifacts/bay/stack.html)

This is the canonical home of the Bay HTML guides. Start with the walkthrough, then try [dynamic barriers](artifacts/bay/bay-dynamic-barriers.html), [WebAssembly tasks](artifacts/bay/bay-wasm.html) or [the portability lab](artifacts/bay/bay-portability-lab.html). For implementation and measured support, see the [Bay technical documentation](https://github.com/sourcenetwork/bay/tree/main/docs).

Earlier designs: [product guide](artifacts/bay/product.html) · [barrier comparison](artifacts/bay/barriers.html) · [preference review](artifacts/bay/review.html) · [engineering review](artifacts/bay/engineering-review.html). The review forms preserve earlier decisions, not open questionnaires.

**[Bay: private workspaces for coding agents](artifacts/bay-private-workspaces-for-coding-agents.html)** · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/bay-private-workspaces-for-coding-agents.html)  
An illustrated product specification told through a working day, with interactive barrier changes, DefraDB sharing, terminal examples and the experiments behind the choices.

Three companion field guides: [Dynamic barriers](https://raw.githack.com/shahzadlone/notes/main/artifacts/bay-dynamic-barriers.html) · [WebAssembly tasks](https://raw.githack.com/shahzadlone/notes/main/artifacts/bay-wasm.html) · [The portability lab](https://raw.githack.com/shahzadlone/notes/main/artifacts/bay-portability-lab.html). Explore a route, narrow one tool’s permissions, then see what actually survived each experiment.

**[Verification Structure Map](artifacts/verification-structure-map.html)** · [Read in a browser](https://raw.githack.com/shahzadlone/notes/main/artifacts/verification-structure-map.html)  
An interactive map of where Ephyra and Specular fit alongside fuzzing and Lean proofs, and how to trace a property from its definition to a finding.

### Publishing a new artifact

- Put related pages in `artifacts/<project>/`. Publish Bay guides only in `artifacts/bay/`, not in the Bay code repository. Keep existing shared Notes HTML paths working. Each page must stand on its own, even if it belongs to a series.
- Inline CSS, JavaScript and SVG. Embed raster images, animations, stills, fonts and local data as needed using `data:` URLs or inline data. Include `srcset`, print and reduced-motion alternatives, and anything selected by a play/pause control. Reuse embedded content instead of loading a filename on click.
- No companion assets, CDN, network request or local server may be required to display or use the page. Keep reusable originals in the source project. Ordinary links to other pages and citations are fine.
- Before publishing, open each HTML file alone in an empty folder with networking disabled. Check images, interactive controls, pause/resume, reduced motion and the browser console.

## Experiments

**[Bay sandbox experiments](experiments/bay/README.md)**  
Ten trials comparing isolation, session continuity and recovery for coding agents, with measured results, rerun procedures and links to the separate Bay and Session Map projects.
