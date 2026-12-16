import io
import os
import tempfile
import numpy as np
import rasterio
from PIL import Image
from google.cloud import storage

BUCKET_NAME = "nmfs_odp_pifsc"
YEARS = ["2018", "2023", "2026"]
MAX_DIM = 1200  # pixels on the longest side


def geotiff_to_png_bytes(tif_path, max_dim=MAX_DIM):
    with rasterio.open(tif_path) as src:
        # Compute downsampled dimensions
        scale = min(1.0, max_dim / max(src.width, src.height))
        out_h = max(1, int(src.height * scale))
        out_w = max(1, int(src.width * scale))

        # Read up to 4 bands (RGB or RGBA) already downsampled
        bands = min(src.count, 4)
        data = src.read(
            indexes=list(range(1, bands + 1)),
            out_shape=(bands, out_h, out_w),
            resampling=rasterio.enums.Resampling.bilinear,
        )

        # Convert from (bands, H, W) to (H, W, bands)
        img_arr = np.transpose(data, (1, 2, 0))

        # Ensure 8-bit values if the GeoTIFF is 16-bit or float
        if img_arr.dtype != np.uint8:
            img_arr = np.clip(img_arr, 0, 255).astype(np.uint8)

        mode = "RGBA" if bands == 4 else "RGB" if bands == 3 else "L"
        img = Image.fromarray(img_arr.squeeze(), mode=mode)

        buf = io.BytesIO()
        img.save(buf, format="PNG", optimize=True)
        return buf.getvalue()


def build_thumbnails():
    client = storage.Client()
    bucket = client.bucket(BUCKET_NAME)

    for year in YEARS:
        prefix = (
            f"PIFSC/ESD/ARP/Fixed_Sites_Projects/occ_map_maker/"
            f"PRIA_ASRAMP{year}_FIXED_photos/Orthomosaic_DEM/"
        )
        print(f"\nScanning {year} orthomosaics...")
        for blob in client.list_blobs(BUCKET_NAME, prefix=prefix):
            lower = blob.name.lower()
            if not (lower.endswith("_mos.tif") or lower.endswith("_mos.tiff")):
                continue

            thumb_name = blob.name.rsplit(".", 1)[0] + "_thumb.png"
            thumb_blob = bucket.blob(thumb_name)

            # Skip if thumbnail already exists
            if thumb_blob.exists():
                continue

            print(f"  Creating thumbnail: {thumb_name.split('/')[-1]}")
            with tempfile.NamedTemporaryFile(suffix=".tif") as tmp:
                blob.download_to_filename(tmp.name)
                png_bytes = geotiff_to_png_bytes(tmp.name)

            thumb_blob.content_type = "image/png"
            thumb_blob.content_disposition = "inline"
            thumb_blob.upload_from_string(png_bytes, content_type="image/png")


if __name__ == "__main__":
    build_thumbnails()