# Macross 30: Ginga o Tsunagu Utagoe (PS3, Japan, BLJS-10184) - technical notes

Findings from the first look (2026-12-12); checked on the disc unless marked "guess".

## The image (read-only, never modified)
- `Macross 30 - Ginga o Tsunagu Utagoe (Japan).iso`: 16,317,612,032 bytes (7,967,584 sectors of 2048), BD-50.
  Decrypted copy: CRC32 d4308b4e, MD5 89e8e3665b598b92faeb47da65ab8a63, SHA-1 85c3b4df3a9121ebf2cf2d1461273bdd2758e535.
- **Already decrypted** (files in the "encrypted" region read as plain SELF / PAMF / PIDX0 / RIFF), as Megazone's.
  **Redump match confirmed 2026-12-15** (redump.org answers on plain http only): disc 98430 (box serial BLJS 10182,
  "30 Shuunen Kinen Chou Gingabako" edition, internal serial BLJS-10184, BD-25 per Redump), disc key
  0f2763c6799f47f6ed67ccf57637447b. `python -X utf8 -I tools/ps3/disccrypt.py hash ORIGINAL.iso KEY` (about 2 min,
  reads only) gives Redump's CRC32 eec076f4, MD5 ddbc772d6a245aa2be6463000fd9f1e0,
  SHA-1 399dd7cdfa1d17c984716fb993f8c26874d8b151 exactly.
- PS3 region table (sector 0): plain 0-2015, "encrypted" 2016-7836480, plain 7836481-7967583.
  Sector 1: "PlayStation3", BLJS-10184.

