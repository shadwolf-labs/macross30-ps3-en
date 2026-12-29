# Decisions taken while working unattended (Macross 30 PS3)

The earlier projects' decisions (Megazone 23 PS3 first, then Gatchaman PS2, Harlock PS2, Yamato PS2 game 4,
Cosmowarrior Zero, Macross VFX2) carry over unless listed here. Each says how to reverse it.

1. **No git until the translation is finished**, as the newest projects. Reverse: git init now.
2. **Own RPCS3 copy** in captures/rpcs3, copied from Megazone 23 PS3's private copy (same build, firmware 4.93
   already installed; its game cache, logs, screenshots and game list left out). No new download. Reverse:
   delete captures/rpcs3.
3. **PS3 tools copied from Megazone 23 PS3** (tools/ps3, tools/capture, run.py, asr.py, vcdiff.py) and pointed
   at this game (hidden desktop "macross30_capture", screenshots folder BLJS10184). Reverse: n/a.
4. **Work from the decrypted .iso** (to be proved identical to Redump once encrypted, as Megazone). Reverse: n/a.
5. **Translated files that outgrow their slot take a duplicate file's slot** (tools/build.py Space): that
   duplicate's index records point at its identical twin elsewhere in DATA.DAT. Only index records change; no
   other file moves. Reverse: none needed (the twin has identical bytes).
6. **Test runs delete the game's hard-disk install in our private RPCS3** before each boot (otherwise the game
   keeps reading the copy installed from the original disc). Reverse: remove the rmtree in tools/run.py.

## 7. Names: glossary chosen unattended; hero = "Rion Sakaki" for now (2026-12-12)
docs/GLOSSARY.md built from work/glossary_research.md (guidebook, official English releases, Compendium). The hero
リオン is written "Rion" in the guidebook and by fans, but the game's own English loading pictures print
"YF-30 CHRONOS /R.S. CUSTOM", so the game's own spelling is "Rion"; with "Rion" those pictures stay right
without editing English artwork. Other names marked (?) in the glossary are also provisional.
Reverse: the user picks; names are swapped by search-and-replace in script/en (no rebuild of anything else).

## 8. PS3 menu name in English (2026-12-12)
PARAM.SFO TITLE = "Macross 30: Voices across the Galaxy" (the game's own English subtitle), as the user chose for
Megazone 23 PS3. Set in tools/build.py. Reverse: remove the PARAM.SFO lines there.

## 9. Title screen credit and copyright picture (2026-12-12)
data/menu/title/copyright.dds redrawn (tools/pics.py, Arial 13, same 4 lines): company names in their usual
English form (BIGWEST, MACROSS F PROJECT, MACROSS F THE MOVIE PROJECT) and "Translation by shadwolf-labs" beside
"(c)2013 NBGI" on the short last line. Pictures go to work/replace/<game path>; build.py swaps whole files
(named copies and bundle copies). Reverse: delete the picture from tools/pics.py PICS and work/replace.

## 10. Translation by helper translators, in jobs (2026-12-12)
Script split into jobs (tools/trjobs.py: story 10 parts, battle radio 5, items 2, dictionary, quest board,
quests, system/menus); helpers follow docs/translation_brief.md + GLOSSARY and must pass tools/textfit.py
checkjob. Each new term they choose is added to the glossary before the next jobs start. Repeated Japanese
lines get the same English. Line breaks in dialogue are placed by our word wrap at build time.
Reverse: any job file in script/en/jobs can be redone or edited by hand.

## 11. Place names = the game's own English name plates (2026-12-12)
The place-name pictures carry the game's own English under the Japanese (Julia Islands, Faros Base, Moriconehill,
Raghbar, Urthr, Verthandi, Volundr Cave ...). Our text uses those spellings so the screen never shows two names
for one place (same reasoning as "Rion", DECISIONS 7). Changed with tools/rename.py in script/en/jobs and the
glossary. Reverse: tools/rename.py --do NEW=OLD for each pair (list in docs/progress.md 2026-12-12 (6)).

