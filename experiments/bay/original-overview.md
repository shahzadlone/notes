# Session Map and Bay: original project brief

Historical proposal. For current commands, see the [Bay](https://github.com/shahzadlone/bay) and [Session Map](https://github.com/shahzadlone/session-map) repositories.

Design notes, not released tools. The goal is to select any of ~50 saved projects from one terminal, give an agent full freedom **inside that project**, and be able to lose a machine without losing the work. Fifty entries are not fifty running machines. No paid sandbox service or cloud account is required by the design; inference is a separate choice.

**Session Map** is the navigator. Run it anywhere: browse a keyboard-navigable virtual tree, fold groups, search, see what is running or needs input, and select the exact session. It must work even with no Bay installation and no host repo tree. **Bay** is one launch target: a local VM with its own kernel, private clone, project home, and operator-approved grants. **Herdr** can remain the terminal front end. None of these identifiers is interchangeable: a map entry, a repo URL, a guest disk, a live terminal, and an agent conversation each have a separate lifetime.

- [Session Map contract and recovery workflow](https://github.com/shahzadlone/session-map/blob/main/docs/design/original-contract.md)
- [Implementation plan: personalized Bay on microsandbox + standalone Session Map](https://github.com/shahzadlone/bay/blob/main/docs/design/bay-build-plan.md) — bring Vim, omp/pi and selected skills without sharing your home; pin or refresh profiles, preserve overrides, and verify restore. Includes [Opus's independent design](https://github.com/shahzadlone/bay/blob/main/docs/design/opus-profile-design.md).
- [Bay entrypoints, configuration catalogue, network, credentials, workers, and research trail](https://github.com/shahzadlone/bay/blob/main/docs/design/bay-controls.md) — the original folder-first design; registering a folder is now optional.
- [Comparative research and ranked alternatives](research/comparison.md)
- [Feasibility experiments and release gates](feasibility-plan.md) — proposed, not executed. “Workstation” there means one saved project environment.
- [Hands-on benchmark protocol](SKILL.md), [host baseline procedure](1/PROCEDURE.md), and [hypothetical Bay operator workflow](BAY-WORKFLOW.md). Measured cohorts must distinguish distinct live projects from merely accepted launch commands, and restored working directories from transcript IDs.
- [Hands-on results for all ten trial slots](RESULTS.md), [ranked recommendation and independent Opus review](DECISION.md), and [how to move one project safely](ADOPTION.md). A guarded or partial attempt is explicitly distinguished from a full 25-agent pass.

Keep accepted requirements and unresolved product choices separate from upstream observations. Record constraints and links when changing a recommendation; place prototypes, benchmarks, and restore results in their own evidence section only after running them. This folder is intended to hold shareable design material, **not** live project maps, private repo URLs, machine inventories, credentials, guest images, or transcripts.