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

## Daily steps
1. **Concept** – pick the single funniest idea (raccoons vs green bins, TTC delays, Gardiner traffic, 5°C parka/shorts weather,
   condo cranes, "line at the new brunch spot", etc.). Write the screens first; ask "would a Toronto meme page post this?"
2. **Clips** – GenerateVideo (read its schema first), text-to-video, `aspect_ratio: "9:16"`, `resolution: "1080p"`, `duration: 5`.
   Prompt: "Realistic smartphone footage, vertical ... (scene) ... handheld phone camera, natural light, documentary realism,
   no people / no identifiable faces, no text, no logos". Copy outputs to `clips/`.
   Review: extract 4 frames per clip (`ffmpeg -ss T -i clip.mp4 -frames:v 1 -vf scale=270:-2 f.png`, hstack) and LOOK.
   Regenerate anything AI-weird (extra limbs, melted paws, gibberish text/logos). Trim around bad moments (e.g. a logo appearing late).
   Generated clips carry an audio track of unknown content – the builder drops it and uses silence.
3. **Spec** – `meme-specs/YYYY-MM-DD-slug.tsv`:
   ```
   CLIP	clips/r1.mp4	0.3	3.4
   TEXT	0	1.9	270	city: "new bins are\nraccoon-proof"
   TEXT	1.9	3.4	270	toronto raccoons:
   COVER	9.0
   ```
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
- `make_meme_reel.py` – clips + timed captions (Poppins ExtraBold, SIL OFL; auto-sized; subtle push-in).
- `meme-specs/` – one TSV per meme reel. `reels/` – built mp4s + covers. `clips/` (box only) – GenerateVideo clips.
- Legacy (don't use – needs photo credits): `make_reel_photos.sh`, `fetch_assets.sh`, `assets.tsv`, `specs/`, `CREDITS.md`.

## Notes
- raw.githubusercontent.com serves mp4 as `application/octet-stream`; Buffer accepts it.
- Push upload chunks only after the previous Action run finished (the workflow now has a concurrency group + `git pull --rebase` before pushing).
- Buffer stores text-only `geolocation` as null (needs an Instagram location id); posts still publish.
- Reels so far: 2026-12-05 December weather (photos, owner disliked) https://www.instagram.com/reel/Dgj1HSABA4e/ ;
  2026-12-05 raccoon-proof bin (GenerateVideo meme) https://www.instagram.com/reel/Dgj2wahSNUV/
