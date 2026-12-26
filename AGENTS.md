# Tending the notebook

- Keep the owner’s voice and uncertainty intact. Distinguish what was tried from what is still an idea.
- Save standalone Markdown notes in `notes/`. Put each HTML artifact in `artifacts/<project>/<topic>/`, with further topic folders when useful. Use lowercase, hyphenated names. Start each filename with the project and topic, then describe the subject. Match the HTML title and visible page label to the filename.
- Keep a single self-contained HTML file per artifact, not copies at the root. Embed styles, scripts, SVG, fonts, data, animations, stills and alternate media. Only optional navigation and citations may point elsewhere. Check the file alone offline, including motion controls and reduced motion.
- Keep each experiment and its supporting files together in `experiments/`. Reserve root `assets/` for README artwork.
- Add a relative link and a one-line description under **Notebook**, **Artifacts**, or **Experiments** in `README.md`. For HTML artifacts, include a **Read in a browser** link using the existing RawGitHack format. Link to the entry rather than duplicating it.
- Treat every entry as publishable: use placeholders for credentials and redact private identifiers in examples, screenshots, and logs. Never store a generated token.
