# 🌍 Bordle

**Bordle** is a geography-based daily guessing game where players are shown the outline of a mystery country and must guess its **bordering countries**. You have a limited number of attempts to guess them all — one game per day!

![Bordle Screenshot](static/images/bordle_logo.png)

---

## 🎮 Features

- Interactive daily geography challenge
- Starts with sovereign countries and also includes selected separately mapped places: Kosovo, French Guiana, Palestine, and Western Sahara
- Guess bordering countries with dropdown assistance
- Visual map feedback for correct and incorrect guesses
- Hard mode that hides the name of the main country
- End-of-game interactive map with zoom, pan, and color-coded feedback
- Stylish, responsive UI with Tailwind CSS
- State persistence via Flask sessions

---

## 🚀 Getting Started

### 🔧 Requirements

- Python 3.8+
- Flask
- GeoPandas
- Shapely
- Vega / Leaflet (via CDN for map rendering)
- Jinja2 (comes with Flask)

### 📦 Installation

1. **Clone the repository**

bash
git clone https://github.com/chrisbarrott/bordle.git
cd bordle
Install dependencies

We recommend using a virtual environment:

```bash
Copy
Edit
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
Run the game

bash
Copy
Edit
flask run
Then navigate to http://127.0.0.1:5000 in your browser.

### Deployment startup

The app reapplies the Crimea and French Guiana map exceptions automatically before importing services that cache map data, so the existing Render `gunicorn app:app` start command also works. Alternatively, configure the start command as `sh scripts/start_app.sh` to run the generation step explicitly before Gunicorn. Both approaches use the committed GeoJSON files, do not require the ignored Natural Earth shapefile download, and leave already-current map files untouched.

### Offline end-game basemap

The win/loss maps use a locally served Natural Earth 1:50m shaded-relief image, country boundaries, and country-name labels. City labels are intentionally omitted to keep the map readable. The generated files in `static/map_data/` are served by Bordle; players' browsers do not request map tiles from a third-party provider. To rebuild them, download Natural Earth's `SR_50M.zip` from `https://naturalearth.s3.amazonaws.com/50m_raster/SR_50M.zip`, extract its contents into `data/map_source/`, then run `python scripts/build_offline_basemap.py`. Source data is public domain; see [Natural Earth's terms](https://www.naturalearthdata.com/about/terms-of-use/).

🗺️ Data Sources
Country outlines are sourced from Natural Earth.

Border data is computed from spatial overlaps using GeoPandas.

The playable list starts with sovereign countries and includes selected additional places as separate entries when they have their own map shape and border data: Kosovo, French Guiana, Palestine, and Western Sahara. A playable entry is a game/map label, not a judgment about sovereignty or international recognition. Bordle counts land borders represented in its map data; most overseas territories are not separate entries, with French Guiana as a deliberate exception.

Displayed country shapes retain nearby islands and regions that add land borders, including exclaves. Remote island groups that add no land borders are omitted (for example, Hawaii, the Netherlands’ Caribbean islands, and the Galápagos); Alaska remains part of the United States shape. This shape policy is applied after French Guiana is split into its own playable feature.

---

📁 Project Structure
php
Copy
Edit
bordle/
├── app.py                      # Flask application
├── static/
│   ├── images/                 # Logo and static images
│   ├── map_data/
│   │   └── border_map.json     # Country border relationships
│   └── css/
│       └── styles.css           # Custom CSS (uses Tailwind base)
├── templates/
│   ├── index.html              # Main game UI
│   └── components/             # Reusable UI modals (win/fail/stats)
├── data/
│   └── countries_shapes.json   # GeoJSON country shapes
├── game_logic.py               # Core game state and processing
└── generate_border_map.py      # Script to generate `border_map.json`'

---
 How It Works
A country is randomly selected each day.

Players must guess bordering countries using a dropdown.

Each guess is checked against spatial border data.

Map updates show correct (green) and incorrect (red) guesses.

A Leaflet map is shown at game end with interactivity and labels.

---
💡 Customization
You can:

Add a database to track user stats.

Add continent-based filters.

Introduce sea/river border challenges (experimental).

Track streaks and leaderboards.

---
🙌 Acknowledgements
Natural Earth for world map data.

GeoPandas and Shapely for spatial analysis.

Leaflet.js for interactive mapping.

Inspired by Wordle.

## Database Backups

Daily Postgres backups are configured via GitHub Actions.

See `docs/POSTGRES_BACKUPS.md` for setup, secrets, retention, and restore instructions.


