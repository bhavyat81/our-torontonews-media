# our-torontonews-media — daily funny-Toronto meme Reel pipeline

Media host + build pipeline for the Instagram Reels of @our_torontonews (posted through Buffer).
Local working copy: `/workspace/our-torontonews-reels` (box). Public repo: https://github.com/bhavyat81/our-torontonews-media

## Owner rules (Dec 5 feedback: "delete credits ... wordings, images suck! do better")
- **NO credits anywhere** – no "Photo/Video:" line in the caption, nothing in the video. So NO CC-BY/BY-SA photos.
  Visuals come only from **cursor.studio GenerateVideo** clips.
- **Meme wording**: native Instagram meme style, lowercase-casual, short, relatable, actually funny to a Torontonian.
  Hook in the first 1.5 s ("pov:", "me vs", "nobody: / toronto raccoons:", "city: ... / toronto raccoons:").
  Max ~8 words per screen, big bold white text with black stroke, centred, top 250 px and bottom 400 px clear.
  Spell-check every screen. No emoji inside the video (font can't render them) – emoji go in the caption.
- One concept per reel, 8-15 s, fast cuts (3-4 shots of 3-4.5 s). Quality over quantity.
- Nothing mocking real people, communities, ethnicities or tragedies; no identifiable people; no brand logos.

## Sound (required on every reel – owner, Dec 5: "add sound, much better and relevant")
- Every reel gets **one background track + 3-6 SFX timed to the beats**. Licence: **CC0 / public domain or Pixabay Content
  License only**. Never copyrighted pop songs. Never put sound credits in the caption; record them in `sounds/LICENSES.tsv`.
- **Vetted library on the box**: `/workspace/our-torontonews-reels/sounds/` (mp3 files are box-only; `sounds/LICENSES.tsv` is in
  the repo). Each entry was checked on its Freesound page (shows "Creative Commons 0", publicdomain/zero/1.0).
  Music: `music_private_eye_comedy` (sneaky pizzicato/tuba spoof, stings at 2.35 s & 6.65 s), `music_numskull_dumb_comedy`
  (silly cartoon loop), `music_cute_happy_beat` (quirky electronic), `music_chiptune_happy` (8-bit), `music_goofy_song`.
  SFX: record scratch, sad trombone, bruh (x2), whoosh (x2), car horn (stuck driver), honking traffic, crowd laugh, winter wind.
- **Adding new sounds**: `./fs_search.sh "sad trombone"` (Freesound search filtered to CC0) -> `./fs_get.sh <sound page url> <name>`
  (refuses anything not CC0, downloads the HQ preview mp3 to `sounds/`, appends to `sounds/LICENSES.tsv`).
  Pixabay pages block scripted fetches; only use a Pixabay track if its page was opened and shows the Pixabay Content License.
- **Vetting**: `venv-whisper/bin/python transcribe.py <files>` (faster-whisper "base") – music must have no lyrics/garbled speech;
  GenerateVideo clip audio may be kept as a low bed (`CLIPAUDIO -28`) only if it has no speech and sounds like ambience
  (noise-like: spectral flatness > ~0.1; see the numpy check used on Dec 5).
- **Timing**: find the music's accents (energy envelope / onsets with numpy) and put cuts and text changes on them; it's fine to
  edit the track into parts with two `MUSIC` lines so stings land on cuts. Typical: whoosh/record scratch on the hook cut,
  "bruh" on the absurd beat, sad trombone (or crowd laugh) on the punchline, ambience SFX (horns, wind) low.
- **Mix**: music ≈ -18 LUFS, SFX -12…-17 (horns/ambience -21), clip bed -28; the builder normalises each source, mixes, then
  2-pass loudnorm to **-14 LUFS integrated, true peak ≤ -1.5 dBTP** (+ limiter). Check:
  `ffmpeg -i reel.mp4 -af ebur128=peak=true -f null -` (I ≈ -14, Peak ≤ -1) and `volumedetect` (max_volume < 0).

## Daily steps
1. **Concept** – pick the single funniest idea (raccoons vs green bins, TTC delays, Gardiner traffic, 5°C parka/shorts weather,
   condo cranes, "line at the new brunch spot", etc.). Write the screens first; ask "would a Toronto meme page post this?"
2. **Clips** – GenerateVideo (read its schema first), text-to-video, `aspect_ratio: "9:16"`, `resolution: "1080p"`, `duration: 5`.
   Prompt: "Realistic smartphone footage, vertical ... (scene) ... handheld phone camera, natural light, documentary realism,
   no people / no identifiable faces, no text, no logos". Copy outputs to `clips/`.
   Review: extract 4 frames per clip (`ffmpeg -ss T -i clip.mp4 -frames:v 1 -vf scale=270:-2 f.png`, hstack) and LOOK.
   Regenerate anything AI-weird (extra limbs, melted paws, gibberish text/logos). Trim around bad moments (e.g. a logo appearing late).
   Generated clips carry their own audio – only use it via `CLIPAUDIO` after vetting (see Sound).
3. **Spec** – `meme-specs/YYYY-MM-DD-slug.tsv`:
   ```
   CLIP	clips/r1.mp4	0.3	3.4
   TEXT	0	1.9	270	city: "new bins are\nraccoon-proof"
   TEXT	1.9	3.4	270	toronto raccoons:
   MUSIC	sounds/music_private_eye_comedy.mp3	0	0.1	3.55	-18	0.15
   SFX	sounds/sfx_record_scratch.mp3	3.5	-17	0	0.9
   SFX	sounds/sfx_sad_trombone.mp3	7.95	-13
   CLIPAUDIO	-28
   COVER	9.0
   ```
   Full format in the docstring of `make_meme_reel.py` (CLIP can take a 5th column = freeze-frame hold seconds).
   (TEXT times are relative to the shot; y = top of the text block, 260-1300; place text over sky/background, not faces.)
4. **Build** – `./make_reel.sh meme-specs/<name>.tsv reels/<name>.mp4 reels/<name>-cover.jpg`
   -> ~5 MB reel + cover, and `upload/<file>.b64.partNN` chunks. Extract frames from the FINAL mp4 and look again
   (spelling, text size, safe zone, cover = funniest frame).
5. **Commit to GitHub** – the GitHub connector only pushes text, so push the base64 chunks with `push_files`
   (max 4 `$file:` args per call). Push every chunk EXCEPT `.part00` of the mp4 first, then push the mp4 `.part00` last
   (the Action decodes a file as soon as its part00 exists). Also push the spec. The `build-reel` Action
   (.github/workflows/build-reel.yml) decodes `upload/<file>.b64.part*` -> `reels/<file>`, removes the chunks and commits.
   Check: `curl -sIL https://raw.githubusercontent.com/bhavyat81/our-torontonews-media/main/reels/<name>.mp4` -> 200 and the
   exact byte size of the local file; download it and `cmp` with the local mp4.
6. **Buffer reel post** – `create_post` on Instagram channel `6b0aaff78541f09ecbd18419` (org `6b0aa27354c2c2e547be5dc9`):
   ```json
   {"channelId":"6b0aaff78541f09ecbd18419","schedulingType":"automatic","mode":"shareNow",
    "text":"<one funny line> + <tag the friend who...> + 15-25 hashtags (no credits)",
    "assets":[{"video":{"url":"<raw.githubusercontent URL>","metadata":{"thumbnailOffset":<cover ms>}}}],
    "metadata":{"instagram":{"type":"reel","shouldShareToFeed":true,"geolocation":{"text":"Toronto, Ontario"}}}}
   ```
   `get_post` until `status` = `sent`; the Instagram link is in `externalLink`. Relay it to the owner.
   Hashtags: #TorontoNews #GTAnews #Toronto #the6ix #TorontoLife #TorontoMemes #TorontoFunny #TorontoReels #Ontario #GTA #TTC + topic tags.

## Files
- `make_reel.sh` – current builder (wraps `make_meme_reel.py`, re-encodes, writes upload chunks).
- `make_meme_reel.py` – clips + timed captions (Poppins ExtraBold, SIL OFL; auto-sized; subtle push-in) + music/SFX mix + loudnorm.
- `fs_search.sh`, `fs_get.sh` – find/verify/download CC0 sounds. `transcribe.py` – speech check (venv-whisper on the box).
- `sounds/LICENSES.tsv` – licence record for every sound used.
- `meme-specs/` – one TSV per meme reel. `reels/` – built mp4s + covers. `clips/` (box only) – GenerateVideo clips.
- Legacy (don't use – needs photo credits): `make_reel_photos.sh`, `fetch_assets.sh`, `assets.tsv`, `specs/`, `CREDITS.md`.

## Notes
- raw.githubusercontent.com serves mp4 as `application/octet-stream`; Buffer accepts it.
- push_files from a TS cell: call args limit is 1 MB -> split mp4 base64 into 847000-byte parts (`base64 f.mp4 | split -b 847000 -d -a 2 - upload/f.mp4.b64.part`), push ONE part per call, part00 last.
- Push upload chunks only after the previous Action run finished (the workflow now has a concurrency group + `git pull --rebase` before pushing).
- Buffer stores text-only `geolocation` as null (needs an Instagram location id); posts still publish.
- Reels so far: 2026-12-05 December weather (photos, owner disliked) https://www.instagram.com/reel/Dgj1HSABA4e/ ;
  2026-12-05 raccoon-proof bin (GenerateVideo meme, silent) https://www.instagram.com/reel/Dgj2wahSNUV/ (owner: blowing up);
  2026-12-05 first-snow drivers (meme + music/SFX, -13.8 LUFS) https://www.instagram.com/reel/Dgj-KuKRddK/
  2026-12-06 lost in the PATH https://www.instagram.com/reel/Dgp3A9wqTG_/ ; 2026-12-06 raccoons vs christmas https://www.instagram.com/reel/Dgp4QmjTmZM/ ;
  2026-12-08 december patio season ("forecast: +5°C" -> "toronto:" / patio / "it's basically spring" / "toronto weather 20 mins later:" squall)
  https://www.instagram.com/reel/DgsY3driptw/ (Buffer 6b182a1fd136b16f6384e0dd, 12.55 s, -13.9 LUFS).
  2026-12-08 evening battle of the QEW (PWHL Sceptres home opener vs Hamilton Havoc, 7pm: "pov: leaving hamilton at 5:30 for the
  7pm game" / "the QEW at 5:31:" / "the gardiner:" -> "still the gardiner:" / "made it for the 3rd period"; music_chiptune_happy)
  https://www.instagram.com/reel/DgtJ1oGogFo/ (Buffer 6b188e86714dca048f7eb050, 12.5 s, -13.8 LUFS).
- Keep reels ~7 MB: if make_reel.sh output is >8 MB, re-encode the final mp4 with `-crf 27` (Dec 8: 12.5 MB -> 7.0 MB, 11 chunks).
  Re-split for push with `base64 -w 0 f.mp4 | split -b 847000 -d -a 2 - upload/f.mp4.b64.part` (make_reel.sh's own chunks are 2.3 MB, too big for one call).
- Pushing chunks back-to-back can hit "Update is not a fast forward" when the Action commits in between; just retry that push once.
- Buffer `create_post` (Dec 8 evening) now takes assets by id only: first `upload_asset` {organizationId, url (raw.githubusercontent
  URL), name} -> asset id, then `assets:[{"video":{"id":"<asset id>","metadata":{"thumbnailOffset":<ms>}}}]`.
- make_meme_reel.py fix (Dec 8): the shot trim `-t` is now an input option; before, the second output `-t` overrode it, so CLIP
  `hold` never froze (it just played on). Holds now freeze the last trimmed frame as intended.
- Wording: never claim a forecast that isn't real; the "+5°C" hook was the actual Dec 8 forecast high. "°" renders in Poppins ExtraBold.
  2026-12-09 toronto's official bird ("pov: you go birdwatching in toronto" / binocular view -> "omg a rare one!!" crane / "wait... it's a whole
  flock??" skyline cranes / "toronto's official bird" / "they never fly south for winter"; music_private_eye_comedy + birds ambience + camera shutter)
  https://www.instagram.com/reel/DgvBrAxROMt/ (Buffer 6b1983e1820330a936090600, 13.15 s, -13.9 LUFS).
  2026-12-09 evening goose on the path ("pov: you need to get past one goose" / "it's not moving." -> "you're moving." hiss / "it called the whole crew" /
  "toronto geese:" -> "pay no rent. fear no one."; music_numskull_dumb_comedy + new CC0 goose hiss/honks) https://www.instagram.com/reel/DgvuR3dhQce/
  (Buffer 6b19de62c48a8497396204da, 14.0 s, -14.6 LUFS, peak -1.1). make_reel.sh gave 17.5 MB -> re-encoded crf 28 = 8.2 MB (28 chunks of 400000).
- Dec 9: box.shell stdout is capped at ~524 KB, so 847000-byte chunks read via shell got TRUNCATED (Action failed on base64 -d).
  Split with -b 400000 instead and check content length == file size before each push_files. If bad chunks were pushed,
  delete_file the part00 first, then re-push parts 01.. and part00 last.
- GenerateVideo 9:16 "binocular" prompts render a stacked figure-8 vignette; instead generate a plain telephoto shot and overlay
  a single round blurred mask (PIL ellipse r=520 + GaussianBlur 28) with ffmpeg overlay.
- Dec 10: GenerateVideo clips now come out 1056x1920 24fps with an attached mjpeg thumbnail stream; the builder's scale(increase)+crop
  gives 1080x1920 30fps fine. alimiter limit lowered 0.84 -> 0.81 in make_meme_reel.py (AAC encode was overshooting to -1.4 dBTP; now -1.7).
  drawtext auto-size underestimates Poppins width (~0.55*fontsize per char): keep lines <= ~16 chars or the text runs off the edges.
  2026-12-10 toronto fog ("pov: you open the blinds this morning" white fog / "wait..." -> "where'd the cn tower go??" / "toronto at 9am:" ->
  "silent hill dlc" / "toronto by 2pm:" -> "mix of sun and cloud like nothing happened"; private_eye + numskull, new CC0 fog horn) https://www.instagram.com/reel/DgxjkgXhNuR/
  (Buffer 6b1acf83debf858b01a73143, 14.0 s, -14.0 LUFS, TP -1.7, cover 8200 ms "silent hill dlc"; 4 x 400000-byte chunks per push_files call works).
  2026-12-11 toronto squirrels in december ("nobody:" / "toronto squirrels in december:" sprint / "stealing your bagel" -> "it's bulking season" /
  "wrecking your balcony plants" / chonky squirrel "he's not fat." -> "he's insulated."; music_numskull_dumb_comedy from 2.6 (0.8 s beat on cuts) + new CC0
  squirrel chewing (TRP 570988) + boing (sdroliasnick 731262)) https://www.instagram.com/reel/Dg0HuFhQEer/ (Buffer 6b1c1f87b64bd9c0f1d31d27, asset
  6b1c1f7eb38b7d60a2daf9bf, 13.6 s, -14.2 LUFS, TP -1.2, cover 12000 ms; crf 27 = 5.8 MB, 20 x 400000-byte chunks).
  2026-12-11 evening 905 vs condo lights ("the 905 in december:" lit house / "you can see it from space" / "my toronto condo balcony:" ->
  "it's giving festive" / tiny tree "rent ate the lights budget" -> "happy holidays from unit 1407"; new CC0 jingle bells remix + sleigh bells,
  record scratch, wind, bruh, sad trombone, deck the halls bells) https://www.instagram.com/reel/Dg036FLRc8B/ (Buffer 6b1c8262d42c9c6400597e58,
  asset 6b1c825aa1b967204a03cf5e, 14.4 s, -14.0 LUFS, TP -1.7, cover 9500 ms "it's giving festive"; 6.9 MB at crf 23, 24 x 400000-byte chunks).
  2026-12-12 yorkdale parking on a december saturday ("pov: yorkdale on a december saturday" / "lap 1:" / "lap 9:" -> "i live here now" /
  "his lights are on!!" -> "i'm putting my signal on" / open trunk "he's just loading bags" -> "for 25 minutes"; music_private_eye_comedy + record scratch,
  traffic horns, bruh, whoosh, sad trombone, crowd laugh) https://www.instagram.com/reel/Dg2r_OfuIyg/ (Buffer 6b1d6ffb669944ad5fe22ff1, asset
  6b1d6ff80ecf221fa304a98b, 14.4 s, -13.9 LUFS, peak -1.5, cover 12500 ms; crf 27 = 4.6 MB, 16 x 400000-byte chunks).
  2026-12-16 the city plow ("pov: you just shovelled the whole driveway" / "45 mins. my back is gone." / "the city plow at 11pm:" / "my driveway 2 mins later:" ->
  "round 2. i guess." / plow driving off "he does this on purpose" -> "see you at 3am bestie"; music_private_eye_comedy + new CC0 plow pass (kyles 635743) + shovel scrape
  (jobel0092 268056), whoosh, record scratch, sad trombone, bruh, crowd laugh) https://www.instagram.com/reel/DhBtYtVAf79/ (Buffer 6b2314c25124c03760e7f4c6, asset
  6b2314b94b4cae7174dac7ee, 13.7 s, -14.4 LUFS, TP -1.6, cover 12000 ms; crf 27 = 4.8 MB, 16 x 400000-byte chunks).
- Buffer upload_asset also accepts a local `file` (one PUT), but keep hosting on GitHub per the routine.
- 2026-12-30 no snow shovel (record: 0 cm measurable snow Oct-Dec 2026: "pov: you got a new shovel in october" / "this winter is gonna be brutal" / "toronto snow since october:" -> "0 cm. new record btw" / dusty shovel "my snow shovel:" -> "unemployed. on EI now" / blizzard "january:" -> "hold my double double"; music_private_eye_comedy + whoosh, bruh, sad trombone, record scratch, winter wind, crowd laugh) https://www.instagram.com/reel/DhlzbkGIjoh/ (Buffer 6b358edc897ea29066c387ed, asset 6b358ec9d4a4df948b04f999, 13.2 s, -14.7 LUFS, TP -1.7, cover 8000 ms; crf 27 = 7.5 MB, 26 x 400000-byte chunks).
- Run box.shell for make_reel.sh with block_until_ms (it can exceed the default wait and go to background, racing later ffmpeg steps).
