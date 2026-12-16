from google.cloud import storage

BUCKET_NAME = "nmfs_odp_pifsc"
PREFIX = "PIFSC/ESD/ARP/Fixed_Sites_Projects/occ_map_maker/PRIA_ASRAMP2018_FIXED_photos/Site_photos/"

client = storage.Client()
bucket = client.bucket(BUCKET_NAME)

count = 0
for blob in client.list_blobs(BUCKET_NAME, prefix=PREFIX):
    name_lower = blob.name.lower()
    if name_lower.endswith((".jpg", ".jpeg")):
        blob.content_type = "image/jpeg"
        blob.content_disposition = "inline"
        blob.patch()
        count += 1
    elif name_lower.endswith(".png"):
        blob.content_type = "image/png"
        blob.content_disposition = "inline"
        blob.patch()
        count += 1

print(f"Updated Content-Type and Content-Disposition on {count} 2018 photos.")