## 12. Program text and our own fake-signer (2026-12-12, unattended)
The speaker name plates and ~1,500 other strings are inside EBOOT.BIN, so the program is changed (text only,
same places and sizes). A changed program must be fake-signed; rather than download a tool, tools/ps3/fself.py
writes the standard debug ("fself", key revision 0x8000) form using the original's headers: same size, plain ELF
after the original 0x980-byte header. Emulator-tested only; whether to also use a standard tool (scetool) for
real-hardware safety is listed for the user. Reverse: NO_EBOOT=1 python tools/build.py <name> leaves the original
program untouched (name plates stay Japanese).

## 13. Picture wording choices (2026-12-12, unattended)
- Battle banners (ope60_title, kanji cells the game places in fixed pairs): BATTLE START, BATTLE OVER (戦闘終了),
  MISSION START, OBJECTIVE COMPLETE, BATTLE CONTINUES, MISSION FAILED (失敗's two cells sit 246 px apart, so it
  reads "MISSION      FAILED"). Counters: "REMAINING .. MIN/SEC"; the 個 counter "REMAINING ..".
- Ship plates without an English line: ハンガー HANGAR, ブリッジ BRIDGE (capitals like the GEFION logo).
- Hangar: 素材 = "Parts" (the program text's word); 貴重品 tab = "Key Items".
- Unused leftovers not redrawn: logo/attention.dds, developer-note face cards, sample screens.
Reverse: edit the tables/functions in tools/pics.py (blocks 8 and 9) and rebuild.

## 14. Quest and chapter cards (2026-12-12)
Quest title cards use the quest names of our quest list (so card and menus match). Chapter titles (picture only, no
text elsewhere): Planet Ouroboros / Summoned by the Ruins / Fold Out / Land of Sand / A Desperate Rescue / First Live /
The Madness of Havamal / Sharon's Revenge / Voices across the Galaxy (the game's English title). 第N章 above the title
-> "Chapter One".."Chapter Nine" (spelled out; the English "CHAPTER 0N" line below stays). Reverse: edit CHAPTER_EN /
CHAPTER_NO in tools/pics.py, or remove quest_titles / chapter_titles from PICS.

## 15. Movie subtitles burned in at full quality (user decision, 2026-12-12)
The user chose full quality (pamf_burn default, ~9.5 Mbit/s, PSNR ~51 dB; patch ~2.1 GB for the story movies, plus
the Seminar lectures) over 6 Mbit/s. Reverse: rerun pamf_burn with --kbps 6000.

## 16. Loading-picture names (2026-12-12, unattended)
The 22 loading pictures with a character name in Japanese (loadpict009-012, 021-024, 033-035 over scenery and the
same art over grey, 053-056, 065-068, 081-083, plus their _s thumbnails) get the English name in capitals (official
spellings, GLOSSARY: SHERYL NOME, RANKA LEE, BASARA NEKKI, MYLENE JENIUS, MAO NOME, SARA NOME, LYNN MINMAY, MISA
HAYASE, MINA FORTE, MYUNG FANG LONE, SHARON APPLE), drawn the way the game drew the Japanese (light layer added over
the picture), left-aligned where the Japanese began; the English series line under it was already English and is
kept. Western name order (Basara Nekki, Misa Hayase). Made by tools/lpnames.py (pics.py block 11).
Reverse: remove loadpict_names from PICS in tools/pics.py and delete work/replace/data/loadpict.

## 17. Subtitles for battle chatter and voices without text (user decision "C", 2026-12-13)
User chose to subtitle every voice the game plays, including the 611 clips with no text line.
- Battle chatter spoken by the scripts (BattleSpeak: low-HP warnings, help calls, wingman orders, kills, operator
  calls; ~5,900 battle radio lines, already translated) never shows text in the Japanese game: the caption flag is
  a debug switch. tools/build.py LUA_CODE uncomments the developers' own `str_flag = ON` line in Speak
  (data/script/common/common.lua, all 41 copies), so these lines show their battle radio text like story lines.
  Reverse: empty LUA_CODE.
