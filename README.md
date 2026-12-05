# our-torontonews-media — daily funny-Toronto Reel pipeline

Media host + build pipeline for the Instagram Reels of @our_torontonews (posted through Buffer).
Local working copy: `/workspace/our-torontonews-reels` (box). Public repo: https://github.com/bhavyat81/our-torontonews-media

## Daily steps (concept -> assets -> ffmpeg -> GitHub -> Buffer)
1. **Concept** – one relatable, harmless Toronto joke (weather, TTC delays, Gardiner traffic, raccoons, "5°C = parka" ...).
   Nothing mocking real people, communities or tragedies; no identifiable people; no logos.
   Check facts first (e.g. WeatherForecast for the day's real temperature).
2. **Assets** – find freely licensed photos on Wikimedia Commons (CC0 / CC BY / CC BY-SA / public domain; no NC/ND).
   Search: `https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrsearch=Toronto+fog&gsrnamespace=6&prop=imageinfo&iiprop=url|extmetadata`.
   Add a line per photo to `assets.tsv` (file, url, author, license, page) and to `CREDITS.md`.
3. **Spec** – write `specs/YYYY-MM-DD-slug.tsv` (TAB separated: image, seconds, label, headline with `\n`, dim 0-0.8).
   5 scenes of ~3-3.5 s -> 15-20 s. Optional `#cover_at=<seconds>` line picks the cover frame.
4. **Build (local, to review)** – `bash fetch_assets.sh && ./make_reel.sh specs/<name>.tsv reels/<name>.mp4 reels/<name>-cover.jpg`
   -> 1080x1920, 30 fps, H.264 + silent AAC, ~5 MB. Extract frames (`ffmpeg -ss T -i x.mp4 -frames:v 1 f.png`) and LOOK at them:
   spelling, text inside safe margins (y 300-1500, x 90-990), no identifiable faces.
5. **Commit to GitHub** – the GitHub connector can only push TEXT, so don't push the mp4 from the box. Push the new spec / assets.tsv / script
   changes (`push_files`) to `main`; the GitHub Action `build-reel` (.github/workflows/build-reel.yml) fetches the photos + font,
   runs `make_reel.sh` for every spec without an mp4, and commits `reels/<name>.mp4` + `reels/<name>-cover.jpg`.
   Poll `get_file_contents`/curl until `https://raw.githubusercontent.com/bhavyat81/our-torontonews-media/main/reels/<name>.mp4`
   returns `200 content-type: video/mp4` with the right size; download it and re-check frames.
6. **Buffer reel post** – `create_post` on Instagram channel `6b0aaff78541f09ecbd18419` (org `6b0aa27354c2c2e547be5dc9`):
   ```json
   {"channelId":"6b0aaff78541f09ecbd18419","schedulingType":"automatic","mode":"shareNow",
    "text":"<caption + credits + 15-25 hashtags>",
    "assets":[{"video":{"url":"<raw.githubusercontent URL>","metadata":{"thumbnailOffset":11500}}}],
    "metadata":{"instagram":{"type":"reel","shouldShareToFeed":true,"geolocation":{"text":"Toronto, Ontario"}}}}
   ```
   Then `get_post` until `status` = `sent`, and read the Instagram permalink from it.
7. Relay the Instagram link to the owner. Caption must carry `Photo:` credits for CC BY / BY-SA photos (see CREDITS.md).

## Files
- `make_reel.sh` – ffmpeg builder (Ken-Burns zoom + auto-sized bold captions, Barlow Condensed Bold, SIL OFL).
- `fetch_assets.sh` – downloads font + Commons photos listed in `assets.tsv`.
- `specs/` – one TSV per reel. `reels/` – built mp4s + covers. `CREDITS.md` – photo licences.

## Notes from the first run (2026-12-05)
- First reel: https://www.instagram.com/reel/Dgj1HSABA4e/ (Buffer post 6b13c863a9e9f3efc015f717, status `sent` ~1 min after `shareNow`).
- raw.githubusercontent.com serves the mp4 as `content-type: application/octet-stream`; Buffer still accepted it (detected video/mp4, h264, 17 s).
- Buffer saves `geolocation` as null for text-only locations (needs an Instagram location id) – the post still publishes fine.
- The first Action run failed on a wrong ffmpeg URL; fixed (BtbN `ffmpeg-master-latest-linux64-gpl`). Build takes ~1 min.
- Workflow only builds specs that have no mp4 yet, so re-pushing is safe. To rebuild one, delete its mp4 in `reels/` and push, or run the workflow manually.
