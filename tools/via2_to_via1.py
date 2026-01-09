#!/usr/bin/env python3
import argparse
import json
import os
import sys


def parse_args():
    parser = argparse.ArgumentParser(
        description="Convert VIA 2.x JSON to VIA 1.x style output format."
    )
    parser.add_argument("via_json", help="Path to VIA 2.x JSON file")
    parser.add_argument(
        "--output",
        required=True,
        help="Path to write VIA 1.x style JSON output",
    )
    parser.add_argument(
        "--use-key",
        action="store_true",
        help="Use original _via_img_metadata keys instead of filename+size",
    )
    return parser.parse_args()


def iter_regions(regions):
    if isinstance(regions, list):
        return regions
    if isinstance(regions, dict):
        # VIA 2.x sometimes stores regions as dict keyed by index.
        return [regions[k] for k in sorted(regions, key=lambda x: int(x))]
    return []


def main():
    args = parse_args()

    with open(args.via_json, "r", encoding="utf-8") as f:
        via = json.load(f)

    metadata = via.get("_via_img_metadata", {})
    if not metadata:
        raise SystemExit("No _via_img_metadata found in input JSON.")

    out = {}
    for meta_key, item in metadata.items():
        filename = item.get("filename")
        size = item.get("size")
        if not filename or size is None:
            continue

        out_key = meta_key if args.use_key else f"{filename}{size}"
        regions_out = {}
        for idx, region in enumerate(iter_regions(item.get("regions", []))):
            shape = region.get("shape_attributes", {})
            attrs = region.get("region_attributes", {})
            regions_out[str(idx)] = {
                "region_shape_attributes": shape,
                "region_attributes": attrs,
            }

        out[out_key] = {
            "filename": filename,
            "file_size": size,
            "regions": regions_out,
            "file_attributes": item.get("file_attributes", {}),
        }

    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=True, indent=2)


if __name__ == "__main__":
    main()
