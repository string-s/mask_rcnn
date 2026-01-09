#!/usr/bin/env python3
import argparse
import json
import os
import sys

try:
    from PIL import Image
except ImportError as exc:
    raise SystemExit(
        "Pillow is required. Install with: pip install pillow"
    ) from exc


def polygon_area(xs, ys):
    # Shoelace formula; expects at least 3 points.
    area = 0.0
    n = len(xs)
    for i in range(n):
        j = (i + 1) % n
        area += xs[i] * ys[j] - xs[j] * ys[i]
    return abs(area) * 0.5


def parse_args():
    parser = argparse.ArgumentParser(
        description="Convert VIA (VGG Image Annotator) JSON to COCO format."
    )
    parser.add_argument("via_json", help="Path to VIA JSON file")
    parser.add_argument(
        "--images-dir",
        required=True,
        help="Directory that contains the images referenced by VIA JSON",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to write COCO JSON output",
    )
    parser.add_argument(
        "--category-attr",
        default="type",
        help="Region attribute name to use as category (default: type)",
    )
    parser.add_argument(
        "--skip-missing",
        action="store_true",
        help="Skip entries whose image files are missing",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    with open(args.via_json, "r", encoding="utf-8") as f:
        via = json.load(f)

    metadata = via.get("_via_img_metadata", {})
    if not metadata:
        raise SystemExit("No _via_img_metadata found in input JSON.")

    categories = {}
    images = []
    annotations = []
    image_id = 1
    ann_id = 1

    for _, item in metadata.items():
        filename = item.get("filename")
        if not filename:
            continue

        image_path = os.path.join(args.images_dir, filename)
        if not os.path.exists(image_path):
            msg = f"Missing image file: {image_path}"
            if args.skip_missing:
                print(f"Warning: {msg}", file=sys.stderr)
                continue
            raise SystemExit(msg)

        with Image.open(image_path) as img:
            width, height = img.size

        images.append(
            {
                "id": image_id,
                "file_name": filename,
                "width": width,
                "height": height,
            }
        )

        regions = item.get("regions", [])
        for region in regions:
            shape = region.get("shape_attributes", {})
            if shape.get("name") != "polygon":
                continue
            xs = shape.get("all_points_x", [])
            ys = shape.get("all_points_y", [])
            if len(xs) < 3 or len(ys) < 3 or len(xs) != len(ys):
                continue

            flat = []
            for x, y in zip(xs, ys):
                flat.extend([float(x), float(y)])
            segmentation = [flat]

            min_x, max_x = min(xs), max(xs)
            min_y, max_y = min(ys), max(ys)
            bbox = [
                float(min_x),
                float(min_y),
                float(max_x - min_x),
                float(max_y - min_y),
            ]
            area = float(polygon_area(xs, ys))

            region_attrs = region.get("region_attributes", {})
            category_name = region_attrs.get(args.category_attr, "unknown")
            if category_name not in categories:
                categories[category_name] = len(categories) + 1

            annotations.append(
                {
                    "id": ann_id,
                    "image_id": image_id,
                    "category_id": categories[category_name],
                    "segmentation": segmentation,
                    "bbox": bbox,
                    "area": area,
                    "iscrowd": 0,
                }
            )
            ann_id += 1

        image_id += 1

    coco = {
        "images": images,
        "annotations": annotations,
        "categories": [
            {"id": cid, "name": name} for name, cid in categories.items()
        ],
    }

    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(coco, f, ensure_ascii=True, indent=2)


if __name__ == "__main__":
    main()
