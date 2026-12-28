# Macross 30: Voices across the Galaxy (PlayStation 3) — English Translation

An English fan translation of *Macross 30: Ginga o Tsunagu Utagoe* (マクロス30 銀河を繋ぐ歌声, Bandai Namco Games /
ARTDINK 2013, BLJS-10184) for the Sony PlayStation 3, by **shadwolf-labs**. The 30th-anniversary Macross
crossover: an open-world flight action RPG on the planet Ouroboros, with the casts of *Macross*, *Macross 7*,
*Macross Plus*, *Macross Zero* and *Macross Frontier*.

**Current version: 1.0.** Download it from [Releases](../../releases/latest).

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

## Patching

The patch applies to the **decrypted** disc image (BLJS-10184, 16,317,612,032 bytes).

1. Your `.iso` should be the Redump dump ([redump.org disc 98430](http://redump.org/disc/98430/)):

   | CRC32 | MD5 | SHA-1 |
   |---|---|---|
   | EEC076F4 | ddbc772d6a245aa2be6463000fd9f1e0 | 399dd7cdfa1d17c984716fb993f8c26874d8b151 |

   Decrypt it with its disc key (`0F2763C6799F47F6ED67CCF57637447B`, from the Redump page), for example with
   PS3Dec. Decrypted, it must be:

   | CRC32 | MD5 | SHA-1 |
   |---|---|---|
   | D4308B4E | 89e8e3665b598b92faeb47da65ab8a63 | 85c3b4df3a9121ebf2cf2d1461273bdd2758e535 |

2. Apply `Macross.30.English.v1.0.xdelta` to the decrypted image with
   [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or another xdelta patcher. The patch refuses
   a file that is not the right image. Patched (same size):

   | CRC32 | MD5 | SHA-1 |
   |---|---|---|
   | E4A23DF4 | bdb44b0d51f4e66813c6f5c47e0940d2 | 46aa9a113bbccee592cdc16f880c87c0c2be4718 |

Play the patched image the usual way on a PlayStation 3 with custom firmware or HEN, or in RPCS3. The game's
data files and its program (text, and the movie subtitles) change; the movies and the disc layout stay the
original's. The changed program is fake-signed, as patched games usually are.

## Before you play: game data and official updates

- **Delete any Macross 30 game data already on the console** (XMB: Game > Game Data Utility; not your saves). On
  first boot the game copies about 4.8 GB from the disc to the hard drive and reads that copy from then on. If the
  Japanese disc was played first, the old Japanese copy keeps being used after patching.
- **Do not install the official 1.01 / 1.02 updates with this version of the patch.** An update runs from the hard
  drive in place of files on the disc, so it overrides parts of the translation. If one is already installed,
  delete it in the same place. Support for the updates is being looked into.

## Known limitations

- Not compatible with the official 1.01 / 1.02 updates yet (see above).
- Tested in RPCS3. Not yet tested on a real PlayStation 3: reports are very welcome.
- Logos, kanji emblems painted on the mecha, and signs drawn in the 3D world stay as drawn.
- Song lyrics are not subtitled (by design).

Reports are welcome in [Issues](../../issues).

## Building from source

The tools in [`tools/`](tools/) rebuild the translation from your own copy of the game (Python 3, Pillow,
numpy, openpyxl; ffmpeg for the movie work). No game data is included in this repository, and the files that
hold the game's Japanese lines (movie and lecture transcripts) are not included either. Put the decrypted
`.iso` in the project folder and extract it into `work/` as described in [`NOTES.md`](NOTES.md);
`LIVESUB=1 NO_MOVIES=1 python -X utf8 tools/build.py NAME` builds `test_NAME/M30_NAME.iso`, and
`python -X utf8 tools/release.py v1.0 --disc test_NAME/M30_NAME.iso` makes the patch in `work/release/`.

## Credits

Translation and hacking: shadwolf-labs.