## Disc files (work/disc_list.txt = full list with LBA, size)
| LBA | Size | File |
|---|---|---|
| 641 | 1 KB | PS3_GAME/PARAM.SFO (ICON0.PNG, PIC1.PNG, PS3LOGO.DAT beside it) |
| 2048 | 3.6 MB | PS3_GAME/TROPDIR/NPWR03724_00/TROPHY.TRP (trophy names: Japanese, translate?) |
| 3798 | 12 MB | PS3_GAME/USRDIR/EBOOT.BIN (signed SELF) |
| 9676-5065603 | ~10 GB | USRDIR/DATA/MOVIE/*.PAM: 013..320 (24 anime movies), 401-403 (small), MTF/MUF, SEMI1_1..SEMI6_5 (30) |
| 5104137- | 5.9 GB | USRDIR/DATA/PACK: DATA.DAT (1.4 GB, 2 extents), DATA2.DAT, FILESET0/1/2.DAT, INIT.DAT, LUA.DAT, SHADERS.DAT, SOUND.DAT, PACK.IDX |
| 7781560- | ~150 MB | USRDIR/DATA/SOUND/BGM/BGM001-158.AT3 (music, RIFF ATRAC3) |
| 7836480 | 256 MB | PS3_UPDATE/PS3UPDAT.PUP |

## Packs DATA/PACK/*.DAT ("PIDX0", ARTDINK; tools/pidx.py - layout partly guessed)
- Each pack starts with its own directory; PACK.IDX (2.7 MB) = the nine packs' directories (9 hashes at 0x40,
  matching each pack's first 16 bytes at 0x40; the game probably reads PACK.IDX, so a rebuilt pack must update
  both - guess).
- Header little-endian: 0x10 u32 node count, 0x20 u32 name-table offset, 0x24 u32 name-table size. Nodes of 24
  bytes from 0x50: folder = (1, name, child count, first child, 0, 0); file = (0, name, 0, offset in pack
  (2048-aligned), real size, stored size). Stored < real = zlib (78 DA).
- LUA.DAT: 304 Lua source files (UTF-8, ARTDINK 2012), data/script/chapterNN/sectionNNN/mq_*.lua, talkNN.lua,
  mm_*.lua (map scripts). Extracted to work/lua (all sizes check). Japanese here is mostly comments and
  internal names; dialogue is by ID: `ScenarioSpeak("R_ScenarioText200120")`, movies by
  `PLAY_FULL_MOVIE({MOVIE="R_MOVIEANIME_0200"})`.
- Big files are stored as "segs": big-endian header (u16 flags, u16 n, u32 real, u32 stored), n x (u16 zsize,
  u16 size, u32 offset+1; 0 = 65536), 64 KB segments of raw deflate, 16-aligned (tools/pidx.unpack).
- DATA.DAT (2 extents on disc, NOT contiguous: 5104137 and 5628424; extract with iso_extract, never by first LBA)
  holds 5,353 files: dds 3302, gfp 667 (cockpit UI), mdl, ark, anm, csv (placement), gop (data tables).
- A file record exists twice: in its pack's header and in PACK.IDX (the merged index of all 9 packs, field 3 =
  pack number). Same 24 bytes (type 0, name, pack, offset, real size, stored size); stored size 0 = not compressed
  (only the 667 cockpit .gfp files are stored that way). DATA.DAT is packed tight (no free space between files).
- **Bundles** ("FSTS"): second table of a pack header (u32 count, count x u32 offset, records of 20 bytes: name,
  0, offset, size, member count). DATA.DAT has 15 at its end (logo, resident, title, hangar, cockpit, talk,
  menu_launcher, gallery, top, campaign, controller, hanger_icon, round_const, gop, init_game; 3,127 members,
  list work/bundles_DATA.txt, extracted to work/bundles). FSTS = "FSTS", u32 n, u32 table (0x20), u32 names off,
  u32 names size; n x (name off, data off, real, stored); members 16-aligned, same stored bytes as the named copy.
  Some files exist ONLY in a bundle (the fonts, in "resident"). For files that have a named copy, the game reads
  the named copy (test t1: changing only the gop bundle copy showed no effect).
- FILESET0/1/2.DAT: only bundles (0 folder nodes), not decoded yet.
- **Free room**: 447 groups of identical files in DATA.DAT (492 MB, mostly map textures copied into several map
  folders). tools/build.py points a duplicate's records at its twin and reuses its slot when a translated file
  outgrows its own (tested t2: scenario table moved, read correctly).
- Our segs compressor (pidx.pack_segs, zlib level 9 raw) reproduces the original compressed files byte for byte.

## Hard-disk install (important for players too)
- On first boot the game silently copies DATA.DAT, DATA2.DAT, FILESET0-2.DAT, INIT.DAT, PACK.IDX, SHADERS.DAT to
  dev_hdd0/game/BLJS10184_INSTALL (4.8 GB; not LUA.DAT or SOUND.DAT) and reads them from there afterwards. A
  changed disc is NOT re-installed: the old (Japanese) copy keeps being used. tools/run.py deletes our private
  copy's install before each boot. Players who ran the original disc must delete the game data
  (XMB Game > Game Data Utility) before playing the patched disc: README (added 2026-12-28). Whether the game can be made to
  re-install by itself (version check in the program) is not known yet.

## Text: data/gop/gop_*.gop tables in DATA.DAT (extracted to work/gop; tools/gop.py reads/rebuilds, all 109
## tables rebuild byte-identical)
- "GOP" table container (ARTDINK, exported from Excel .xls): "ENDIBIGE", sections GOP GFIN / GMET (field list)
  / GREC (records) / GDAT (strings), field and table names readable (strTitle, strMovieFileName ...).
- Strings are UTF-8, zero-terminated, line breaks written as the two characters \n. Records are keyed by
  ID strings (R_ScenarioText200120 = 一体、なんだってんだ！).
- Japanese text by table (characters): scenariotext 142,600 (4,638 strings; story/talk), battletext 69,300
  (5,907; battle radio), item 24,200, dictionary 15,000, qboard 15,000 (quest board), subquesttext 6,000,
  mainquest 5,400, movie 5,000 (titles + developer notes), systemtext 4,800, guide 2,900, vanquishrace 1,100.
  Total ~290,000 (Megazone 23: 96,000). Every table also carries ~50-90 characters of Japanese field notes
  (not shown in the game - guess).

## Font and text box
- Game font: data/font/font_j24x24.abf + font_j24x24_0.dds (bundle "resident" only). "BFNT" blocks (big-endian,
  ENDIBIGE container); FOT-Rodin Pro B 24 px; CBLK = 7,051 glyphs x 32 bytes (u32 code, u16 x, y, w, h, s16 xoff,
  yoff, xadvance, u16 channel). Full ASCII present, proportional, no kerning block.
- Story subtitles: centred, on screen width = advance x 1.118 (1280x720 screenshots). The game wraps letter by
  letter: a line breaks once it passes ~626-640 advance units (~700 px; test t2: "...shoot you do|wn!"). So we
  break lines ourselves at spaces (\n). Line pitch ~27 px; the Japanese uses up to 3 lines.
- Smaller fonts font_m_4*, font_m_4x15_b: numbers/HUD (to check).

## Driving the emulator (tools/run.py)
- Circle = OK, Cross = back in the game; PS3 system dialogs (save list) take Cross = Enter (emulator system
  setting). The title only reacts to Start; the title menu cursor starts on LOAD GAME.
- Route to the first story scene: work/route_prologue.txt (title, GAME START, new save, NORMAL, TYPE A, skip
  the prologue movie with Start + YES). Steps "until:REF:KEY" wait for reference screens (work/refs/*.png,
  boxes.json; text pixels compared) instead of fixed times.
- EASY difficulty + SELECT in battle = auto battle (the game fights by itself): route_prologue_easy.txt then
  key:select plays through the first mission into movie 041 (test t3). Story lines spoken in battle
  (ScenarioSpeak) use the same bottom subtitle display; a log at the right shows system messages
  ("ゴーストを撃破！ 35TP、12EXP獲得！"). The battle radio table (gop_battletext) did not show in that mission.
- RPCS3 "Screenshot saved" pop-up shows in the next shot if taken within ~5 s (top left; refs avoid that area).

## Movies (gop_movie: R_MOVIEANIME_xxxx -> file, title, developer notes)
- 013 opening (song), 020-320: 22 story anime movies (dialogue: the notes describe who speaks), 401-403
  short "field move" clips, 3300 = ending. About 3.5 GB in all.
- SEMI1_1..SEMI6_5 (30 files, ~6.3 GB): 特別集中講義・マクロス超時空ゼミナール!! = "Macross Super-Dimensional
  Seminar" bonus lectures (6 lessons x 5 parts): extra content, probably all talk.
- MUF / MTF: openings of the PSP games Macross Ultimate Frontier / Triangle Frontier (songs).

## RPCS3 (captures/rpcs3, private copy)
- Copied from ..\Megazone 23 PS3\captures\rpcs3 (build 0.0.44-20769, firmware 4.93 installed), without its
  game cache, logs, screenshots. tools/run.py boots the .iso invisibly; screenshots land in
  captures/rpcs3/screenshots/BLJS10184/ and are moved to captures/RUNNAME/.
- Boot checked 2026-12-12 (captures/boot): `tools/run.py` boots the original .iso invisibly; first boot compiles
  ~1 minute, then logos, the title logo (a_03) and the opening anime movie (a_04-a_11) play. F12 screenshots work.

## Tools reused from Megazone 23 PS3 (tools/ps3)
disccrypt.py (Redump check), iso_extract.py (list/extract), isopatch.py (rewrite files in place), sfo.py
(PARAM.SFO), pamf_audio.py / pamf_mux.py / pamf_burn.py (PAMF movies: soundtrack, remux, burned-in subtitles).
Megazone's PAMF findings (pack layout, GOP index, SCR) are in its NOTES.md "Movies": check they hold for these movies.

## Battle radio clip numbers (gop_battletext, R_BattleText<speaker>_<clip>)
Same pattern for every character: 0000xx launch / dodge / hit / attack shouts; 0010xx mission start, lock-on,
special attack, kills, target found; 0012xx-0013xx shield broken, damage, own plane down; 0014xx-0015xx ally in
trouble, reinforcements, mission complete / time up / failed; 0016xx-0019xx wingman orders, combined attack
cut-in, acknowledgements, reacting to songs, praise. 002xxx-003xxx field chatter (casual / polite / terse
variants): battle start, enemy types spotted, area chatter, exploring. Rion 006xxx quests and Guild; Aisha
005260-005450 mechanic room; Aisha 100000-101830 and Aisha/Mina 103xxx operator (mission control) calls;
104xxx Vanquish Race points. po_uso = Ushio Todo (boss taunts).

## Program (EBOOT.BIN) text
- EBOOT.BIN (12,036,512 bytes, signed SELF) decrypted with our RPCS3 copy: `rpcs3.exe --decrypt EBOOT.BIN` ->
  work/eboot/EBOOT.elf (12,034,080 bytes). Holds ~1,500 Japanese UTF-8 strings (tools/ebootx.py ->
  work/script_ja/eboot.json): speaker name plates in talk scenes (リオン・榊 ...), mecha names/descriptions,
  weapon/skill names, music-room entries, NPC labels, prompts, debug menus. Many sit in fixed-size struct fields
  (e.g. name records "'\0\xe0\0" + name + zero padding).
- Replaced in place (English bytes <= Japanese bytes, rest zero-filled): pointers stay valid.
- Speaker aliases for scenes (AddPilotAlias(PO_AI1, "ゼントラーディの女？"), 99 calls) are in the Lua scripts (LUA.DAT).
- Real PS3: a changed program must be re-signed as a "fake-signed" SELF (CFW/HEN run those). RPCS3 also runs a plain
  ELF (test e1: ELF padded to the SELF's size written over EBOOT.BIN).

## ope60_title / ark layouts (2026-12-12)
- **.ark** (ARTDINK layout, little-endian): "ARK ARKF" header (0x20), then sections "ARK XXXX" + u32 size + 4 pad,
  16-aligned: **TEXS** (u32 n, then n x 32-byte texture names), **TXOS** (u32 n, u32 48, u32 offset 0x10; records of
  48 bytes: u32 0x80000000, 0, u32 texture index, x, y, w, h, 4 x u16 1, 0, 0, u32 id), one or more **LAYO** (32-byte
  name; 12 u32 header: ?, ?, frames?, frames, object count, screen w, h, 80, ...; then objects of 0x50 bytes: u32 0x50,
  type (5 sprite, 4 / 1 / 9 group / mask), flags, 0, 32-byte name, w, h, pivot x, pivot y, s32 rect id (-1 none),
  pad; then one key track per object: u32 size, u32 key count, keys of 52 bytes: u16 52, u16 20, u32 0x1f, u32 frame,
  0, 0, s32 x, s32 y (screen position of the object's top-left), u8 r g b a, 3 x u32, u32 scale x %, scale y %),
  then **GENESTRT** (rect names; u32 n at +0x10, table offset at +0x14, strings offset at +0x18, both from +0x10).
  No reader in tools/ yet (the format above is enough to write one).
- **ope60_title.dds** cells (TXOS of ope60-64/69.ark): x 6/129/254/378, y 4/100/196/292, 115x95; names sen tou kai shi
  / syu ryo nin mu / moku teki tatsu sei / shitsu pai kei zoku. Banners = which cells sit in moji_1..moji_4:
  ope60 戦闘開始 (sen tou kai shi), ope61 戦闘終了 (sen tou syu ryo), ope62 失敗 (shitsu, pai only: moji_1 at x 459,
  moji_4 at x 705), ope63 任務開始 (nin mu kai shi), ope64 目的達成 (moku teki tatsu sei), ope69 戦闘継続 (sen tou kei
  zoku). 4-cell banners: x 427 / 530 / 633 / 737, y 311 (cells overlap by 12 px; 4th is 104 after the 3rd); each
  cell zooms in from 200% (pivot = cell centre) 3 frames after the previous, plus a 25% white copy (OBJECT0014-19).
  Each kanji pair always appears together in the same two slots, so each pair = one English word split across its
  two cells (tools/pics.py ope60_title): BATTLE / START / OVER / MISSION / OBJECTIVE / COMPLETE / CONTINUES;
  失 = MISSION, 敗 = FAILED (246 px apart, so the 2-cell banner reads "MISSION   FAILED" with a wide gap).
  ope60 also uses ope00_bg.dds rects (caution / congratulations / disappointed: English already).
- **ope_w207.dds counters**: each 170x48 cell is a whole counter (not assembled from pieces): (342,283) 残り..分,
  (171,283) 残り..秒, (171,331) 残り..個, (342,331) 残り..分, (0,379) 残り..秒, used by ope_w207, ope_w208, ope_i302,
  ope_i303, ope_i309 .ark (rect "text"). The cell is drawn at screen (555, 49); big digits (opnum_0.dds, 20x22) at
  x 643/659 (two digits) or 651 (one), i.e. 88-124 px into the cell; small digits (oprnum_0.dds) under them at y 84.
  Other ope_w2xx / ope_i3xx .ark show one banner cell (170x48) of ope_w207 each, with a red / green bar from it.

## PAMF with MPEG-2 video (Macross 30) - tools/ps3/pamf_mux.py, pamf_burn.py (2026-12-12)
- Header (2048 bytes, big-endian): 0x0C data size in packs (the only field a remux changes); 0x50 table size 0x94;
  0x58 start PTS, 0x5E end PTS; 0x64/0x68 mux rate max/min (x50 bytes/s); 0x6F stream count 2; stream entries
  from 0x88: video type 0x02 (MPEG-2; 0x1B in H.264 files) id E0, 0x98 profile/level 0x44 (Main@High), width/16
  0x50, height/16 0x2D, colour flags; audio type 0xDC (ATRAC3plus) id BD sub 00. EP map offset/count = 0: no
  entry-point table, nothing in the header depends on the video data.
- Video: MPEG-2 Main@High 1280x720 29.97p, aspect code 1 (square pixels), bitrate field 40 Mbit/s, vbv_buffer_size
  597 (x16 kbit), custom intra matrix (non-intra flat 12), intra_dc_precision 10 bit, q_scale_type 1 (non-linear),
  vbv_delay 0xFFFF, 45 slices, sequence display extension (BT.709), GOP time codes drop-frame starting 00:00:00;01.
  Every GOP = sequence header + extensions + GOP header + pictures; GOP 0 = I P B (3 frames, closed); usual GOPs
  of 30 frames "IBBPBB.." (open: the 2 leading B pictures belong to the previous GOP's last P) or "IPBBPBB..";
  some GOPs end early (scene cuts), and a few have extra I pictures inside the GOP (no GOP header before them).
- A "picture" (for the GOP index sizes) = from its picture start code (00 00 01 00), or from the sequence
  header just before it, to the next picture; the last one includes the sequence end code.
- GOP index (0xBF): 01 E0, u16 x4 = pack index (from the GOP's first pack = 0, audio packs counted) of the pack
  holding the last byte of the 1st..4th *reference* picture (I/P, decode order), 0xFFFF if the GOP has fewer;
  4 zero bytes; u16 2+4n; u16 n; n x u32 = picture_coding_type << 29 | picture size (1 I, 2 P, 3 B).
  (H.264 files: 0x800000 | size, unused slots 0.)
- Timestamps: DTS of decode picture i of a GOP = GOP DTS + 3003 i; PTS = DTS of the GOP's first picture + 3003 x
  (temporal_reference + 1) (one frame reorder delay). GOP-start PES: PTS+DTS + P-STD buffer extension (copied).
  One more timestamp per GOP: the first PES whose first starting picture (its 00 00 01 prefix wholly inside the
  payload of a PES with a 13-byte header) is the first picture shown >= 16 frames after the I picture, or any
  later one in decode order; B pictures get PTS only (PTS = DTS). If the PES with the picture 2 after that target
  would hold it not as its first picture start, that PES is ended (padding) just before it, so it starts the next PES.
- Pack ends: a gap of 1-7 bytes at the end of a GOP is filled with stuffing bytes in the PES header (0xFF), longer
  gaps with a 0xBE padding PES.
- SCR (27 MHz): every pack sits on a grid of one pack at the mux rate (9216 ticks); a video pack is sent in the
  first free slot (not slot 0) at or after DTS - lead of the picture holding its last byte (packs ended early -
  GOP end, padding: of the next picture), like a live encoder's output; lead = 0.75 s (most movies) or 1 s
  (320, 401-403: they start at SCR 9216), read from the original. Audio packs keep their SCR; video packs are also
  held back while the decoder buffer would exceed the original's peak (P-STD 1234 KB).
- pamf_mux.py --selftest reproduces all 31 movies byte-for-byte (remux of their own video). The H.264 path is
  unchanged (same output as before on Megazone 23's MV01/MV10/MV13).
- pamf_burn.py chooses MPEG-2 automatically: ffmpeg mpeg2video, 2 passes; pass 2 gets the original's picture types
  per display frame by rewriting "type:" in the pass-1 log (ffmpeg uses the log's types in pass 2), so frame
  count, GOP starts/lengths and I/P/B pattern match exactly (an I inside a GOP becomes P: ffmpeg would start a new
  GOP there). Copies matrices, DC precision, q_scale_type, VBV size, max bitrate, colour, time code; patches aspect
  code (ffmpeg writes 3 = 16:9, same picture) and vbv_delay 0xFFFF. ffmpeg cannot go below quantiser 1: at the
  finest quantiser 041 takes ~9.5 Mbit/s (the original 13.6), so "fill the file" = best quality, still fits.
  `--kbps N` for a smaller patch (the release patch size ~ the new video data).

## fesrat_m: quest / chapter cards (2026-12-12)
- The quest start card (Lua MAINQT_START_EVENT in common/event_general.lua: CreateArkLayout("quest_start_CC_SS"))
  draws data/script/fesrat_m/quest_title_CC_SS.dds (640x96 A8R8G8B8, white text + gold halo (255,191,3)) over
  quest_start.dds. The title is a PICTURE (not gop_mainquest text). Picture numbers are not the quest numbers
  (09_01 = quest 8-3, 10_0x = 9-x; 03_02 "Let's Fire!!!" and 06_02 "Planet Cradle" are English already).
- Chapter card: chapter_t_NNN (第N章, top), chapter_title_NNN (1280x128, big title), chapter_NNN ("CHAPTER 0N", English).
- fesrat_m also holds copies of the place plates (77 identical to data/menu/place_name, a few differ) and the skill
  cut-in pictures (skill_*: faces; not yet checked for text).
- pics.py block 10: quest_titles, chapter_titles (Bahnschrift SemiBold widened x1.12, matched to "Planet Cradle"),
  fesrat_plates (copies our menu plates where the original is identical).

## Loading pictures (data/loadpict)
- loadpict001-097 (1280x720 ARGB) + _s thumbnails (426x240); mech pictures carry English names already. 22 character
  pictures carry the name in Japanese: the name is a light grey layer ADDED to the picture (+102 or +128, clipping
  at white), over the art too. Each character exists twice with identical art and name (scenery 009-035, grey menu
  background 053-083), which gives the exact layer (tools/lpnames.py explains the removal).
- Placeholder art never used by the game (checked against the program's portrait list and the models' texture
  names): gfp pk_sh1/2/3 + pk2_ "...ダミー" portraits (not in the EBOOT portrait list); data/ms gb_*_tougou /
  gb_220_mark01 / gb_110_m02_001 "だみー" decals (the models use the mb_* marks instead).

## Program internals for captions of program-played voices (2026-12-13)
- Text compare: strcmp 0x6d3bb4, length compare 0x6d9200 (TOC-switch trampolines ~0x6ffxxx: std r2; addis/addi
  r2; b target). Placement CSVs data/locate/**.csv (Shift-JIS, compressed in DATA.DAT) are read by 0x89a98 with
  column names from the pointer table 0xaffbd8 (must stay Japanese, DECISIONS 18).
- Lua OpenGop(name) = 0x2f7b50: sprintf "%s.gop", then 0x313c08("data/gop", file) -> gop manager 0x7a33dc
  (singleton at TOC -0x5e9c) returns a table handle (cached per path).
- Record lookup GetGop 0x2f83a8 -> 0x30d124(handle, record name, field name, &string, &number) -> bool; a miss
  only logs "GetGop : レコード名(%s)またはフィールド名(%s)が違います." (debug print 0x32592c), no Lua error.
- SYS_EQCaption native 0x2f96d0 -> 0x308e2c(text) -> 0x3980ac(global(TOC -0x6220)->0x98c, text) (std::string
  building; how/when it clears is untested).
- Voice path: 0x58a6c(buf, size, unit, clip): pilot record = 0xdb468(0xdbff0(unit)), +0x44 = IDSTR ("po_rio"),
  then 0x6fb68(buf, size, idstr, clip, 1, 1) "%s%s/%06d%s"; callers 0x58bf0/0x58d48/0x58e44 then play 0x1caf7c.
- Code cave candidate: file 0xa5ad68-0xa60000 (va 0xa6ad68-0xa70000) after segment 1.
- Lua side (DECISIONS 19): CapVoice in common.lua captions EQVoice calls; tested t19x (field: "Let's do this!",
  "Ahahahahaha. Ufufufufu.").
- Test e2 (2026-12-13): hooking the 5 calls of the sound path parser 0x1c4f38 (in 0x1c6b70, 0x1caa88, 0x1cac50,
  0x1cae9c, 0x1caf7c) with 0x308e2c(path) shows "data/sound/voice/po_rio/002000.at3" etc. in battle at once,
  bottom centre: a caption from the sound layer works and replaces the current one. Script voices (EQVoice,
  ScenarioSpeak) go through the same parser.

### Every route a voice can take (code trace, 2026-12-13)
- All voice files are data/sound/voice/<speaker>/<6 digits>.at3 (14,269, SOUND.DAT); all go through the voice
  player 0x1caf7c. Its 9 callers: 6 direct (0x58bf0/0x58d48/0x58e44 shouts: clip = int16 table loaded at run time,
  event*3 + random 0-2; 0x7089c script queue; 0x10e8fc/0x10e98c operator clips) and 3 through the TOC stub
  0x706f84: 0x4368fc Options voice-volume test (po_rio/000000, path pointer at va 0xa740e4), 0x4bdefc talk scenes
  (data/tbl/talk.tbl, text shown in the talk window), 0x514b9c race sign-up (R_GuideRace_Entry ->
  "data/sound/voice/%s.at3" with pilot 123 = pk_sm1 + "/005200").
- The other path players (0x1cac50 = data/sound/stream_se/..., 0x1c6b70 streams) never get voice paths; the
  function descriptors of 0x1caa88/0x1cae9c/0x1c6b70 are not referenced anywhere.
- Coverage check: every voice clip on the disc has a battle-radio record or a story line, except pk_zm1 (cut),
  3 silent clips and 37 story takes no script plays (158 total).
- Captions do not show on the Options screen (caption layer not drawn in menus): test t21, the volume changed
  and the sample voice path ran, no caption, no crash.
- data/sound/stream_se (DATA2.DAT, 217 sounds + bgm150-162): no speech. Whisper large-v3 on all 217 gave only
  its usual hallucinations; large-v2 on the 22 candidates disagreed on every one; spectrograms of the two "Start!"
  hits (600, 903) show noise bursts. Results work/stream_se/asr, asr2.

### Layouts give the real label boxes (2026-12-13)
- tools/ark.py reads .ark TEXS/TXOS (texture names, rects cut from them); work/ark/rects.pkl = every rect of all 347
  layouts by (folder, texture). The controller labels (opt_text01) had been drawn in boxes measured from the
  picture, a few px off the game's rects, so labels showed cut ("Melee S", "pecial Wpn."); now drawn in the rects
  (pics.label_sheet exact=True). work/mod_tests/rectcheck.py flags text touching a rect's side edge.
- data/effect/tex_ef_loc06.dds = the red out-of-area wall ([戦闘区域外] - NO THROUGH ROAD -), a 3D effect texture
  tinted red by the game; it was outside the first picture audit (data/effect). Translated (pics.py block 12).
- data/locate CSV display names: tools/locate.py (DECISIONS 21).

## Ending movie 320 staff roll (2026-12-13)
- MPEG-2, 8692 frames at 29.97. The roll scrolls up at a constant 2.22972 px per frame from the start to frame
  ~7690 (the same speed over the CG background and the black part); then BANDAI logo (frames ~8065-8180) and the
  card "Produced by 株式会社バンダイナムコゲームス" (text fades in 8184-8210, out 8278-8302, y ~359, x 330-948).
- Background-free roll: darkest value of every point over frames 40 apart, each shifted by 2.22972*n ->
  work/movies/roll320/roll_min.png (roll y = screen y + 2.22972*frame; x = frame x - 280). Lines are on a 30 px grid.
- Speech recognition hallucinates on music ("ご視聴ありがとうございました" etc.); filtered audio (highpass 250,
  lowpass 3800, dynaudnorm, mono 16 kHz) and several models are needed before calling a movie speech-free.

## Live subtitles over movies (test 2026-12-14, test_live1, captures/live1*)
- Every Lua-played movie goes through PLAY_FULL_MOVIE (event_general.lua): PrepareAndPlayMovieRecord + WaitMovieScene.
- Test: WaitMovieScene replaced by a loop that counts yields and calls SYS_EQCaption (scratchpad mklivetest.py,
  TEST_LUA_CODE). Result: the loop yields only once (f=1) - the script engine is frozen for the whole movie, so Lua
  cannot time lines during a movie. A caption set just before / at the start of the movie does not show over it
  (prologue 020 watched for 48 s, no text); one set after the movie shows (centre of the screen) - the game's
  caption layer is not drawn while the movie player owns the screen.
- So live movie subtitles would need new program code inside the movie player (cellSail, MovieRenderer_Host/
  Async with LibGcm; CMovieTexture, movie_player.cpp): draw subtitle pictures onto each decoded frame or add our
  own draw calls, timed from the player's clock. -> done, below.

## Live movie subtitles: the program hook (2026-12-14/15, DECISIONS 27; tools/livesub.py, tools/livesub_asm.py)
- Hook: `bl 0x1d3350` at 0x1d3900 inside wrapper 0x1d37c4 (after cellSailGraphicsAdapterGetFrame2, stub 0x8dce8c)
  goes to our code at 0xa6b000 (cave after segment 1). There r4 = picture, r5 coding (3 = YUV 4:2:0 planar:
  U = Y + pitch*H, V = U + pitch/2*H/2), r6 W, r7 H, r8 Y pitch; r31 = wrapper: 0x10/0x14(r31) PTS (90 kHz, first
  picture 90000), (r31)->0x610 = the playing movie's path. Runs on the main thread (stack ~0xd0020700, large).
- Pictures are in main memory (2 buffers, e.g. 0x32151800 and 0x322a3000, 1280*720*1.5 apart) - fast for the PPU.
- Scripts: each movie's subtitle script in its gop_movie record's strComment (developer note, never shown
  - assumed, Gallery not checked), font bank in R_MOVIEANIME_3401's; looked up every picture via GOP_OPEN
  0x313c08 / GOP_GET 0x30d124 (0.02 ms). Format: tools/livesub.py docstring; ending roll 320 = roll320.layout()
  as 118 moving events.
- Cost (RPCS3, measured with a timing bar, LIVESUB_DEBUG=time): normal subtitles well under 1 ms; the ending
  roll (most text on screen) at most 3.8 ms per picture. Real PS3 not measured (assumed 2-4x slower: still within
  a 33 ms movie frame).
- RPCS3 takes the extent of code from the executable SECTIONS, not the segments: code in the cave ran in its
  slow fallback (log "Invalid branch at 0x1d3900 -> 0xa6b000", 66 ms per roll picture). build.py now makes the
  unused section 27 an executable section over the cave (the PS3 loader ignores sections).
- Bug found and fixed: a roll box wholly above the picture had a negative bottom edge; halving it for the chroma
  planes with a logical shift (srwi) made it ~2^31 and the box filled memory far past the picture - an
  intermittent crash in the audio-dispatch thread ~51 s into the roll test (pointer read as 0x80808080 = our
  chroma). Now: boxes wholly outside are skipped, chroma halving uses srawi.
- Tests (test_live1, captures/live1*): opening 013, prologue 020 (new game), lecture SEMI6_1 and the roll
  (LIVESUB_TESTMAP=013.pam=R_MOVIEANIME_3300 over the opening, ~65 s, twice more for the crash) all shown live,
  correctly timed, no crash. The ending movie itself (320) not played in game.
- Changed data on the disc with live subtitles instead of re-made movies: 111.6 MB (was ~8 GB).
