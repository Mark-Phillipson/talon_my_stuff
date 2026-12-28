"""Experimental automatic COH3 resource-point detection.

The detector uses Tesseract TSV output to locate the resource-value labels and
the blue territory tint to establish the player's base. It deliberately reports
unknown resource values rather than guessing a category. Victory-star detection
is not included in this first pass.
"""
import csv
import io
import re
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path

from PIL import Image, ImageGrab


# The values shown beside resource points in the supplied clean reference map.
# Keep this mapping explicit: values can differ with game mode or game updates.
DEFAULT_VALUE_CATEGORIES = {
    "+8": "fuel",
    "+10": "munitions",
    "+16": "manpower",
}
CATEGORY_PREFIX = {"munitions": "M", "fuel": "F", "manpower": "P"}


def _find_tesseract():
    executable = shutil.which("tesseract")
    if not executable:
        raise RuntimeError(
            "Tesseract was not found. Install it with "
            "'winget install UB-Mannheim.TesseractOCR'."
        )
    return executable


def _ocr_words(image_path, tesseract=None):
    executable = tesseract or _find_tesseract()
    result = subprocess.run(
        [executable, str(image_path), "stdout", "-l", "eng", "--psm", "11", "tsv"],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    rows = csv.DictReader(io.StringIO(result.stdout), delimiter="\\t")
    words = []
    for row in rows:
        text = (row.get("text") or "").strip()
        if not text:
            continue
        try:
            confidence = float(row["conf"])
            left, top = int(row["left"]), int(row["top"])
            width, height = int(row["width"]), int(row["height"])
        except (KeyError, TypeError, ValueError):
            continue
        words.append({
            "text": text,
            "confidence": confidence,
            "left": left,
            "top": top,
            "width": width,
            "height": height,
        })
    return words


def _normalise_resource_value(text):
    value = text.replace(" ", "").replace("O", "0").replace("o", "0")
    value = value.replace("I", "1").replace("l", "1")
    if re.fullmatch(r"\\+\\d{1,2}", value):
        return value
    return None



def _resource_labels(words):
    """Yield OCR resource values, joining a separately recognised plus sign."""
    for index, word in enumerate(words):
        value = _normalise_resource_value(word["text"])
        if value:
            yield word, value
            continue
        if word["text"].strip() != "+" or index + 1 >= len(words):
            continue
        following = words[index + 1]
        digits = following["text"].strip()
        if re.fullmatch(r"\d{1,2}", digits):
            combined = dict(word)
            combined["text"] = "+" + digits
            combined["confidence"] = min(word["confidence"], following["confidence"])
            combined["width"] = following["left"] + following["width"] - word["left"]
            yield combined, "+" + digits

def _blue_territory_centroid(image):
    """Return the centre of the blue player-territory tint, or None."""
    image = image.convert("RGB")
    # Sample at a reduced resolution to keep the scan inexpensive.
    image.thumbnail((800, 800))
    total_x = total_y = count = 0
    for y in range(image.height):
        for x in range(image.width):
            red, green, blue = image.getpixel((x, y))
            if blue > red * 1.22 and blue > green * 1.04 and blue - red > 24:
                total_x += x
                total_y += y
                count += 1
    if count < 100:
        return None
    scale_x = image.width
    scale_y = image.height
    return (total_x / count / scale_x, total_y / count / scale_y)


def detect_resource_points(image_path, value_categories=None, min_confidence=35):
    """Detect resource labels and number each category from the blue base.

    Coordinates are normalised to the supplied screenshot. Each OCR value is
    treated as the label for the icon immediately to its left, so the returned
    target is offset left from the text centre.
    """
    image_path = Path(image_path)
    if not image_path.is_file():
        raise FileNotFoundError(image_path)

    categories = dict(DEFAULT_VALUE_CATEGORIES)
    if value_categories:
        categories.update(value_categories)

    with Image.open(str(image_path)) as image:
        image_width, image_height = image.size
        base = _blue_territory_centroid(image)

    if base is None:
        raise ValueError(
            "Could not identify the blue player territory. Make sure the "
            "tactical map and blue base are visible in the screenshot."
        )

    candidates = []
    for word, value in _resource_labels(_ocr_words(image_path)):
        category = categories.get(value)
        if not category or word["confidence"] < min_confidence:
            continue
        # The icon is directly to the left of the value text in the game UI.
        icon_x = max(0, word["left"] - max(8, round(word["height"] * 0.9)))
        icon_y = word["top"] + word["height"] // 2
        candidates.append({
            "category": category,
            "x": icon_x / image_width,
            "y": icon_y / image_height,
            "value": value,
            "confidence": word["confidence"],
        })

    if not candidates:
        raise ValueError(
            "No recognised resource labels were found. Check that the "
            "tactical map is open and the resource values are readable."
        )

    grouped = defaultdict(list)
    for point in candidates:
        distance = ((point["x"] - base[0]) ** 2 + (point["y"] - base[1]) ** 2) ** 0.5
        grouped[point["category"]].append((distance, point))

    detected = []
    for category in ("munitions", "fuel", "manpower"):
        ordered = sorted(grouped[category], key=lambda item: item[0])
        prefix = CATEGORY_PREFIX[category]
        for number, (_, point) in enumerate(ordered, start=1):
            detected.append({
                "id": f"{prefix}{number}",
                "spoken": f"{category} {number}",
                "category": category,
                "x": round(point["x"], 6),
                "y": round(point["y"], 6),
                "confidence": round(point["confidence"], 1),
                "detectedValue": point["value"],
            })
    return {
        "imageSize": [image_width, image_height],
        "blueBase": [round(base[0], 6), round(base[1], 6)],
        "points": detected,
        "warnings": [
            "Victory-point stars are not detected by this experimental pass.",
            "Resource categories currently use the values in the clean reference map.",
            "Review the detected points before enabling voice-command targeting.",
        ],
    }


def capture_tactical_map(path):
    """Capture the current desktop to a PNG for the detector."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    image = ImageGrab.grab()
    image.save(str(path), format="PNG")
    return path
