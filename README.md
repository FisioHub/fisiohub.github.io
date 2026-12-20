# Fisio Hub Lugano — Static Website

Static bilingual (Italian / English) website for **FisioHub SA** (Lugano), hosted on GitHub Pages at **https://fisiohub.ch/** (`CNAME` in repo root).

Built with zero-dependency **HTML5 + Vanilla CSS + Vanilla JS** and a Python static site generator ([`build.py`](build.py)) that generates all pages and legacy URL redirects from shared templates and language content modules.

> **Important:** Do not hand-edit the generated HTML files (`*.html`, `en/*.html`, `project/*.html`). Edit `build.py`, `content/<lang>/*.py`, `css/styles.css`, or `js/main.js`, then run `python3 build.py`.

---

## Project Structure

```text
.
├── CNAME                 # Custom domain for GitHub Pages (fisiohub.ch)
├── .nojekyll             # Serves static files directly on GitHub Pages (skips Jekyll)
├── build.py              # Generator: config, photo maps, templates, redirects
├── sync_instagram.py     # Syncs Instagram posts via Meta Graph API (used by GitHub Action)
├── check_parity.py       # Verifies content/en/<mod>.py matches content/it/<mod>.py
├── .github/workflows/
│   └── sync-instagram.yml # Daily scheduled sync of new Instagram posts
├── content/
│   ├── insta_posts.json  # Self-hosted Instagram feed manifest
│   ├── it/               # Italian text (source of truth)
│   └── en/               # English translation (must mirror content/it/)
│       ├── ui.py         #   Navigation, buttons, headings, banners, page titles
│       ├── hub.py        #   Studio overview and approach
│       ├── services.py   #   Services
│       ├── conditions.py #   Conditions treated
│       ├── tools.py      #   Equipment
│       ├── team.py       #   Team bios, credentials glossary, team banner
│       └── privacy.py    #   Privacy policy sections (Swiss nLPD)
├── css/styles.css        # Global styles
├── js/main.js            # Mobile menu, IT/EN language switch, sticky header
├── assets/               # Images, logos, fonts, video
├── index.html            # Generated Italian pages (root)
├── hub.html
├── servizi.html
├── cosa-trattiamo.html
├── team.html
├── insta.html
├── contatti.html
├── privacy.html
├── en/                   # Generated English mirror of the 8 pages above
└── terapie.html, dove.html, <team>.html, project/*.html
                          # Generated redirect pages for legacy URLs
```

---

## Bilingual Architecture

- Italian (`it`, default) pages live at the repo root; English (`en`) pages live under `en/` with identical filenames.
- The **IT / EN** switch in `js/main.js` maps each page to its counterpart while preserving the current `#hash`.
- Every generated page includes `hreflang` links (`it`, `en`, `x-default`) built from `SITE_CONFIG["site_url"]` (`https://fisiohub.ch/`).

---

## Maintenance Workflow

1. **Shared config, media maps, and redirects** — edit [`build.py`](build.py):
   - `SITE_CONFIG`: `site_url`, address, phone (`phone_display` / `phone_intl`), email, `booking_url`, Google Maps URLs, `nav_items`.
   - `STUDIO_PHOTOS`, `TOOL_PHOTOS`, `SERVICE_PHOTOS`: asset paths for studio, equipment, and service imagery.
   - `REDIRECTS`: legacy URL → target URL redirect map.
2. **Page text** — update the matching entry in **both** `content/it/<module>.py` and `content/en/<module>.py`.
3. **Check translation parity** after editing any content module (`ui`, `hub`, `services`, `conditions`, `tools`, `team`, `privacy`):
   ```bash
   python3 check_parity.py <module>
   ```
4. **Regenerate all HTML files**:
   ```bash
   python3 build.py
   ```
5. **Preview locally**:
   ```bash
   python3 -m http.server 8080
   ```
   Open `http://localhost:8080` in a browser.
