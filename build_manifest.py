import csv
import io
import json
import urllib.request
from google.cloud import storage

BUCKET_NAME = "nmfs_odp_pifsc"
BASE_2018 = "PIFSC/ESD/ARP/Fixed_Sites_Projects/occ_map_maker/PRIA_ASRAMP2018_FIXED_photos/Site_photos/"
BASE_2023 = "PIFSC/ESD/ARP/Fixed_Sites_Projects/occ_map_maker/PRIA_ASRAMP2023_FIXED_photos/Site_photos/"
BASE_2026 = "PIFSC/ESD/ARP/Fixed_Sites_Projects/occ_map_maker/PRIA_ASRAMP2026_FIXED_photos/Site_Photos/"
PUBLIC_URL_BASE = f"https://storage.googleapis.com/{BUCKET_NAME}/"

# Raw GitHub CSV URL
GITHUB_CSV_URL = (
    "https://raw.githubusercontent.com/LoriLuers-PIFSC/esd-occ-sitemap/"
    "main/_data/FY26%20AS%20PRIA%20Fixed%20Sites.csv"
)


def pick_col(row, candidates):
    """Case-insensitive lookup for the first matching column name."""
    lower_map = {k.strip().lower(): v for k, v in row.items() if k is not None}
    for name in candidates:
        val = lower_map.get(name.lower())
        if val not in (None, ""):
            return val.strip()
    return None


def load_metadata_from_github(url):
    """Downloads the CSV from GitHub and parses site coordinates."""
    print(f"Fetching site metadata from:\n  {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "python-manifest-builder"})
    with urllib.request.urlopen(req) as resp:
        text = resp.read().decode("utf-8-sig")  # handles BOM if present

    reader = csv.DictReader(io.StringIO(text))
    print("Detected CSV columns:", reader.fieldnames)

    metadata = {}
    for row in reader:
        site_id = pick_col(row, ["occ_siteid", "site_id", "site", "siteid", "occ_site", "name"])
        lat = pick_col(row, ["lat", "latitude", "y", "dd_lat"])
        lon = pick_col(row, ["lon", "long", "longitude", "x", "dd_lon"])
        island = pick_col(row, ["island", "region", "atoll", "location"]) or "Unknown"

        if not site_id or not lat or not lon:
            continue

        try:
            metadata[site_id] = {
                "lat": float(lat),
                "lon": float(lon),
                "island": island,
            }
        except ValueError:
            continue

    print(f"Loaded coordinates for {len(metadata)} sites.")
    return metadata


def get_photos_by_site(client, prefix):
    site_photos = {}
    blobs = client.list_blobs(BUCKET_NAME, prefix=prefix)
    for blob in blobs:
        if blob.name.endswith("/") or not blob.name.lower().endswith(
            (".jpg", ".jpeg", ".png", ".webp")
        ):
            continue
        rel_path = blob.name[len(prefix) :]
        parts = rel_path.split("/")
        if len(parts) < 2:
            continue
        site_name = parts[0]
        url = f"{PUBLIC_URL_BASE}{blob.name}"
        site_photos.setdefault(site_name, []).append(url)
    return site_photos


def build_manifest():
    metadata = load_metadata_from_github(GITHUB_CSV_URL)

    client = storage.Client()
    print("Scanning 2018 photos...")
    photos_2018 = get_photos_by_site(client, BASE_2018)
    print("Scanning 2023 photos...")
    photos_2023 = get_photos_by_site(client, BASE_2023)
    print("Scanning 2026 photos...")
    photos_2026 = get_photos_by_site(client, BASE_2026)

    all_sites = sorted(set(photos_2018.keys()) | set(photos_2023.keys()) | set(photos_2026.keys()))
    manifest = []
    missing_coords = []

    for site in all_sites:
        if site not in metadata:
            missing_coords.append(site)
            continue

        meta = metadata[site]
        manifest.append(
            {
                "site_id": site,
                "island": meta["island"],
                "lat": meta["lat"],
                "lon": meta["lon"],
                "photos_2018": sorted(photos_2018.get(site, [])),
                "photos_2023": sorted(photos_2023.get(site, [])),
                "photos_2026": sorted(photos_2026.get(site, [])),
            }
        )

    with open("sites.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print(f"Done! Wrote {len(manifest)} mapped sites to sites.json.")
    if missing_coords:
        print(f"Note: {len(missing_coords)} photo folder(s) had no match in CSV: {missing_coords[:10]}")


if __name__ == "__main__":
    build_manifest()