- Voices played by the program itself (launch/attack/dodge shouts, mission timer, mechanic room, race) have no
  caption code: needs a program patch (planned; caption function found: 0x308e2c(rid), voice player 0x1caf7c).
- English for the 611: script/en/voice_notext/new_lines.json (255 new) + 286 reused from identical lines.
  Not subtitled: pk_zm1 (118 Zentradi clips, referenced nowhere = cut content); 36 story/tutorial takes that no
  script plays (older takes replaced by later records); Rion's laugh 213771 (no words).

## 18. Program-internal column names stay Japanese; save-data title in English (2026-12-13)
Found while testing option C: from the t16/t17 discs, launching into the Julia Islands field crashed (game ran
out of memory, then "access violation"). The original disc was fine. Halving the changes (work/mod_tests/
bisect_eboot.py, 15 test runs) pinned it to one program string, 隊番号 ("unit number"): it is one of 31 column
names of the unit-placement table (pointer table 0xaffbd8 in EBOOT.elf) that the game looks columns up by.
Players never see these names, so the whole block (file 0x8e9528-0x8e9770) now stays Japanese
(tools/build.py EBOOT_KEEP_JA). Only one table of this shape exists in the program (checked by pattern).
Also: the save-data title in the system Save/Load list (a copy at 0xa64754 the text extraction missed) is now
"Macross 30: Voices across the Galaxy" (EBOOT_EXTRA). Reverse: empty those two lists.

## 19. Captions for voices the scripts play by number (EQVoice) (2026-12-13)
Part of option C. Besides BattleSpeak, the scripts play voices directly with EQVoice (no caption): operator
mission start/end/failure calls (VoiceDpOperate), player shouts (mission start/complete/failed, special attack,
out of ammo) and 9 story lines spoken over fades (talk01-08, e.g. R_ScenarioText204811). tools/lua_code.json
(generated by scratchpad mkluacode.py) adds a caption-only helper CapVoice in common.lua (in place of the
VoiceDpOperate block and two comment separators; same byte size) and switches those calls to it (same byte
size: Japanese comments shortened). CapVoice picks the clip in Lua the way BattleSpeak does, shows its battle
radio line, or the story line with that number, then plays the same voice. No portrait pop-up is added
(BattleSpeak would add one). Lookups are wrapped in pcall, so a missing line only means no caption.
Not changed: Rion's laugh 213771 (no words). Reverse: empty tools/lua_code.json (keep "_note").

## 20. Captions for voices the program plays itself (2026-12-13)
Last part of option C. Every voice goes through the voice player 0x1caf7c; test markers showed caller 0x7089c is
the scripts' voice queue (already captioned) and the other five (0x58bf0, 0x58d48, 0x58e44: shouts by pilot and
clip; 0x10e8fc, 0x10e98c: operator calls) are the program's own. tools/caption_patch.py sends those five calls
through a small routine in the zero padding after the program code: it turns the clip path into the battle
radio record name, gets the table the scripts already loaded (gop manager cache) and shows its strText with the
game's own caption function, then plays the voice as before. Same look and place as the other captions; a
caption shows at once and clears by itself.
New battle radio records (tools/gop.py can now add records; the key index is rebuilt in sorted order):
script/en/voice_notext/records.json, 453 clips without a text line (286 reusing identical English, the rest
from new_lines.json); speaker numbers from the program's pilot list (pk_hhm 110, pk_hhf 111, pk_sm1 123,
pk_sw1 124, pk_sw2 125). Not added: pk_zm1 (cut), 37 unused story takes, 3 silent clips.
Later the same day a full code trace found 3 more voice calls going through a TOC-switching stub: the race
sign-up line and the Options volume test now go through the same routine (second entry, CAVE+8); the talk scenes
are left alone (their text is on screen). The battle radio table stores identical strings once (it has to fit
the FILESET bundles).
Reverse: NO_CAPTION_PATCH=1 / NO_NEW_RECORDS=1 (or remove the code in build.py).

