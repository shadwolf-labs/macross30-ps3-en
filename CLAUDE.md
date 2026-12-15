# Macross 30 PS3 translation - project guide

English fan translation of the Japanese PS3 game *Macross 30: Ginga o Tsunagu Utagoe* (マクロス30 銀河を繋ぐ歌声,
BLJS-10184, Bandai Namco / ARTDINK 2013, a 16.3 GB BD-50 image), the 30th-anniversary Macross crossover game.
Translation only, not a port: it stays a PS3 game, released as a patch. Done the same way as the finished
projects: `..\Megazone 23 PS3\` (the closest model: first PS3 game, its tools/ps3 are reused here),
`D:\claude\Gatchaman PS2\`, `D:\claude\Harlock PS2\`, `D:\claude\Yamato PS2\Game 4\` (PS2 method),
`..\Cosmowarrior Zero\`, `D:\claude\Macross VFX1\`, `D:\claude\Macross VFX2\`, `D:\claude\Macross Plus PSX\`
(PS1 method; Macross names). Do NOT modify those projects; copy what we need.

## The user
- Not a programmer. Plain English, no jargon unless explained. Short reports; say clearly what you need from them.
- Decisions: give the options, what each means for the game, and a recommendation with reasons.
- When they must do something: one step at a time, wait for them to confirm.
- Never claim something works without proof: check in the emulator (screenshots, recordings, memory checks),
  say how it was checked, and what is confirmed vs assumed.
- Ask before deleting or discarding anything, except: once a new test disc is confirmed good, delete the older
  test builds it replaces. Ask before downloading/installing new programs.

## Ground rules
- Never modify, move or rename the original .iso (in this folder). Every test build is a new copy.
- Only translation-related changes to the game (no gameplay changes, no added features).
- Must work on a real PS3 (the usual CFW/HEN ways of playing a disc image): no emulator-only tricks (no RPCS3
  patch.yml in the release); respect PS3 memory and timing.
- Names: the official English spellings of each Macross series where they exist (the game crosses over all of
  them: Macross, 7, Plus, Zero, Frontier ...; Macross VFX2 rule: the Macross Compendium / usual romanization
  otherwise). One name per thing everywhere, in docs/GLOSSARY.md; ask the user before settling an unclear one.
- "Translation by shadwolf-labs" on the title screen.
- Subtitle all voiced speech (cutscenes, in-game voice, movies), not song lyrics, no title card for songs.
  If our text overlaps the game's own text, put a black box behind ours rather than moving it. Staff credits
  burned into movies: English on a black box, as in Yamato.
- Whole script in script/M30_script.xlsx (Japanese, English, where it's used) - not in git (holds game text).
- Git: NOT used until the translation is finished (as the newest projects); then init, commit and push as user
  shadwolf-labs, email 344594856+shadwolf-labs@users.noreply.github.com. Disc files and anything extracted from
  them (work/, captures/, test builds, states) stay out of git.
- Release: patch (format: docs/PLAN.md; Megazone used xdelta against the decrypted image), public repo
  github.com/shadwolf-labs/macross30-ps3-en, README with title-screen screenshots, v1.0 - only when the user says
  the game is done.
- Reviews: at most two scenes at a time; a whole group's pending changes reviewed together; jumps or save states
  (test builds only) for each scene; cutscenes first, then gameplay; log feedback in REVIEW_LOG.md.
- Emulator automation stays invisible (hidden desktop "macross30_capture", RPCS3's own F12 screenshots, never
  take focus) and uses only our private RPCS3 copy in captures\rpcs3. Never touch the user's own emulators or
  other projects' copies.
- Speech recognition: one Whisper job at a time, never several in parallel.

## Every task
- At the end of every task, update docs/progress.md (finished, learned, didn't work, next step) without being asked.
- Working unattended: don't stop to ask. Take the option most consistent with docs/PLAN.md and the user's
  decisions (the earlier projects' carry over unless they say otherwise), log it in docs/DECISIONS.md with how
  to reverse it, note anything only the user can decide in docs/progress.md, and move on.

## Folder layout
- `NOTES.md` - technical findings (formats, addresses, how things work). Read first.
- `docs/PLAN.md` milestones + open decisions; `docs/GLOSSARY.md`; `docs/progress.md`; `docs/DECISIONS.md`;
  `REVIEW_LOG.md`.
- `tools/` our tools (Python 3). `tools/ps3/` game-independent PS3 tools (copied from Megazone 23 PS3; improve
  them here, keep them game-independent); game-specific tools beside it (`tools/pidx.py` the PIDX0 packs).
  `tools/run.py`, `tools/capture/` invisible RPCS3 runs; `tools/asr.py` Whisper; `tools/vcdiff.py` patches.
- Not in git: `work/` (disc files, extracted packs, scans), `captures/` (RPCS3 copy, screenshots, states),
  `out/` (Ghidra), `dl/`, test builds.
- Run Python as `python -X utf8 -I tools/X.py`; tools that use Pillow/numpy/openpyxl run without -I.
