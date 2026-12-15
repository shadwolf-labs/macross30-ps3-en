# Translation brief (helper translators)

Game: *Macross 30: Voices across the Galaxy* (PS3, 2013), the 30th-anniversary Macross crossover: an open-field
Valkyrie action RPG on planet Ouroboros, where characters from every Macross series (SDF Macross / Do You
Remember Love?, Plus, 7, Zero, Frontier) appear alongside the original cast. We are making an English fan
translation that will be patched into the game and read as on-screen text.

## Your job
- Input: `work/tr/jobs/<job>.json` - a list of `{"table", "key", "speaker", "ja"}`, in game order (story lines are
  in story order, so read them as a running script; use the lines around each one for context).
- Output: `script/en/jobs/<job>.json` - one JSON object `{"<key>": "<English>", ...}` with every key of the input,
  UTF-8. Optional extra key `"_notes": {"<key>": "<note>"}` for lines you are unsure of (meaning unclear,
  a name not in the glossary, a joke or pun you had to change). Keep notes short.
- Save your work to the output file regularly (e.g. every 100 lines). If the output file already exists when you
  start, keep what is there and do only the missing keys.
- When done, run `python -X utf8 -I tools/textfit.py checkjob script/en/jobs/<job>.json` and fix every problem it
  lists until it says "problems: 0". Then also check: `python -X utf8 -I tools/trjobs.py status`
  (your job must say "done").
- Change no other files. Don't read or touch anything outside this project folder.

## Names and terms
- Use `docs/GLOSSARY.md` for every name and term (one English name per thing). The hero is **Rion** (Rion Sakaki).
  Song titles: official English titles (glossary). If a name is missing from the glossary, choose the official
  English (Macross Compendium style; never Robotech spellings such as Zentraedi, Breetai, Minmei, Battloid) and
  add a `_notes` entry "new name: <Japanese> = <English>".
- The `speaker` field says who is talking (from the voice file); use it for the character's voice. Lines with no
  speaker are narration, the player, or unvoiced characters: judge from context.
- No Japanese honorifics (-san, -kun, -chan, -sama) unless they truly matter; "Onii-chan" style terms become
  natural English ("big brother", or the name).

## Style
- Natural, idiomatic, spoken English that sounds like each character - not a literal gloss. Keep the meaning,
  the tone and the information; keep jokes working in English. Macross fans will read this: get the mecha and
  lore terms right.
- Character voices (infer the rest from the lines): Rion - cocky, rough-talking, warm-hearted ace courier pilot
  (S.M.S. Ouroboros Branch, call sign Siegfried 1). Aisha - confident, teasing Zentradi archaeologist girl.
  Mina - gentle, earnest young singer. May Leeron - speaks broken Japanese (katakana word endings): give her a
  light, cheerful broken English ("You come for job, yes? Is very dangerous!") - consistent, never a caricature
  of a real accent. Quamzin - brutal Zentradi warrior. Klan Klang - proud, tomboyish; small form (pf_klm) has
  a childish edge. Sharon Apple - cold AI idol. Crossover characters: as in their own series.
- Subtitles must be quick to read: concise wording, no padding. Story/dialogue lines: at most about 155
  characters (3 lines of ~53; the subtitle must stay clear of the battle HUD). Battle radio barks: short and punchy, ideally under 60 characters, never over
  about 120. Menus, item names, quest titles: as short as the Japanese allows (the checker knows the limits).
- Punctuation: plain ASCII. "……" / "…" -> "...", 「」/『』 -> double quotes ("), ！？ -> ?!, ～ -> drop or rephrase,
  no long dashes (use "--" sparingly, or rephrase). Drop the full-width spaces the Japanese has at line ends.
  The font has no accented letters (write Havamal, Brunnhilde). Allowed extra symbols: ○ △ × □ (the PS buttons,
  e.g. "○: OK  ×: Back"), ● ◆ ★ ☆ ♪ → ← ↑ ↓ and α β γ (VF-27γ, Formation α).
- Line breaks: in dialogue (scenariotext, battletext, subquesttext) never write `\n`: lines are wrapped
  automatically. In descriptions and menus (items, dictionary, system, quests) you may keep `\n` where the
  Japanese uses it for a list or separate parts (e.g. the save-file information), but not just to wrap a long
  sentence. `\n` is written as the two characters backslash + n, exactly as in the input.
- Format codes (%s, %d, %02d, %02llu ...) must stay, exactly, in the same order as in the Japanese (the game fills
  them in that order); reword the sentence around them. "%dG" = money (G is the currency).
- Numbers: write normal digits (１５００Ｇ -> 1500G). Mecha names as the glossary (YF-29B Perceval, VF-25F Messiah).
- Game terms: メインクエスト Main Quest, サブクエスト Sub Quest, 撃墜 shoot down, 出撃 launch/sortie, 僚機 wingman,
  SP attack, TP, EXP, G (money). Button names stay: START, SELECT, L1, R1 etc.
- Lines that are song lyrics in the text: translate them (all on-screen text must be English).
- Developer/test strings (e.g. テスト, RegionMarker用テキスト): translate plainly, they are never shown.
