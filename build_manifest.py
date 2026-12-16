import csv
import io
import json
import urllib.request
from google.cloud import storage

BUCKET_NAME = "nmfs_odp_pifsc"
PUBLIC_BASE = f"https://storage.googleapis.com/{BUCKET_NAME}"

CSV_URL = (
    "https://raw.githubusercontent.com/LoriLuers-PIFSC/esd-occ-sitemap/"
    "main/_data/FY26%20AS%20PRIA%20Fixed%20Sites.csv"
)

PHOTO_PREFIXES = {
    "2018": "PIFSC/ESD/ARP/Fixed_Sites_Projects/occ_map_maker/PRIA_ASRAMP2018_FIXED_photos/Site_photos/",
    "2023": "PIFSC/ESD/ARP/Fixed_Sites_Projects/occ_map_maker/PRIA_ASRAMP2023_FIXED_photos/Site_photos/",
    "2026": "PIFSC/ESD/ARP/Fixed_Sites_Projects/occ_map_maker/PRIA_ASRAMP2026_FIXED_photos/Site_Photos/",
}

ORTHO_PREFIXES = {
    "2018": "PIFSC/ESD/ARP/Fixed_Sites_Projects/occ_map_maker/PRIA_ASRAMP2018_FIXED_photos/Orthomosaic_DEM/",
    "2023": "PIFSC/ESD/ARP/Fixed_Sites_Projects/occ_map_maker/PRIA_ASRAMP2023_FIXED_photos/Orthomosaic_DEM/",
    "2026": "PIFSC/ESD/ARP/Fixed_Sites_Projects/occ_map_maker/PRIA_ASRAMP2026_FIXED_photos/Orthomosaic_DEM/",
}


def load_sites_from_csv():
    with urllib.request.urlopen(CSV_URL) as resp:
        text = resp.read().decode("utf-8-sig")

    reader = csv.DictReader(io.StringIO(text))
    sites = {}

    for row in reader:
        site_id = (row.get("OCC_SITEID") or "").strip()
        if not site_id:
            continue
        try:
            lat = float(row["LATITUDE"])
            lon = float(row["LONGITUDE"])
        except (KeyError, TypeError, ValueError):
            continue

        sites[site_id] = {
            "site_id": site_id,
            "island": (row.get("LOCATION") or "Unknown").strip(),
            "lat": lat,
            "lon": lon,
            "photos_2018": [],
            "photos_2023": [],
            "photos_2026": [],
            "orthos_2018": [],
            "orthos_2023": [],
            "orthos_2026": [],
        }

    return sites


def scan_photos(client, sites):
    for year, prefix in PHOTO_PREFIXES.items():
        key = f"photos_{year}"
        print(f"Scanning {year} site photos...")
        count = 0

        for blob in client.list_blobs(BUCKET_NAME, prefix=prefix):
            name = blob.name
            if not name.lower().endswith((".jpg", ".jpeg", ".png")):
                continue

            rel = name[len(prefix):]
            parts = rel.split("/")
            if len(parts) < 2:
                continue

            site_id = parts[0]
            if site_id in sites:
                sites[site_id][key].append(f"{PUBLIC_BASE}/{name}")
                count += 1

        print(f"  -> Found {count} photo(s) for {year}")


def scan_orthos(client, sites):
    for year, prefix in ORTHO_PREFIXES.items():
        key = f"orthos_{year}"
        print(f"Scanning {year} orthomosaics...")
        by_site = {}  # site_id -> { base_name: { "thumb": ..., "tif": ... } }

        for blob in client.list_blobs(BUCKET_NAME, prefix=prefix):
            name = blob.name
            lower = name.lower()
            rel = name[len(prefix):]
            parts = rel.split("/")
            if len(parts) < 2:
                continue

            site_id = parts[0]
            if site_id not in sites:
                continue

            filename = parts[-1]
            url = f"{PUBLIC_BASE}/{name}"

            if lower.endswith("_thumb.png"):
                base = filename[: -len("_thumb.png")]
                by_site.setdefault(site_id, {}).setdefault(base, {})["thumb"] = url
            elif lower.endswith((".tif", ".tiff")):
                base = filename.rsplit(".", 1)[0]
                by_site.setdefault(site_id, {}).setdefault(base, {})["tif"] = url

        count = 0
        for site_id, entries in by_site.items():
            for base in sorted(entries.keys()):
                entry = entries[base]
                # Only add items that have a browser-friendly thumbnail
                if "thumb" in entry:
                    sites[site_id][key].append({
                        "thumb": entry["thumb"],
                        "tif": entry.get("tif", ""),
                    })
                    count += 1

        print(f"  -> Found {count} ortho thumbnail(s) for {year}")


def main():
    sites = load_sites_from_csv()
    print(f"Loaded {len(sites)} fixed sites from CSV.")

    client = storage.Client()
    scan_photos(client, sites)
    scan_orthos(client, sites)

    # Sort deterministically for clean git diffs
    output = []
    for site_id in sorted(sites.keys()):
        s = sites[site_id]
        for k in ("photos_2018", "photos_2023", "photos_2026"):
            s[k].sort()
        output.append(s)

    with open("sites.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

    print(f"\nWrote sites.json with {len(output)} sites.")


if __name__ == "__main__":
    main()