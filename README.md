# PRIA Fixed Site Photo Comparison (currently 2018 - 2026)

A static GitHub Pages dashboard for viewing and comparing OCC fixed site photos across **ASRAMP 2018, 2023, and 2026** using an interactive satellite map.

## Features
- **Interactive Satellite Map:** Powered by Leaflet.js and Esri World Imagery, plotting fixed sites across the Pacific Remote Islands Area.
- **Side-by-Side Comparison:** Click any site on the map or sidebar to view 2018, 2023, and 2026 photos together.
- **Availability Indicators:** Mini `18` / `23` / `26` badges in the sidebar show which years have photos for each site at a glance, paired with color-coded map markers (green = 3 years, blue = 2 years, yellow = 1 year).
- **Filtering & Search:** Filter by site ID, island, or required photo years (`Has 2018`, `Has 2023`, `Has 2026`).
- **Automated Metadata Sync:** Site coordinates and island names are pulled directly from the [`esd-occ-sitemap` CSV](https://github.com/LoriLuers-PIFSC/esd-occ-sitemap/blob/main/_data/FY26%20AS%20PRIA%20Fixed%20Sites.csv).

## Repository Structure
```text
pacific-fixed-sites-over-time/
├── index.html          # Static Leaflet map and photo comparison dashboard
├── sites.json          # Generated manifest of site coordinates and photo URLs
├── build_manifest.py   # Scans GCS buckets and rebuilds sites.json
├── requirements.txt    # Python dependencies (google-cloud-storage)
├── .nojekyll           # Disables Jekyll processing on GitHub Pages
└── README.md