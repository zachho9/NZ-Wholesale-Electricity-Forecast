import argparse
import xml.etree.ElementTree as ET
from pathlib import Path

import httpx

BASE = "https://emidatasets.blob.core.windows.net/publicdata"
PREFIX = "Datasets/Wholesale/DispatchAndPricing/FinalEnergyPrices/"
OUT = Path("data/raw/final_prices")


def list_files(client):
    # Each list request will contain a maximum of 5,000 blobs
    # End of XML response contains NextMarker element
    marker = ""
    while True:
        # Programmatic access file list
        # https://www.ea.govt.nz/data-and-insights/how-to-access-our-downloadable-datasets/
        params = {"restype": "container", "comp": "list", "prefix": PREFIX}
        if marker:
            params["marker"] = marker
        # Use client to improve request performance by reuse underlying TCP connection
        # https://www.python-httpx.org/advanced/clients/
        r = client.get(BASE, params=params)
        r.raise_for_status()
        root = ET.fromstring(r.content)
        for name in root.iter("Name"):
            # Simpler than return list way
            yield name.text
        marker = root.findtext("NextMarker")
        if not marker:
            break


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", default="202501", help="first month, YYYYMM")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    with httpx.Client(timeout=60) as client:
        # A XML response containing name.text values
        for blob in list_files(client):
            filename = blob.rsplit("/", 1)[-1]
            if not filename.endswith("_FinalEnergyPrices.csv"):
                continue
            if filename[:6] < args.start:
                continue
            # Build a file path from Python Path object 
            target = OUT / filename
            if target.exists():
                continue
            r = client.get(f"{BASE}/{blob}")
            r.raise_for_status()
            # Create temp file for downloading
            part = target.with_suffix(".part")
            # Save the content to the temporary file
            part.write_bytes(r.content)
            # Rename to the real filename
            part.replace(target)
            print("downloaded", filename)


if __name__ == "__main__":
    main()