## 21. Unit display names in the placement files translated (2026-12-13)
The 表示名 column of data/locate/**.csv is the name shown on a targeted unit (seen in battle: "UNKNOWN / LV 1"). 78
Japanese names (1,681 cells, 127 files) -> English from the glossary (script/en/locate/display_names.json,
tools/locate.py -> work/replace). Safe because: the program finds units by ID / NAME, and the code scan
(DECISIONS 18) found only the column headers compared; scripts use these names only in comments and
AddPilotAlias (display). Column headers stay Japanese. Every English name is at most 26 bytes (longest original 28).
Reverse: delete work/replace/data/locate.

## 22. Painted kanji emblems on mecha left as they are (2026-12-13)
Second picture pass (all 251 effect / marking textures at full size): besides the out-of-area banner and the
bounty name (both translated), the only Japanese is decorative unit paint (ms/270 mb_272 marks 最強 / 龍死不悪,
"dragon" nose art) and the known unused "だみー" placeholders. Treated as in-world art, not text. Reverse: draw
English versions in tools/pics.py.

## 23. Names settled by the user (2026-12-13, review page work/review/names_review.html)
- Hero: "Rion Sakaki" (replaces "Rion", DECISIONS 7). The hero's YF-30 loading art "YF-30 CHRONOS /R.S. CUSTOM" is the game's own English and
  stays as printed.
- ブリタイ: "Britai" / "Britai City" (replaces "Vrlitwhai"). The game's own small English line under the town's
  name plate said "Vrlitwhai City"; redrawn as "Britai City" (pics.py block 13, place_t01_small) so one name is
  used everywhere.
- All other unsure names kept as recommended (Guinness Mordler, May Leeron, Yuruva Aga, Fold Evil, Golden Talon,
  Debran, cyber-grunt, Elgerzorene / Panzerzorene, Lactens, Laramis system, Database Ruins, Orleans, Queadluun
  Kirka, mizone / esekesta). All 7 doubtful Seminar lines kept; all 22 staff-credit readings confirmed.
- Done by a whole-word search-and-replace over script/en (32 files) + tools/pics.py; spreadsheet and movie
  subtitles regenerated; 11 movies that name the hero re-burned (020 043 054 130 203 204 220 241 SEMI6_1-3).
Reverse: the text before the change is in work/backup_en_before_leon, the old burned movies in
work/movies/burn_before_leon; delete work/replace/data/menu/place_name/placename_t01_title02/03.dds.

## 24. Movie re-audit after the user found unsubtitled speech; opening caption; ending staff roll (2026-12-13)
- Cause: 4 story movies had been judged speech-free from Whisper output that was really music hallucination. All
  movies re-checked (3 models x VAD on/off on music-filtered audio): 042 (Rion shot down) and 190 (Minmay rescue)
  have speech -> translated (MV_042_01-03, MV_190_01-05). 080 / 013 / MUF / MTF / 320 are songs; 401-403 silent.
  11 lines left blank earlier re-checked: hallucinations or short shouts, left blank.
- Opening 013: the logo's 銀河を繋ぐ歌声 gets "Voices across the Galaxy" in the title-screen style on a see-through
  dark box under it (script/en/movie_extra/013.ass, frames 454-551). The logo itself is not repainted.
- Ending 320: its Japanese staff roll (380 lines, ~4 min) is covered line by line with English on black boxes in
  the same places, scrolling with it (tools/roll320.py -> work/movies/roll320/roll_en.png, laid over by
  tools/movies.py). Text in script/en/roll320.txt; readings marked (?) there are the usual readings, not confirmed
  (shown without the mark). Lines already in English (Thai / Vietnamese names, company names) are left as they are.
- Ending's closing card "Produced by 株式会社バンダイナムコゲームス" (white card): "Produced by NAMCO BANDAI Games Inc."
  on a black box, per the credits rule, though the card is white. Reverse: delete script/en/movie_extra/320.ass
  (or change its Box colour to white &H00FFFFFF and the text to dark), rerun movie_ass.py and movies.py 320.
- Test-run tool: the user set our RPCS3 copy's Player 1 to their XInput pad; tools/run.py moves the pad file
  aside while it boots a test (RPCS3 then defaults to keyboard) and puts it back as soon as the game runs.

## 25. Seminar on-screen captions (2026-12-13, unattended)
All Japanese text the lectures put on screen (title cards, name plates, topic captions, dates, the staff crawl,
copyright) gets English on a black box over it, as for the in-game credits. Left as they are: series logos,
text already in English (e.g. "▷YF-30"), the Seminar logo itself (English title placed under it). A spoken
subtitle that would collide with a low box is moved above it. Reverse: delete the rows from
script/en/semi_caps.tsv (or the whole file), run tools/semi_caps_ass.py, tools/movie_ass.py, move the SEMI burns
aside and run tools/movies.py for them.

## 26. Hero renamed Leon -> Rion (user, 2026-12-13)
The user asked for "Rion" (リオン; also fits the game's own "R.S. CUSTOM", which therefore stays). All 488
"Leon" in script/en, tools, docs replaced (backups of the 36 files in work/backup_leon). Affected movies re-burned.

## 27. Live movie subtitles instead of re-made movies (user: "I don't want any of the movies remade", "Try #4"; 2026-12-15)
- All movie subtitles (story movies, opening caption, lectures with their captions/boxes, ending staff roll) are
  drawn by the game program onto the original movies (NOTES "Live movie subtitles: the program hook"). The
  movies on the disc stay untouched; the patch shrinks from ~8 GB to ~0.1 GB.
- Build: LIVESUB=1 NO_MOVIES=1 python -X utf8 tools/build.py NAME.
- To reverse: build without LIVESUB and NO_MOVIES (the burned movies from work/movies are used again).


## 28. English for the official update 1.02 as an add-on (2026-12-28, unattended)
The disc patch v1.0 stays as it is; players install 1.01 and 1.02, then replace the update's EBOOT.BIN with ours. The
patch is made against the DECRYPTED 1.02 program (90 KB). Against the encrypted one it would have to carry the whole
program, i.e. the game's own data. 1.01's data packs hold nothing we translated, so they stay official.
The 12 lines new in 1.02 (script/en/eboot_102.json) use the wording of the same items in item_*.json. Reverse: put the
official EBOOT.BIN back (reinstall 1.02).

## 29. Official update 1.02 built into the disc image (2026-12-28)
Replaces the add-on of DECISIONS 28 (a real PS3 rejects a fake-signed update program, 80029534; the signing tool set off
the user's antivirus). tools/update_disc.py puts the English 1.02 program (disc-type, signed like v1.0's) and 1.01's three
pack files into the image, in the end of PS3UPDAT.PUP: 66 MB of padding plus its last 20 MB of data; its listed size is
shortened. Image size unchanged. ISO9660, Joliet and UDF listings all updated; APP_VER 01.02. Reverse: use v1.0.
Release rule: never ship the finished image or Bandai's / Sony's files; the player's PC adds the official update files.

## 30. v1.1 is built on the player's PC (2026-12-29)
Kit in work/update/kit11/player (zip: kit11/Macross.30.English.v1.1.zip, 37 MB): files/build.ps1 (PowerShell + a small VCDIFF
reader, no other programs), english.dat, program.dat (tools/release11.py). The player adds their decrypted original image and the
BLJS10184 folder of RPCS3 with updates 1.01 + 1.02 installed and EBOOT.BIN decrypted. No Sony / Bandai program or update file
is in the kit; the old program's place on the disc (sectors 3798-9675, unused in v1.1) keeps the original's bytes, which
also drops the whole program that the v1.0 patch carried. The script checks the result: MD5 of the 64 MB pieces' MD5s.

## 31. Manual version of v1.1 without a script (2026-12-29, user's request)
tools/release11_manual.py -> kit11/manual: one standard xdelta patch. The player joins game.iso, EBOOT.elf and 1.01's three
files with copy /b (or cat) and patches that file. Second download beside the .bat version, same result, same rule (no
program or update data inside).
