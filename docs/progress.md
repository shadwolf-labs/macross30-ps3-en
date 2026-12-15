# Progress (Macross 30 PS3)

## 2026-12-12 - project set up, first look at the disc
**Finished**
- Read the earlier projects' guides (Megazone 23 PS3 in full; Macross VFX2, Macross Plus, Tatsunoko Fight);
  CLAUDE.md, NOTES.md, docs/ and REVIEW_LOG.md written the same way.
- Reused Megazone's PS3 tools (tools/ps3 etc.) and a private copy of its RPCS3 (firmware included).
- Disc surveyed (work/disc_list.txt): already decrypted; 16.3 GB, of which ~10 GB movies (24 anime movies,
  30 "SEMI" cutscene movies), 5.9 GB data packs, 158 music tracks.
- Proof: the original disc boots in our RPCS3 copy (captures/boot: title logo, opening movie).
- Data packs ("PIDX0") understood enough to extract: tools/pidx.py; the 304 Lua game scripts extracted
  (work/lua). Story text is in separate text tables referenced by ID (R_ScenarioText...).

**Didn't work**
- redump.org refused connections (from here and the web helper): Redump check postponed.

**Next**
- Extract all packs, find the text tables (R_ScenarioText...), font and text drawing; picture survey.
- Decrypt EBOOT.BIN (rpcs3 --decrypt), Ghidra project (reuse Megazone's Ghidra copy + PS3 add-on setup).
- Movies: what the SEMI*.PAM are (cutscenes with speech?), whether the game shows any text over them.
- Redump check once the site answers (or the user gives the disc key).

**Only the user can decide**: docs/PLAN.md "Still open".

## 2026-12-12 (2) - text found, movies sorted
**Finished**
- User: repo macross30-ps3-en; movie-subtitle method decided later, with numbers; no earlier translation known.
- Text tables found and extracted: data/gop/gop_*.gop in DATA.DAT (UTF-8, keyed by ID). ~290,000 Japanese
  characters, three times Megazone 23: story 143k, battle radio 69k, items 24k, dictionary 15k, quests 26k.
- tools/pidx.py reads the second compression ("segs") too.
- Movie list with titles: 22 story movies (~3.5 GB), 30 bonus "Macross Seminar" lectures (~6.3 GB),
  PSP-game openings and the opening (songs).

**For the user (later, with numbers)**: the Seminar lectures are most of the movie size; they are bonus
material, so the patch-size question is mostly about them.

**Next**
- GOP table reader/writer (records, string table), then first English on screen (one story line), proof in RPCS3.
- Font: what the game draws text with (font file in a pack, or system font) and whether it has Latin letters.
- EBOOT decrypt + Ghidra; FILESET packs layout; pictures with Japanese (menus: data/menu/*text*.dds).

## 2026-12-12 (3) - first English in the game (user away: working unattended)
**Finished**
- tools/gop.py (text tables: read, rebuild; all 109 byte-identical), pidx.pack_segs (identical recompression),
  tools/build.py (test discs: translated tables back into DATA.DAT, both index copies, bundles; room made by
  sharing duplicate files), tools/verify.py (reads every file back through the new index).
- **Proof**: captures/t1 and captures/t2: English subtitles in the first story scene ("What the hell is going
  on!?" ...), all test characters drawn correctly by the game's font; t2 also proves a moved table is read.
- tools/run.py: attach to a running emulator, "until" steps (wait for known screens), deletes the game's
  hard-disk install before each boot; work/route_prologue.txt reaches the first story scene by itself.
- Font found and measured (BFNT table): line width limit for our own word wrap.

**Learned / didn't work**
- The game installs its data to the PS3 hard disk on first boot and then ignores the disc: my first tests
  showed Japanese until the install was deleted. Players must delete the game data before using the patch.
- The game wraps letter by letter (words split): we insert line breaks ourselves.
- Only bundle copy changed = no effect (the game reads named files); the font exists only in a bundle.

## 2026-12-12 (4) - names, translation started, title credit (unattended)
**Finished**
- Glossary (docs/GLOSSARY.md) from a research pass (work/glossary_research.md): official guidebook / English
  releases / Compendium. The game's own loading pictures print "YF-30 CHRONOS /R.S. CUSTOM", so the hero is
  "Rion" for now (DECISIONS 7).
- Tools: scriptx.py (Japanese script out of the tables), textfit.py (word wrap with the game font's widths,
  length/character/format-code checks), trjobs.py (translation jobs + status), pics.py (pictures),
  build.py now also swaps whole files (pictures), fills repeated lines, sets the PS3 menu name.
- Translation: story parts 1-5 of 10 done and checked (2,320 lines); parts 6-10 running.
- **Proof (captures/t4)**: title screen shows the English copyright and "Translation by shadwolf-labs";
  story lines in the first battle are English. EASY + SELECT = auto battle (used to play missions unattended).
- Test discs: t3 deleted (replaced by t4).

**Learned / didn't work**
- The font has ○ △ × □, ♪, arrows, α β γ, but no accented letters and no long dash (checker enforces it).
- Battle radio lines (gop_battletext) did not appear in the first mission (t3); where they show is still unknown.
- Helper translators running together must use separate scratch folders (one early collision, nothing lost).

**For the user (when back)**
- Hero's name: "Rion" (what the game's own English prints) or "Rion" (guidebook/fans)? Other names marked (?)
  in docs/GLOSSARY.md: Guinness Mordler, May Leeron, Vrlitwhai (City) vs Britai, Morricone Hill, Ragba,
  Golden Talon, Fold Evil, Yuruva Aga.

**Next**
- Battle radio (5 jobs), items, dictionary, quests, system/menu text; then a full-text test build and a longer
  auto-played run; pictures with Japanese (HUD panel, "戦闘区域外", loading-screen name cards, menus).

## 2026-12-12 (5) - all game text translated (unattended)
**Finished**
- Every text table has English: 18,333 lines (story 4,640 unique, battle radio 5,901, items 1,261, quest board 520,
  quests 422, menus/system 578, encyclopedia 193), by helper translators following the brief and glossary;
  every job passes tools/textfit.py checkjob. Consistency sweep done (names, Ozma = Major, wingman 隊長 = Leader,
  Todo's Notes, Queadluun-Rhea, Super Dimension Cinderella). Mina's unfinished confession kept unfinished.
- script/M30_script.xlsx (tools/xlsx.py): Japanese / English / speaker / notes for every line.
- t5 (captures/t5): the full first mission in English, line breaks between words.
- Subtitle width narrowed to 520 units (581 px) after t5 showed long lines running under the ammo panel during
  battle; 21 story lines tightened to stay within 3 lines.
- Builder fix: tables with several ID columns (quest board, towns) were skipped; now built (t6: 12 tables).
- Test discs: t6 = all text + title credit.

**Learned / didn't work**
- Race prize labels in the game's data sometimes differ from the item given (e.g. "Radar III" gives "Radar"):
  translated as shown (translation only).
- Japanese left in the tables is only the developers' own column notes and the unused movie comments.

**For the user (when back)**
- Unconfirmed names (marked (?) in GLOSSARY): Rion/Rion, Guinness Mordler, May Leeron, Vrlitwhai City, Lactens,
  Laramis system, Zentran words mizone/esekesta. Quest board: "left-hand island" (左手島) and "Iron Man" (鉄人)
  need a look in the game. The movie title "Tomorrow, Too, We Sing for Someone" may be an official song title.

**Next**
- Check t6 in the emulator (field, menus, hangar); pictures with Japanese (inventory helper running);
  movies (speech recognition for the 22 story movies).

## 2026-12-12 (6) - program text, pictures (unattended)
**Finished**
- t6 checked in the emulator (captures/t6): talk scenes in English, line breaks fine, button guide English.
  Speaker name plates still Japanese: they live in the game program (EBOOT.BIN), not in the data tables.
- Program decrypted (work/eboot/EBOOT.elf); tools/ebootx.py lists its 1,510 Japanese strings (names, mecha and
  weapon names, music-room credits, gallery profiles, prompts, debug strings). Translated by 3 helpers
  (eboot_01..03; textfit checkjob checks each fits its original byte space). build.py writes them in place.
- 22 pictures drawn in English (tools/pics.py -> work/replace): title subtitle "Voices across the Galaxy",
  difficulty/controls/options screens, battle banners, HUD menu words, place-name banners, mission dialog.
- Place-name rename pairs (DECISIONS 11): Pharos->Faros, Mythos->Misos, Phobos->Fovos, Orcos->Orkos,
  Kanonas->Kanonos, Volund->Volundr, Heidrun->Heithrun, Alfr->Alv, Fafnir->Fevnir, Yuria Archipelago->Julia
  Islands, Yuria->Julia, Alfodr->Alfothr, Bolverk->Bolverkr, Herblindi->Helblindi, Gagnrad->Gagnrathr,
  Jalkr->Ialc, Morricone Hill->Moriconehill, Ragba->Raghbar, Urd->Urthr, Verdandi->Verthandi.

**Learned**
- Space limits forced a few short forms in the program: "Hikaru" name plate, "Super Cinderella", "Encyclopedia".
- 99 scene-specific speaker names (AddPilotAlias, e.g. "Zentradi woman?") are in the Lua scripts: still to do.

**For the user (when back)**
- A changed program must be fake-signed to run on a real PS3: download a standard signing tool (scetool /
  make_fself) or write our own (emulator-tested only). Needs their OK for a download.
- Unsure names: "Orleans" (Sheryl outfit), "Queadluun Kirka" (track title).

## 2026-12-12 (7) - program signed, scripts, scene bundles, DATA2 pictures (unattended)
**Finished (checked in the emulator)**
- t8: changed program boots (our fake-signer tools/ps3/fself.py); speaker name plates English ("Rion Sakaki",
  "Aisha Blanchette"); difficulty, controls and options pictures English; "Skip the movie? YES/NO".
- t10: scene speaker aliases English ("Zentradi Woman?"); in-battle controls panel English. The game reads scripts,
  battle radio and HUD pictures from per-scene bundles in FILESET0-2 (not LUA.DAT): the builder now rewrites every
  copy (LUA.DAT, FILESET bundles, DATA2.DAT named copies, DATA.DAT bundles).
- Pictures from DATA2.DAT (missed by the first inventory): in-battle controls panel, hangar/Custom Sound button
  guides, race clear time, staff-credit sheets (names romanized: list in work/pics/inventory.md), tutorial captions.
- Movies: soundtracks are ATRAC3plus (tools/ps3/pamf_at3p.py -> OMA -> WAV with Whisper's ffmpeg); 31 story/field
  movies = 28 minutes; speech recognition running (large-v3).
- Test discs: only t10 kept (older ones deleted after t10 was confirmed; disk had filled up).

**Learned / didn't work**
- RPCS3 refuses a plain ELF as EBOOT.BIN (thinks the disc is encrypted): the program must be a SELF.
- One FILESET0 bundle (a HUD picture set) is 31 KB too big with our pictures and is left Japanese for now; the
  same pictures exist in DATA.DAT bundles and DATA2, so it may not be the copy shown. To check: in-battle pause menu.
- Short forms forced by space: "Berserk Sr./Jr.", "Fugitive Bounty", "Berserker Bounty".

**For the user (when back)**
- Fake-signing: our own signer works in RPCS3; real-PS3 check (or a standard tool like scetool) still open.
- Staff-credit name readings the picture helper was unsure of (work/pics/inventory.md, DATA2 section).
- Movie numbers (for the waiting decision on movie subtitles): 27 story movies with speech = 3.1 GB, 22.5 minutes;
  ~78% of their running time has dialogue. Burning subtitles in (Megazone's way; these movies are MPEG-2, so
  tools/ps3/pamf_burn.py needs an MPEG-2 mode) gives a patch of ~2.4-3.1 GB at the original quality, or ~0.9-1.4 GB
  re-encoded at a lower bitrate (5-8 Mbit/s instead of ~17). The 30 bonus "Seminar" lectures (6.3 GB) would add
  much more. Speech recognition done (250 lines, 15 phantom lines dropped); translation running (script/en/movies.json).

## 2026-12-12 (8) - all pictures, movie subtitles translated (unattended)
**Finished**
- t12 (confirmed in the emulator): in-battle pause menu fully English ("SYSTEM" heading, Retry battle/mission,
  Options, Back to Title); controls panel, banners, speaker names English. The FILESET0 HUD bundle now fits: pics.py
  rounds the colours of the pixels we draw to steps of 8 (invisible, compresses much better).
- All pictures from the inventory drawn: hangar (11), 73 place-name plates (+ Gefion HANGAR/BRIDGE), battle banners
  ope60_title (BATTLE START ... MISSION FAILED, from the .ark layouts: NOTES "ope60_title / ark layouts"),
  counters, gallery, viewer, piracy notice, weapon icons, race START. Wording choices: DECISIONS 13.
- Movie subtitles translated (script/en/movies.json, 221 lines; songs/noise empty; 48 recognition fixes); .ass files
  in work/movies/subs (tools/movie_ass.py, Megazone's style); preview frame work/movies/preview/041_4s.png.
- script/M30_script.xlsx: 20,129 lines incl. program text, Lua names, movies.
- Builder fixes: slots with non-unique records skipped; replaced files never used as free space.
- Note: t10/t11 were deleted before t12 was confirmed (rule slip; they can be rebuilt any time).

**Open / next**
- Movies: MPEG-2 burn tool being written (helper; prototype 041); needs the user's choice of patch size.
- Seminar lectures (113 minutes): speech recognition running; translation next (subtitles depend on the same choice).
- Movie 210 lines 09 and 14 unclear (need a human listen).
- Movie burn-in PROVEN in the emulator (t13 = t12 + subtitled 041 full quality; t13b = 041 at 6 Mbit/s): both play,
  subtitles appear in sync (captures/t13, captures/t13b). tools/ps3/pamf_mux.py / pamf_burn.py now do MPEG-2 PAMF
  (selftest: all 31 movies rebuild byte-identical). Measured on 041: full quality needs ~9.5 Mbit/s (PSNR 51 dB),
  6 Mbit/s gives PSNR 49.5 dB (both visually identical to the original). Patch estimate for the 24 story movies with
  dialogue: ~2.1 GB at full quality, ~1.0 GB at 6 Mbit/s. (Real PS3 playback not checked; padding/quantiser notes
  in NOTES.md "PAMF with MPEG-2 video".)
- Unclear movie lines: multi-model Whisper check queued (large-v3, large-v3-turbo, medium, large-v2, each with and
  without VAD; one at a time after the Seminar job), clips in work/movies/multi/clips.

## (9) 2026-12-12 - multi-model ASR, Seminar lectures, quest / chapter cards
- Finished: unclear movie lines re-run with 4 Whisper models x VAD on/off, one at a time (work/movies/multi):
  6 lines fixed (020_21 Siegfried 1, 101_05 / 220_10 "Listen to my song!", 203_35, 210_09, 210_11), 210_14 left
  empty (a shout). Seminar lectures (30 files, 920 lines) translated (script/en/seminar_1/2.json, sheet "seminar"),
  57 doubtful lines re-checked the same way (work/movies/multi_sem): 51 settled, 5 still uncertain (in _notes).
  movie_ass.py makes .ass for the 24 movies + 30 lectures. Spreadsheet: 21049/21049 lines in English.
- Movie burn-in proven in the emulator (t13 / t13b, movie 041). Patch-size choice still open (see above).
- Learned: the quest start card's title and the chapter cards are PICTURES in data/script/fesrat_m (NOTES
  "fesrat_m"). Drawn in English (pics.py block 10: 39 quest titles, 9 chapter titles, 9 "Chapter N" labels, fesrat_m
  copies of the place plates); DECISIONS 14. Skill cut-in pictures have no text.
- Test disc t14 (= t12 + these pictures) built, verify.py OK (217 changed files, all bundles fit). Its emulator run was
  STOPPED BY CLAUDE CODE because the PC ran low on memory (not a game problem) - it reached the first talk scene only;
  the new cards are NOT yet seen in the game. Not restarted (needs the user's OK).
- Next: when the user agrees, run t14 with work/route_far.txt to see the chapter / quest cards; then delete t12 / t13 /
  t13b if good. Seminar videos are 640x368: test pamf_burn on one before burning all.
- User decisions waiting: movie quality (full ~2.1 GB patch vs 6 Mbit/s ~1.0 GB, recommended); restart of the t14 run.
- t14 run repeated (user said continue): the quest card shows "The Zentradi Girl" over QUEST START (captures/t14
  c060) - CONFIRMED. The chapter card fell between screenshots (not yet seen).
- User decision: movie subtitles at FULL quality (DECISIONS 15). tools/movies.py burns every movie with a .ass (24
  story + 30 Seminar) into work/movies/burn (same size as the originals); build.py writes them over the originals
  (NO_MOVIES=1 skips). SEMI6_1 test burn checked (frame at 1:25: subtitle readable at 640x368). Full burn running.
- Movie burn: 50 of 54 done (all 24 story movies, SEMI1_1..SEMI6_1). STOPPED BY CLAUDE CODE (PC low on memory; a
  python job of another project - the Yamato patch apply, 4.7 GB - was running at the same time; not touched).
  Left: SEMI6_2..SEMI6_5 - rerun `python -X utf8 -I tools/movies.py` (skips finished ones) when the user agrees.
- All 54 movies burned (full quality). Test disc t15 (= t14 + subtitled movies): verify OK. First emulator run went
  black after movie 041 - RPCS3's movie player failed to start (sys_cond_signal_to EPERM in libsail, before reading
  the next file) while another project's emulator + Whisper were running; rerun: movie 043 plays with English
  subtitles in sync and the game continues into the talk scene (captures/t15 d00-d39). CONFIRMED GOOD.
  -> the libsail failure is an emulator timing fault under load, not our movies (watch for it if it recurs).
- Chapter card still not caught on screen (it falls between screenshots); the picture is in t15.
- Older test builds (t12, t13, t13b, t14) to be deleted now that t15 is confirmed (needs the user's OK in this session).
- Next: review pass with the user (cutscenes first, max two scenes); release tooling (xdelta against the decrypted image).

## (10) Completeness audit of text, audio and pictures (2026-12-12)
- Asked by the user: were any text, sounds or pictures (packed or not) missed? Audit of t15 (tools/audit.py: every
  pack file and bundle member unpacked, UTF-8 / Shift-JIS / UTF-16 scan -> work/audit.tsv).
- TEXT: complete. Leftover Japanese is only developer-internal (gop header metadata, gop_movie planning notes,
  .tbl/.csv/.ini notes) or Lua debug menus / print messages / labels: none of it is shown to players.
- PICTURES: every picture viewed on contact sheets (work/pics/_audit: gfp_0-6, other_0-1, tex_0-17 = 3D textures,
  face icons, loading pictures). MISSED BEFORE and now fixed: 22 loading pictures with the character name in
  Japanese (+ 22 thumbnails) -> tools/lpnames.py, DECISIONS 16, NOTES "Loading pictures". Unused placeholders
  (dummy NPC portraits, "だみー" decals) left alone (the game never uses them). 3D decals are English already.
- Test disc t16 (= t15 + loading pictures): verify OK (261 changed files). Emulator: the prologue route has no
  loading picture (straight into battle), so the new pictures are NOT yet seen in game (files checked only).
  The route's "until" screen checks failed this time (screens were there; fixed waits used) - refs may need redoing.
- AUDIO: 14,269 voice files; all but 611 are tied to a text line. The 611 (23 min, work/voice_notext/wav) are
  mostly generic townsfolk / Zentradi barks (pk_hhf 103, pk_hhm 102, pk_zm1 118), Aisha 92, Mina 45, Grace 40,
  Misa 35, a few others. Whisper on them is queued (waits for the other project's Whisper to end; one at a time).
- Next: read the 611 transcripts, find where those voices play, and propose (user decision) whether they get
  subtitles; see a loading picture and the chapter card in the emulator (needs a later save); keep t15 until t16 is
  seen in game.

## (11) The 611 voice clips without text: transcribed and sorted (2026-12-12)
**Finished**
- Whisper large-v3 on all 611 (work/voice_notext/asr, list work/voice_notext/asr_all.tsv). Matched against every
  game text table (work/voice_notext/asr_match.tsv; scratch script asrmatch.py).
- What they are: 390 battle shouts of generic pilots (hired hunters pk_hhf/hhm, Zentradi pk_zm1, outlaws pk_bm1/3,
  Grace py_gra, Nora ph_nor, pa_sin wingmen); the battle radio table simply has no entries for these speakers
  (286 of the lines have the exact same words under another speaker, so English already exists).
  125 Aisha/Mina/Misa mission-timer calls ("2 minutes left", "5!", "test time is 3 minutes"); 21 Aisha mechanic
  room lines; 28 shop/guild/race clerk lines whose words are already on screen as menu text (translated);
  ~44 tutorial alternate takes (button names for other control types) and a few odd story takes; a handful are
  silent (Whisper invented "thanks for watching").
- The Japanese release shows no text for any of them.

**Open (user decision)**: subtitle them or not; see the report. Blocker either way: we still have not seen where the
battle radio text appears in battle (needs a later save).

## (12) Option C: subtitles for all battle voices (2026-12-13, in progress)
**Finished**
- Found: no battle chatter ever shows text (Lua BattleSpeak caption = debug flag; program-played shouts have no
  caption code at all). So "subtitle everything" = switch captions on in battle + a program patch.
- t17 = t16 + caption switch (DECISIONS 17); builds, verify OK, prologue plays normally (story captions fine).
- English for the 611 drafted (script/en/voice_notext/new_lines.json); 118 Zentradi + 36 story/tutorial clips
  found unused.
**Learned / didn't work**
- The prologue scene can't test battle captions: even ScenarioSpeak("R_BattleText...") shows nothing there
  (battle radio table apparently not loaded in that scene). Test-only builds t17b (TEST_LUA_CODE line swaps).
- run.py: pass the .iso, not the test folder ("Nothing to boot"). With another project's RPCS3 running, the
  title check can miss; the fixed-wait route (work/route_t17.txt) worked.
**Next**: field mission test (work/route_field.txt, Julia Islands) for BattleSpeak captions; then the program patch
for program-played voices; then add the new lines to the battle radio table.

### (13) Field-load crash found and fixed (2026-12-13)
- Finished: t16/t17 crashed launching into the Julia Islands field (out of memory). Cause: one translated program
  word, 隊番号, a hidden column name of the unit-placement table. The 31 names of that table now stay Japanese
  (DECISIONS 18). Ruled out on the way: moved/shared files, program re-signing.
- Confirmed in the emulator: test_t18 (full build, all changes) loads Save Data 40 and launches into the field:
  intro dialogue subtitled, player in control, no memory dump.
- Added: English save-data title. Not yet seen: the shown save was made on t17 and keeps its old title; needs a
  new save on t18.
- Risk to keep in mind: ~77 other translated program words also appear in data tables (mostly menu/place
  names); other areas could break the same way, so playtest other fields/missions.
- Next: verify battle-chatter captions in the field (DECISIONS 17), new save to check the title, then option C
  program-played voices. Old test builds t16/t17 can be deleted once t18 is played further.
- Code scan for more lookup words (2026-12-13; scratchpad strscan/codescan/datascan/flow.py, results in
  work/mod_tests/): the program's text compare is strcmp 0x6d3bb4 (+ length compare 0x6d9200). (a) Every
  data file in every pack was unpacked and searched for each of the 1,510 program words as a whole cell/name:
  155 hits. Only the placement-CSV column names (already kept Japanese) are lookups; the rest are on-screen text
  (CSV display names, gop text translated on both sides), comments, or song names (program keeps their ID
  numbers; Lua uses the numbers). (b) Traced the 258 words the code loads directly into their 539 calls: one
  reaches strcmp and it is a false alarm (pilot record lookup by the English field names DISPNAME/PPID).
  Conclusion: no other translated program word is used as a lookup key. Not covered: lookups by hashed names
  (no sign of any).
- New text gap found: placement CSVs (data/locate/**.csv, 189 files, Shift-JIS) have a display-name column
  (表示名: enemy/ally pilot names like オズマ・リー) still Japanese; check whether the game shows it (lock-on
  labels?) when enemies appear, and translate those cells if so (same names as GLOSSARY).

### (14) Captions for script-played voices (2026-12-13)
- Finished: CapVoice helper (DECISIONS 19): operator mission start/end/fail calls, player mission shouts,
  special-attack/out-of-ammo shouts and 9 story lines over fades now get captions. Confirmed in the emulator
  (test-only t19x swapped two intro lines: both captions shown, field runs). test_t19 = full build, confirmed:
  loads the field, story subtitles, no crash. Deleted t15-t18 (replaced by t19).
- Learned: packed Lua files use CRLF; identical lines must all be replaced (builder handles both now).
  The other project's emulator (Macross DYRL) seems to close ours when it starts: one run lost at 06:26; retry ok.
- Next: program-played voices (launch/attack/dodge shouts, timers, mechanic room, race): native patch plan in
  NOTES "Program internals for captions" - first a test patch to see how a caption triggered by the program
  behaves in battle (prologue auto battle, route_prologue_easy).
- Seen 2026-12-13 (hook test run): Control Type screen diagram labels are cut off at the right edge ("Main Weapon |",
  "Melee S", "pecial Wpn.") - shorten or shrink those labels (picture/text fit), to fix.
- Confirmed in battle (prologue, auto battle, test_t19e = t19 + diagnostic hook): battle radio captions show:
  "Engaging the enemy!" (po_rio_002000, CapVoice battle-start shout, DECISIONS 19) and "Sorry, but you're going
  down." (po_rio_001160, BattleSpeak kill shout, DECISIONS 17), bottom centre like story lines.

### (15) Captions for voices the program plays itself (2026-12-13, DECISIONS 20)
- Finished: program patch tools/caption_patch.py (5 voice call sites -> lookup of the battle radio line ->
  the game's caption function); 453 new battle radio records (tools/gop.py adds records + rebuilds the sorted key
  index); the battle radio table stores identical strings once so it still fits every FILESET bundle (first try
  left 40 bundles out: they would have kept old scripts - caught from the build log).
- Confirmed (test_t20, prologue auto battle): program-played shout po_rio_000100 shows "Not done yet!"; script
  lines, battle radio lines and story lines all still captioned; no memory dump; verify.py OK (5353 files).
- Diagnostics that found the call sites: test hooks showing the voice path as a caption (NOTES "Program
  internals"); TEST_EBOOT_CODE in build.py takes {va: [asm]} for such tests (tools/ppcasm.py encoder).
- run.py now refuses a missing disc (a failed build once let it boot something else).
- Not yet checked: timers / mechanic room / race voices (other call sites) in their own scenes; real PS3.
- Also confirmed on test_t20: field (Save Data 40 -> Julia Islands) loads, intro dialogue subtitled, no dump.
  Saves made by the new builds have English titles ("Save Data 47 / Prologue: First Contact / Rion's Level").
  test_t19 deleted (replaced by t20). Route for the field from now on: work/route_field40.txt (the test battles
  add new saves at the top of the list, so Save Data 40 is reached with 7 x down).
- Next: Control Type screen labels cut off ("Main Weapon |", "pecial Wpn."); check whether the placement-CSV
  display names (表示名) appear on screen; then the review pass with the user.

### (16) Code trace of every voice route (2026-12-13, user asked for a code check instead of play-testing)
- Found 3 voice calls my first list missed (they go through a relay stub): Options volume test, talk scenes,
  race sign-up "You're in. Good luck." The first and last now also get captions (test_t21); talk scenes show their
  text themselves. Every voice clip on the disc has a caption source (except the 158 deliberately left out).
- test_t21: field + launch OK; Options volume test runs fine with the patch (no caption shows on menu screens).
  test_t20 deleted (replaced by t21). The race line itself is not reached by my saves (later in the game).
- data/sound/stream_se (217 streamed sounds) checked: no speech (two Whisper models + spectrograms).
- Next: Control Type labels cut off (also on the Options screen), placement-CSV display names, review with user.

## (17) 2026-12-13: cut-off labels, picture re-check, unit names - test_t24
Finished:
- Controller labels (Options > Control Type) were cut off ("Melee S", "pecial Wpn."). The game's layout files
  (.ark) give the exact box for every label. Labels are now drawn inside those boxes: all whole in game (t22, t24).
- Every translated picture was checked against those boxes. Fixed: Course Select / Race Reward, Collect / Destroy,
  hangar SEL./NEED, the "defense target destroyed" banner.
- Second full-size check of 251 effect and marking pictures. Found and translated the red wall at the battle edge
  "[OUT OF COMBAT AREA]" (seen in game in t24) and the bounty name plate. Left as art: painted kanji on two mecha
  (DECISIONS 22).
- Unit names shown when you lock on (placement files): 78 names / 1,681 entries translated (DECISIONS 21).
- verify.py now compares contents (a same-size translated file keeps its slot). tools/route_field.sh counts
  the saves, so the field test always finds Save Data 40.
- t24 checks: verify 5,353 files OK; prologue battle OK (captions, OUT OF COMBAT AREA wall); field (Julia
  Islands) OK; no crash. Older test builds t21 to t23 deleted.
Assumed, not yet seen: a translated unit name on a lock-on label (the prologue's enemies are "UNKNOWN", which is
already English). Needs a mission with Bandits / Zentradi.
Didn't work: the background scan of bundle-only files in FILESET1/2 hung (script error) and was stopped. The
earlier scan's result stands (133 files, mostly 3D unit textures).
Next: see a translated lock-on name in a later mission (needs a save further in); then the review pass with the
user.
- (17b) Unit names, memory check (t24, Julia Islands field, our RPCS3 copy): the game's loaded unit records hold
  "Nidhogg Gatekeeper" (from mm_island.csv); the Japanese ",ブリタイシティ," / ",シャーク団," are nowhere in memory.
  So the English names are loaded. Still not seen ON SCREEN: no enemy near the field start, and the test runner
  cannot steer (the W/A/S/D left-stick keys added to tools/run.py do not move the plane; reason unknown).
  New tool: tools/capture/memfind.py RUN TEXT... (read-only search of our RPCS3 copy's memory).
  Next: see a lock-on name during the user's review, or in a later save with a battle at the start.
- (18) Review page for the user: work/review/names_review.html (opened in their browser; not in git - holds game
  text and clips). 16 unsure names with options + recommendation, 7 Seminar lines (5 uncertain + 2 "probable") with
  audio clips (work/review/clips), 22 staff-credit readings. The page's "Copy my answers" gives text to paste back.
  Next: apply the user's answers (names: search-and-replace in script/en, glossary; lines: seminar json; credits:
  CREDITS in tools/pics.py), rebuild, check.
- (19) User's answers applied (DECISIONS 23): Rion, Britai; everything else kept. Town plate's small English line
  redrawn "Britai City". 11 movies re-burned. Lesson: a whole-word search misses a name right after a "\n" line
  break in the JSON text ("\nRion's Level"); found on screen in t25 and fixed (6 strings).
  t26: verify 5,353 OK; ship screen shows "Rion's Level"; boots and menus OK. t25 (same minus those 6 strings)
  passed the prologue battle (subtitles OK) and the field. Old saves keep the old "Rion's Level" in their own
  stored description (written when they were saved), as expected. Not yet seen in game: the Britai City plate
  (needs a visit to the town) and the re-burned movies (same tool as before).
  t24, t25 deleted. Next: patch tooling (xdelta), user review pass, real-PS3 check.

## (20) 2026-12-13: user found unsubtitled movie speech - movie re-audit
User (playing t26): a movie after the prologue fight has speech with no subtitles; the opening's logo subtitle
銀河を繋ぐ歌声 untranslated. Cause: 4 story movies (042 080 190 320) had been judged speech-free from Whisper
output that was only hallucinations ("ご視聴ありがとうございました"), never checked by eye/ear; 23 movie lines were
left blank by the translator, never re-checked.
Re-audit (music-filtered audio: highpass 250 / lowpass 3800 / dynaudnorm; large-v3, large-v2, medium, VAD on/off,
one at a time):
- 042 (Rion shot down, plays after the prologue fight): 3 lines of speech -> translated (MV_042_01-03).
- 190 (Hikaru rescues Minmay): 5 lines -> translated (MV_190_01-05).
- 080: song lyrics only. 013 opening, MUF, MTF: songs. 401-403: no speech. 320 ending: song, then...
- 320 ENDING CARRIES THE WHOLE STAFF ROLL BURNED IN, IN JAPANESE (~0:05-4:15) -> needs English on a black box
  (CLAUDE.md rule), not done yet.
- Frame audit of all 27 story movies (1 frame / 2 s, work/movies/frames/G0-G5.png): no other Japanese on screen.
- SEMINAR LECTURES carry burned-in Japanese captions (title cards, series info boxes, guest name plates, topic
  captions) besides speech: not translated yet. Sampled 6 of 30 (work/movies/frames/SEMI*_sheet.png).
- Opening 013: caption "Voices across the Galaxy" under the logo (script/en/movie_extra/013.ass, 15.15-18.42 s),
  user asked for it; movie_ass.py now merges hand-made extras.
- 11 blank movie lines re-checked with 3 models (work/movies/blank): running.
- 11 blank lines: hallucinations or short shouts (なのか? / 行くぜ? / いいの?) -> left blank.
- t27 built (042, 190, 013 re-burned; verify 5,353 OK). Checked in RPCS3 (captures/e27): prologue fight won on
  Easy auto-battle (SELECT), movie 042 plays with its new English lines, then the opening with "Voices across the
  Galaxy" under the logo. CONFIRMED in game.
- The user had set our RPCS3 copy's Player 1 to their XInput pad, so test key presses were ignored: tools/run.py
  now boots tests with the pad file moved aside (keyboard default) and restores it once the game runs (checked).

## (21) 2026-12-13: ending staff roll and Seminar captions
- Ending 320: the whole Japanese roll (380 lines) transcribed and translated (script/en/roll320.txt; readings
  marked (?) are usual readings, not confirmed - list them for the user), drawn as a scrolling English picture
  with black boxes in the Japanese lines' places (tools/roll320.py, speed 2.22972 px/frame, lines found in a
  background-free stitch of the roll), closing card "Produced by NAMCO BANDAI Games Inc." on a black box
  (movie_extra/320.ass). Burned (work/movies/burn/320.PAM, same size, 8692 frames); frames checked by eye:
  boxes cover the Japanese exactly. Names checked against the GLOSSARY (Quamzin, Milia, Nobutoshi Kanna).
  Not yet in a test disc.
- Seminar captions: one frame per second of all 30 lectures (tools/semi_frames.py), sheets of the lower strip
  where it changed and held still (tools/semi_caps.py, 128 pages); three helpers are reading them into
  work/movies/semi_caps_A/B/C.tsv (Japanese, English, box, seconds). tools/semi_caps_ass.py turns the list
  (script/en/semi_caps.tsv) into black boxes with English at frame-exact times (caption pixels compared with the
  clean picture before/after; fades covered), written as movie_extra/<movie>.ass. Tested on 2 captions.
- Learned: a whole-strip "did it change" filter misses faint captions (pink outline on pale wall) - compare small
  patches; Japanese OCR is not installed (Windows OCR has English only) - reading is by eye.
- Seminar captions finished in the tools: 152 captions in script/en/semi_caps.tsv (helpers' lists merged; 29 of
  30 lectures have captions, SEMI6_4 none). semi_caps_ass.py now: title cards get two small boxes (top line and
  English title under the Japanese logo, logo itself left visible as in the opening); a box ends where a new
  caption starts in the same place; fades covered at most 1 s (0.3 s before title text); the lecture 6 staff
  crawl is one black band with each credit's English scrolling right-to-left with the Japanese (560 px/s).
  movie_ass.py lifts a spoken subtitle above a caption box low in the picture (or to the top if that would be
  mid-picture). Check sheets for every caption (tools/semi_caps_sheet.py -> work/movies/semi_caps_check/
  sheet_<movie>.png) looked at for lectures 1-2, 2-2, 3-2, 4-1, 5-2, 6-1 and the crawl: boxes cover the Japanese,
  speech and boxes don't overlap. Old burns kept in work/movies/burn_old/semi_v1; all 30 re-burned.
- Next: test disc t28 (320 + 30 lectures), check in the emulator (Seminar gallery needs a save with it
  unlocked), then delete t26/t27. User to decide: R.S./L.S. CUSTOM, "The False Diva" vs "Songstress" in one
  encyclopedia title, the (?) staff-name readings, Rica Fukami spelling.

## (22) 2026-12-13: Rion, lectures proven in game
- User: hero is "Rion", not "Leon" (DECISIONS 26): 488 replacements in 36 files (backups work/backup_leon),
  12 movies re-burned (020 043 054 130 203 204 220 241 SEMI6_1-3 320), spreadsheet rebuilt. R.S. CUSTOM stays.
- t28 (lectures + ending roll) and t29 (+ Rion) built, verify 5,353 OK.
- In-game proof for the lectures without reaching the Gallery: throwaway disc test_semi (= t29 with the burned
  SEMI6_1 written into the opening movie's slot, zero-padded; scratchpad swaptest.py). Booted hidden (captures/semi):
  the game plays the lecture at boot with title boxes, plates, "Who is Rion?", subtitles - CONFIRMED in game.
- Found that way: plates stayed ~1 s after their box ended (the per-second frame list runs ~1 s early; the end
  search was capped at last_s+1). Cap now +2.5 s; 90 caption times changed (mostly ends +0.3-1 s). All 30 lectures
  re-burned again (old burns in work/movies/burn_old/semi_v1, semi_v2, preRion).
- Ending 320 can't be swapped into a reachable slot (bigger than the opening's); same MPEG-2 route as the opening,
  which plays fine: assumed OK, not seen in game.
- Next: build t30, play mission 1-1 from Save Data 40 (user asked) to open the Gallery and watch a lecture there.
- t30 built (all 30 lectures with the timing fix), verify 5,353 OK. Swap test from t30 (captures/semi2): Mina
  Forte plate now covered until it is gone; all lecture 6-1 boxes OK - CONFIRMED in game. t26-t29 and the swap
  disc deleted (t30 replaces them).
- Playing forward (user asked): Save Data 40 -> Julia Islands, mission 1-1. Learned: this save uses the arrow-key
  control type (arrows move, Square fires); right stick = Home up / End down / Delete left / PageDown right
  (tools/run.py: rsu rsd rsl rsr; new down:K / up:K steps hold keys together). The Battroid tutorial plays all
  in English. Reached the pickup area by the yellow guide arrow (it is a dart beside the target, pointing at it;
  scratchpad nav.py steers by it). Collecting the 5 containers by scripted keys is slow (camera turns are
  unreliable, cliffs). RPCS3 ran out of video memory after ~23 min once (Vulkan device lost) - emulator limit.
- Not yet: the Gallery (opens after 1-1). Ending movie 320 not seen in game (can't be swapped into a reachable
  slot); same MPEG-2 route as the opening, assumed OK.

## (23) 2026-12-14: patch size, live movie subtitles test
- User asked to release v1.0, then asked the patch size: ~8 GB (re-made movies: lectures 4.4 GB, story movies +
  ending 3.1 GB; the movie slots' zero padding would add 2.4 GB unless tools/vcdiff.py learns RUN instructions).
  GitHub release files max 2 GB -> pieces. Release paused.
- User doesn't want movies re-made; asked whether subtitles can be drawn over the movies by the game. Test disc
  test_live1 (t30 without burned movies + Lua test code): the scripts are frozen during a movie and the game's
  caption layer isn't drawn over a movie (NOTES "Live subtitles over movies"). Only a program change in the
  movie player could do it (not attempted; days of work, uncertain).
- Next: user to choose how movies are handled in the release.

## (24) 2026-12-15: live movie subtitles work (option 4)
- Finished: program hook in the movie player draws our subtitles on the original movies (tools/livesub.py makes
  the scripts + font bank, tools/livesub_asm.py the program code; build LIVESUB=1 NO_MOVIES=1). Ending staff roll
  converted (roll320.layout()). Checked in the emulator: opening, prologue (new game), Lecture 6-1, staff roll
  (over the opening) - all correct, no crash. Disc changes 111.6 MB -> patch ~0.1 GB.
- Learned: RPCS3 needs an executable section over cave code (else slow fallback); signed shifts for clipped
  coordinates (crash bug found and fixed). Details NOTES.
- Not checked: real PS3 speed (emulator worst case 3.8 ms per picture); the ending movie 320 itself in game;
  the Gallery's movie list (strComment assumed not shown).
- Next: user to try the live-subtitle disc (test_live1/M30_live1.iso) if they wish; then release (tools/release.py,
  README, git, GitHub v1.0). Open decisions still: Diva/Songstress, (?) staff readings, Rica Fukami.

## (25) 2026-12-15: v1.0 release
- User decisions: "The False Songstress" everywhere (encyclopedia R_DICTIONARYMAC08 changed; GLOSSARY), the (?)
  staff readings stay, "Rica Fukami" stays; publish as 1.0.
- test_v1.0/M30_v1.0.iso (LIVESUB=1 NO_MOVIES=1): verify.py 5353 files OK; RPCS3: title, save, difficulty,
  control type, prologue movie with live subtitles, no crash. One earlier run stopped silently 4 s after GAME
  START (emulator log just ends; the same route then ran fine) - not explained, noted.
- tools/release.py (from Megazone) -> work/release/ patch + README.txt; README.md, screenshots/, .gitignore
  (keeps out the disc, work, captures, the spreadsheet and the 5 files holding the game's Japanese lines/code in
  bulk: script/en/movies.json, seminar_1/2.json, semi_caps.tsv, tools/lua_code.json).
- Redump cross-check still not possible (redump.org refused connections again 2026-12-15): the README gives the
  decrypted image's checksums; the Redump disc key/encrypted checksums can be added later.
- Not tested: a real PS3 (fake-signed program, live subtitles' speed) - asked for in the README.
- Published: https://github.com/shadwolf-labs/macross30-ps3-en/releases/tag/v1.0 (Macross.30.English.v1.0.xdelta
  110.0 MB + README.txt; patch checked by applying it to the original). Repo main = commit "Macross 30 English
  translation v1.0". Old test discs test_t30, test_live1 deleted (test_v1.0 kept).
- Next: nothing pending; later fixes from player reports -> v1.0.x. Redump checksums to add when redump.org answers.

## 2026-12-15 (2) - Redump check done
**Finished**
- redump.org answers on plain http (the user's tip; https was what failed). Entry: disc 98430 (box serial
  BLJS 10182, "30 Shuunen Kinen Chou Gingabako", internal BLJS-10184); disc key downloaded.
- Our original re-encrypted with that key (tools/ps3/disccrypt.py hash, read-only) gives Redump's CRC32 EEC076F4,
  MD5 ddbc772d..., SHA-1 399dd7cd... exactly: the original image is a perfect Redump dump, so the patch fits
  anyone's Redump-matching disc.
- README.md, tools/release.py and the release's README.txt now give the Redump checksums and disc key.

**Next**: nothing pending; fixes from player reports -> v1.0.x.
