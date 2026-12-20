# AGENTS.md

Standing rules for agents working in this repo (Star Wand Cursors & Windows Switcher).

## Lean Ops — Lean Execution & Low-Usage Rules
1. **Be concise.** Keep prompts, plans, and reports short and to the point.
2. **Script-first.** Reuse saved scripts for repeat work instead of redoing it by hand or rewriting the same logic.
3. **Minimal diffs.** Touch only the files needed for the goal; no speculative refactors, formatting churn, or new dependencies.
4. **Targeted reads.** Inspect only relevant files and line ranges; skip full-repo scans and large log dumps.
5. **Verify real artifacts before declaring done.** Regenerate and inspect the actual `.cur`/`.ani`/PNG/GIF output (and check PowerShell syntax) before saying a change works.
6. **Check open PRs before tagging or wrapping up.** Run one `list_pull_requests(state="open")` check and surface every remaining open PR in one short line each.
7. **Never commit secrets** or `.zip` files (zips belong on GitHub Releases).

## Repo Map
- `assets/`: `smooth-preview.gif`, `pixel-preview.gif` (README previews)
- `switcher/`: `Star-Wand-Switcher.ps1`, `Open-Star-Wand-Switcher.bat`, `app-icon.ico`, `cursors/{smooth,pixel}/`
- `generators/`: `generate_cursors.py` (Smooth), `generate_pixel_cursors.py` (Pixel); both write output next to themselves
- `packs/{smooth,pixel}/`: `Install.inf`, `README.txt`, `mac-png/`

## Design constraints
- Same star shape in both styles, **no inner star or face**, and a **darker-yellow** star outline (not dark brown).
- Keep the switcher free of `.vbs` launchers and hidden-PowerShell flags (they trip antivirus heuristics), and keep registry writes on a writable `HKCU` handle.
