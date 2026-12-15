# Wellness Retreats, Spas & Events Radar site

Built 2026-12-14 for Jay, modeled on the moto trips / Legendary Roads site (https://moto-trips-2027.onrender.com). No voting.

## Weekly rebuild
    cd /workspace/wellness-radar-site
    python3 build_site.py /workspace/wellness-radar/master-list.json
    python3 photos/linkcheck.py index.html listings/*.html > linkcheck.json
    git add index.html listings img robots.txt data/master-list.json linkcheck.json
    git commit -m "Weekly radar update" && git push origin main

The build reads master-list.json and writes index.html, listings/<id>.html, img/listings/<id>.webp and robots.txt at the repo root.
It also saves a copy of the data to data/master-list.json. Detail pages for removed listings are deleted on rebuild.

## Photos
- Choices and credits: photos/photos.json. Candidates: cand/<id>.<tag>.webp (photos/harvest.py = og:image + Commons, photos/extra.py = hand-listed venue images).
- A listing with no confirmed photo gets a captioned "Photo not available" placeholder. Add a candidate, set it in photos/photos.json, and rebuild.
- New listings added by the weekly routine get a placeholder until a photo is chosen.

## Link check (2026-12-14)
All 27 external links resolve. canyonranch.com returns 406, personaltransformation.com 429 and consciousgatherings.nl 202 to curl; these are bot walls, not 404s (Firecrawl loaded the Canyon Ranch and personaltransformation pages).
