# Plan (Macross 30 PS3) - same milestones as Megazone 23 PS3 and the earlier projects

| # | Milestone | State |
|---|---|---|
| 0 | A good disc image (Redump match) | decrypted copy, hashed; Redump check waits for the disc key (site unreachable 2026-12-12) |
| 1 | Tools set up: RPCS3 private copy + firmware, EBOOT decrypted + Ghidra, archive tools | RPCS3 copied; PIDX0 extractor (tools/pidx.py); EBOOT/Ghidra next |
| 2 | First English on screen (proof) | |
| 3 | Test-build builder: packs rebuilt (in place where possible), image rebuilt | |
| 4 | Text and picture words: title screen + "Translation by shadwolf-labs", menus, story text, pictures | |
| 5 | Speech: movies (anime + SEMI cutscenes), in-game voice: speech recognition, then subtitles | |
| 6 | Check every screen in RPCS3 | |
| 7 | User reviews (two scenes per viewing), fixes | |
| 8 | Patch v1.0, GitHub release (ask first) | v1.0 published 2026-12-15 (user: "publish as 1.0"); live movie subtitles (DECISIONS 27) |

## Carried over from Megazone 23 PS3 (unless the user says otherwise)
- Work from the decrypted image; release = xdelta patch against the decrypted Redump image.
- Test builds = .iso copies with files rewritten in place (same sectors, no file-system change).
- PS3 menu name (PARAM.SFO) in English.

## Decisions made by the user
1. Repo: github.com/shadwolf-labs/macross30-ps3-en (2026-12-12). Push only when they say so.
2. Movie subtitles: wait until we know which movies have speech and the patch-size numbers (2026-12-12).
3. No earlier English fan translation known to the user (2026-12-12).

## Still open (for the user)
- Names: which English spellings per series (glossary to be built from the official English releases).
- Movie subtitles: Megazone burned them into the movies (re-encode). Here ~10 GB of movies (30 SEMI cutscenes +
  24 anime movies) carry speech: burning in all of them would give a very large patch. Alternative: subtitles
  drawn live by the game (needs a program change, re-signed EBOOT; CFW/HEN accept that). To decide once we know
  how the cutscenes are built (SEMI*.PAM may be voiced cutscenes whose text the game already shows - check).
