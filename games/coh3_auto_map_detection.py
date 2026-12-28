"""Experimental automatic COH3 resource-point detection.

Uses the screen-ocr package already bundled with talon-gaze-ocr and Talon's
native OCR backend. No separate OCR executable or Pillow installation is needed.
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np


DEFAULT_VALUE_CATEGORIES = {
    "+8": "fuel",
    "+10": "munitions",
    "+16": "manpower",
}
CATEGORY_PREFIX = {"munitions": "M", "fuel": "F", "manpower": "P"}


def _create_reader():
    """Load the screen-ocr package bundled with the user's talon-gaze-ocr."""
    # This module lives under user/mystuff/talon_my_stuff/games; the OCR
    # repository is a sibling of mystuff under Talon's user directory.
    user_dir = Path(__file__).resolve().parents[3]
    gaze_ocr_dir = user_dir / "talon-gaze-ocr"
    package_dir = gaze_ocr_dir / ".subtrees" / "screen-ocr"
    rapidfuzz_dir = gaze_ocr_dir / ".subtrees" / "rapidfuzz" / "src"
    if not package_dir.is_dir():
        raise RuntimeError(
            f"Could not find the existing screen-ocr package at {package_dir}."
        )

    for package_path in (str(rapidfuzz_dir), str(package_dir)):
        if package_path not in sys.path:
            sys.path.insert(0, package_path)
    try:
        import screen_ocr
    except Exception as error:
        raise RuntimeError(
            f"Could not load the existing talon-gaze-ocr screen OCR package: {error}"
        ) from error

    try:
        return screen_ocr.Reader.create_reader(backend="talon")
    except Exception as error:
        raise RuntimeError(
            f"Talon's native OCR backend is unavailable: {error}"
        ) from error


def _map_analysis_pixels(image):
    """Return sampled pixels from the central tactical-map display area.

    COH3's HUD contains blue and red UI elements near the screen edges. Restrict
    colour analysis to the central map viewport so those elements cannot pull
    the detected territory bounds out to the edges of the screen.
    """
    pixels = np.asarray(image)
    if pixels.ndim != 3 or pixels.shape[2] < 3:
        return pixels, 0, 0, max(1, image.width), max(1, image.height)

    height, width = pixels.shape[:2]
    left = int(width * 0.20)
    top = int(height * 0.08)
    right = int(width * 0.80)
    bottom = int(height * 0.92)
    return pixels[top:bottom, left:right, :3], left, top, width, height


def _territory_masks(sampled):
    """Return blue and red territory masks for an RGB pixel sample."""
    rgb = sampled[::2, ::2, :3].astype(np.int16)
    red, green, blue = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    blue_mask = (
        (blue > red * 1.22) & (blue > green * 1.04) & ((blue - red) > 24)
    )
    red_mask = (
        (red > blue * 1.22) & (red > green * 1.08) & ((red - blue) > 24)
    )
    return blue_mask, red_mask


def _blue_territory_centroid(image):
    """Return the centre of the blue player-territory tint, or None."""
    sampled, left, top, width, height = _map_analysis_pixels(image)
    if sampled.ndim != 3 or sampled.shape[2] < 3:
        return None
    blue_mask, _ = _territory_masks(sampled)
    ys, xs = np.nonzero(blue_mask)
    if len(xs) < 100:
        return None
    return (
        float((left + xs.mean() * 4) / width),
        float((top + ys.mean() * 4) / height),
    )


def _resource_search_bounds(image):
    """Find the territory area inside the map viewport and pad for labels."""
    sampled, offset_x, offset_y, width, height = _map_analysis_pixels(image)
    if sampled.ndim != 3 or sampled.shape[2] < 3:
        return (int(width * 0.20), int(height * 0.08),
                int(width * 0.80), int(height * 0.92))

    blue_mask, red_mask = _territory_masks(sampled)
    ys, xs = np.nonzero(blue_mask | red_mask)
    # If territory colours are too subtle, still OCR the central map viewport,
    # not the HUD around the edges.
    if len(xs) < 100:
        return (offset_x, offset_y,
                min(width, int(width * 0.80)),
                min(height, int(height * 0.92)))

    pad = max(100, round(min(width, height) * 0.10))
    left = max(offset_x, int(offset_x + xs.min() * 4) - pad)
    top = max(offset_y, int(offset_y + ys.min() * 4) - pad)
    right = min(int(width * 0.80), int(offset_x + xs.max() * 4) + pad)
    bottom = min(int(height * 0.92), int(offset_y + ys.max() * 4) + pad)
    return (left, top, right, bottom)


def _normalise_resource_value(text):
    value = text.replace(" ", "").replace("O", "0").replace("o", "0")
    value = value.replace("I", "1").replace("l", "1")
    return value if re.fullmatch(r"\+\d{1,2}", value) else None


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
            combined["width"] = (
                following["left"] + following["width"] - word["left"]
            )
            yield combined, "+" + digits


def detect_resource_points(value_categories=None, min_confidence=0):
    """OCR the full primary screen and number resource points from blue base."""
    reader = _create_reader()
    screen_contents = reader.read_screen()
    image = screen_contents.screenshot
    image_width, image_height = image.width, image.height
    base = _blue_territory_centroid(image)

    # OCR only the area around the coloured territories. This excludes
    # unrelated HUD/warning text while retaining native Talon image handling.
    search_bounds = _resource_search_bounds(image)
    contents = reader.read_image(
        image,
        bounding_box=search_bounds,
    )
    print(f"[COH3 map OCR] search region: {search_bounds}; resize factor: 1 (native)")
    if base is None:
        raise ValueError(
            "Could not identify the blue player territory. Make sure the "
            "tactical map and blue base are visible on the primary screen."
        )

    categories = dict(DEFAULT_VALUE_CATEGORIES)
    if value_categories:
        categories.update(value_categories)

    words = []
    for line in contents.result.lines:
        for item in line.words:
            words.append({
                "text": item.text.strip(),
                "left": int(item.left),
                "top": int(item.top),
                "width": int(item.width),
                "height": int(item.height),
                # Talon's native OCR API does not expose per-word confidence.
                "confidence": 100.0,
            })

    # Keep OCR diagnostics in the Talon log. This tells us whether the game
    # labels are being read differently from the expected +8/+10/+16 format.
    print("[COH3 map OCR] recognised words:")
    for line in contents.result.lines:
        line_text = " | ".join(
            f"{item.text!r}@({int(item.left)},{int(item.top)})"
            for item in line.words
        )
        print(f"[COH3 map OCR] {line_text}")

    candidates = []
    for word, value in _resource_labels(words):
        category = categories.get(value)
        if not category or word["confidence"] < min_confidence:
            continue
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
        recognised = ", ".join(repr(word["text"]) for word in words[:80])
        raise ValueError(
            "No recognised resource labels were found. "
            f"OCR saw {len(words)} words: {recognised or '<none>'}. "
            "See [COH3 map OCR] lines in the Talon log for positions."
        )

    grouped = defaultdict(list)
    for point in candidates:
        distance = (
            (point["x"] - base[0]) ** 2 + (point["y"] - base[1]) ** 2
        ) ** 0.5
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
            "Talon native OCR does not provide per-word confidence scores.",
            "Review the detected points before enabling voice-command targeting.",
        ],
    }
