# Macross 30: Voices across the Galaxy (PlayStation 3) — English Translation

An English fan translation of *Macross 30: Ginga o Tsunagu Utagoe* (マクロス30 銀河を繋ぐ歌声, Bandai Namco Games /
ARTDINK 2013, BLJS-10184) for the Sony PlayStation 3, by **shadwolf-labs**. The 30th-anniversary Macross
crossover: an open-world flight action RPG on the planet Ouroboros, with the casts of *Macross*, *Macross 7*,
*Macross Plus*, *Macross Zero* and *Macross Frontier*.

**Current version: 1.1**, with the official updates 1.01 and 1.02 built in. Download it from
[Releases](../../releases/latest).

## Screenshots

![Title screen](screenshots/title.png)
![Prologue movie](screenshots/movie.png)
![Difficulty](screenshots/difficulty.png)
![Save data](screenshots/save.png)

## Translated

- The title screen with "Translation by shadwolf-labs"; the game's name in the PS3 menu; the save data
- The whole story: every line of dialogue and narration, speaker names, quests, the quest board, chapter cards
- Menus and screens: items, the hangar (Valkyries and parts), pilots, place names, the system screens, the
  encyclopedia
- Battle text and banners, and English captions for the voiced battle chatter and the voices that play without text
- Words painted into pictures (the title logo's subtitle, loading pictures, quest and chapter cards)
- Movies: English subtitles for all spoken dialogue in the anime movies and the 30 "Macross Super-Dimension
  Seminar!!" lectures, their on-screen captions, the opening's title caption and the ending staff roll.
  The subtitles are drawn by the game over the original movies (the movies themselves are not changed), so the
  patch stays small.

Names follow the official English spellings of each Macross series (Hikaru Ichijyo, Lynn Minmay, Basara Nekki,
Ranka Lee, Sheryl Nome ...); the hero is Rion Sakaki. Song lyrics are not subtitled.

## New in 1.1

- **The official updates 1.01 and 1.02 are built in**, in English. They fix bugs, animations and models, and raise the
  power of grenades and bombs. Installing them separately used to bring parts of the Japanese text back.
- Plays on a real PlayStation 3 (custom firmware), tested by us.
- Your PC now puts the English disc image together from your own files. The download holds only the translation: none of
  the game's program and none of the official update files.

## What you need

- **Your disc image**, the Redump dump ([redump.org disc 98430](http://redump.org/disc/98430/), BLJS-10184), decrypted with
  its disc key `0F2763C6799F47F6ED67CCF57637447B` (from the Redump page), for example with PS3Dec:

  | 16,317,612,032 bytes | CRC32 | MD5 | SHA-1 |
  |---|---|---|---|
  | as dumped | EEC076F4 | ddbc772d6a245aa2be6463000fd9f1e0 | 399dd7cdfa1d17c984716fb993f8c26874d8b151 |
  | **decrypted** | D4308B4E | 89e8e3665b598b92faeb47da65ab8a63 | 85c3b4df3a9121ebf2cf2d1461273bdd2758e535 |

- **The two official updates**, free from Sony's server:
  [1.01](http://b0.ww.np.dl.playstation.net/tppkg/np/BLJS10184/BLJS10184_T1/5e55f368dbbc7151/JP0700-BLJS10184_00-MACROSS30PATCH01-A0101-V0100-PE.pkg)
  (87 MB) and
  [1.02](http://b0.ww.np.dl.playstation.net/tppkg/np/BLJS10184/BLJS10184_T1/5e55f368dbbc7151/JP0700-BLJS10184_00-MACROSS30PATCH02-A0102-V0100-PE.pkg)
  (12 MB). If your browser warns about the download, that is because Sony's links are plain http.
- **[RPCS3](https://rpcs3.net)**, to unpack the updates, even if you play on a PS3.

## Making the English disc image

First, in RPCS3:

1. **File > Install Packages**: install 1.01 (PATCH01), then 1.02 (PATCH02).
2. **Utilities > Decrypt PS3 Binaries**: pick `dev_hdd0\game\BLJS10184\USRDIR\EBOOT.BIN` in your RPCS3 folder. This makes
   `EBOOT.elf`.

Then choose one way. Both give the same image.

**The easy way (Windows, 16.4 GB free):** `Macross.30.English.v1.1.zip`

3. Unzip it. Copy the whole `BLJS10184` folder from RPCS3's `dev_hdd0\game` next to the `.bat` file.
4. Drag your disc image onto **Build Macross 30 English.bat**. After several minutes you have
   `Macross 30 English v1.1.iso`. The script checks everything, says what is wrong if something is, and never changes
   your own files.

**The manual way (Windows, Linux, macOS, 33 GB free):** `Macross.30.English.v1.1.manual.zip`

3. Join your files into one with a single command, then apply the patch to it with
   [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or xdelta3. The steps are in
   [READ ME - manual.txt](kit/READ%20ME%20-%20manual.txt).

The finished image: 16,317,612,032 bytes, MD5 `87416c65247f4f6302e5baa92b399fc7`.

## Before you play

- **On the PS3** (custom firmware or HEN) delete the Macross 30 entries in Game > Game Data Utility: installed updates, and
  game data from the Japanese disc, which would otherwise keep being used. Do not touch your saves.
- **Do not install the official updates on the PS3.** They are already in the image.
- **In RPCS3** remove the installed update before playing (`dev_hdd0\game\BLJS10184`, and `BLJS10184_INSTALL` if the
  Japanese disc was played).
- Do not use this image to update a console's system software: part of the old firmware file on the disc made room for
  the updates.

## If a link no longer works

It does not matter where a file comes from or which program made it, as long as it is exactly the right one.

| File | Bytes | MD5 | SHA-1 |
|---|---|---|---|
| `JP0700-BLJS10184_00-MACROSS30PATCH01-A0101-V0100-PE.pkg` | 87,236,576 | e6cbf89571286ade16dc5f4bf4526cca | 2265ce182d254b4b5415696a56467a9b0b40dbb2 |
| `JP0700-BLJS10184_00-MACROSS30PATCH02-A0102-V0100-PE.pkg` | 12,157,664 | f6b14d3e89ef5e30920eb4ed70be2075 | 539bdd81f2ad87f892045b1167e8d5edc7ee0f5d |

Search for the file name and compare the checksum. From these, four files are used, whichever PS3 tool unpacks them:

| File | Bytes | MD5 |
|---|---|---|
| `EBOOT.elf` (1.02's program, decrypted) | 12,100,904 | 46347a48e41359733b628a8ef8b09078 |
| `data_patch.dat` (1.01) | 70,383,616 | 4a7bdc0af754464c92e786746cf7771c |
| `pack_patch.idx` (1.01) | 2,865 | 57a340123aaf6a5036110dc6facdd0f0 |
| `sound_patch.dat` (1.01) | 4,692,240 | e806bf62872cd33da5fff5388a84d245 |

## Known limitations

- Tested in RPCS3 and on a PlayStation 3 with custom firmware, but not played through on the console, and not tested with
  HEN: reports are very welcome.
- Logos, kanji emblems painted on the mecha, and signs drawn in the 3D world stay as drawn.
- Song lyrics are not subtitled (by design).

Reports are welcome in [Issues](../../issues).

## Building from source

The tools in [`tools/`](tools/) rebuild the translation from your own copy of the game (Python 3, Pillow,
numpy, openpyxl; ffmpeg for the movie work). No game data is included in this repository, and the files that
hold the game's Japanese lines (movie and lecture transcripts) are not included either. Put the decrypted
`.iso` in the project folder and extract it into `work/` as described in [`NOTES.md`](NOTES.md);
`python -X utf8 tools/mkluacode.py` makes `tools/lua_code.json` from your own copy of the game's scripts, and the finished
movie subtitles are in [`script/en/movie_subs/`](script/en/movie_subs/) (copy them to `work/movies/subs/`, then run
`tools/livesub.py`). `LIVESUB=1 NO_MOVIES=1 python -X utf8 tools/build.py NAME` builds `test_NAME/M30_NAME.iso`, that is
version 1.0. `tools/update_build.py`, `update_disc.py`, `release11.py` and `release11_manual.py` add the official updates and
make the 1.1 downloads (docs/DECISIONS.md, 28-31); the script players run is in [`kit/`](kit/).

## Reusing this project

Translating the game into another language? You are welcome to use this project, as long as it is not for money.

- **The code we wrote** (`tools/`, `kit/`): use it, change it and share it for any non-commercial purpose, keeping the notice in
  the licence ([PolyForm Noncommercial 1.0.0](LICENSE.md)).
- **Our English text** (`script/`): use it as the basis for other free fan translations, with credit to shadwolf-labs.

Selling any of it, or anything made with it, is not allowed. None of this covers the game itself, which belongs to its
owners: please don't share its files.

## Credits

Translation and hacking: shadwolf-labs.
