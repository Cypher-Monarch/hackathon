# MuseumMate

MuseumMate is a Python-based museum collection and visitor analytics system. It supports a terminal menu and a Streamlit web interface, backed by `data/museum_data.json`.

## Run the terminal menu

```bash
python main.py
# or explicitly
python main.py --menu
```

## Run the web interface

Install the web dependencies once:

```bash
python -m pip install -r requirements.txt
```

Then launch:

```bash
python main.py --web
```

The Streamlit server binds to `127.0.0.1:42069` (open <http://127.0.0.1:42069>). Stop it with `Ctrl+C`.

## Features

- Collection catalogue, galleries, exhibitions, placements and conservation records
- Visitor registration, ticket issuance and ticket status management
- Guided tour scheduling, capacity validation and bookings
- Attendance, revenue, exhibition and tour analytics
- CSV import/export and JSON database backup

All changes are saved to `data/museum_data.json`. CSV exports are written to `data/`.

## Design notes

The web interface follows Material 3 Expressive-inspired principles: clear visual hierarchy, expressive tonal color, contrasting rounded shapes, grouped surfaces and restrained motion. Streamlit is used for the application UI; the visual styling is implemented with CSS.

### Optional Electroharmonix display font

The interface uses JetBrains Mono as its primary typeface. Electroharmonix is reserved for the small hero eyebrow/brand accent. To enable it, place the WOFF2 webfont at `assets/Electroharmonix.woff2`. The font is released under CC0 by Typodermic Fonts; the official download is available from <https://typodermicfonts.com/public-domain/>. Without the file, the app safely falls back to JetBrains Mono.
