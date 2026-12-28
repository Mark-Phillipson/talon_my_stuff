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



def _detect_victory_stars(image, base):
    """Detect isolated five-point victory stars in the tactical-map viewport."""
    pixels = np.asarray(image)
    if pixels.ndim != 3 or pixels.shape[2] < 3:
        return []
    height, width = pixels.shape[:2]
    left, top = int(width * 0.20), int(height * 0.08)
    right, bottom = int(width * 0.80), int(height * 0.92)
    rgb = pixels[top:bottom:2, left:right:2, :3].astype(np.int16)
    mask = (rgb.min(axis=2) > 205) & ((rgb.max(axis=2) - rgb.min(axis=2)) < 48)
    # Label 8-connected bright components without requiring OpenCV or Pillow.
    seen = np.zeros(mask.shape, dtype=bool)
    rows, cols = mask.shape
    found = []
    for y in range(rows):
        for x in np.flatnonzero(mask[y]):
            if seen[y, x]:
                continue
            stack = [(int(y), int(x))]
            seen[y, x] = True
            points = []
            while stack:
                cy, cx = stack.pop()
                points.append((cy, cx))
                for ny in range(max(0, cy - 1), min(rows, cy + 2)):
                    for nx in range(max(0, cx - 1), min(cols, cx + 2)):
                        if mask[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            stack.append((ny, nx))
            if not 34 <= len(points) <= 180:
                continue
            ys = np.array([p[0] for p in points], dtype=float)
            xs = np.array([p[1] for p in points], dtype=float)
            bw, bh = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
            if not 0.78 <= bw / max(1, bh) <= 1.28 or not 7 <= bw <= 18 or not 7 <= bh <= 18:
                continue
            # Filled star glyphs occupy substantially more of their bounding
            # box than the thin strokes of the viewport outline.
            if len(points) / float(bw * bh) < 0.30:
                continue
            cx, cy = xs.mean(), ys.mean()
            angles = (np.arctan2(ys - cy, xs - cx) + 2 * np.pi) % (2 * np.pi)
            radii = np.hypot(xs - cx, ys - cy)
            bins = np.minimum(35, (angles * 36 / (2 * np.pi)).astype(int))
            outer = np.zeros(36)
            for bin_id, radius in zip(bins, radii):
                outer[bin_id] = max(outer[bin_id], radius)
            peaks = sum(
                outer[i] > outer[(i - 1) % 36] * 1.12
                and outer[i] > outer[(i + 1) % 36] * 1.12
                for i in range(36)
            )
            if peaks == 5:
                found.append({
                    "x": (left + cx * 2) / width,
                    "y": (top + cy * 2) / height,
                })
    # Keep only stars well inside the map. The current-view rectangle can
    # overlap the viewport edges, so its bright outline must not become a map
    # point merely because a corner resembles a radial peak.
    found = [p for p in found if 0.25 <= p["x"] <= 0.75 and 0.12 <= p["y"] <= 0.88]
    found.sort(key=lambda p: (p["x"] - base[0]) ** 2 + (p["y"] - base[1]) ** 2)
    return [{
        "id": f"V{i}", "spoken": f"victory point {i}", "category": "victory",
        "x": round(p["x"], 6), "y": round(p["y"], 6), "confidence": 80.0,
    } for i, p in enumerate(found, 1)]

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

    victory_points = _detect_victory_stars(image, base)
    print(f"[COH3 map vision] detected {len(victory_points)} victory-point star(s)")
    if not candidates and not victory_points:
        recognised = ", ".join(repr(word["text"]) for word in words[:80])
        raise ValueError(
            "No resource labels or victory-point stars were detected. "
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

    detected.extend(victory_points)

    return {
        "imageSize": [image_width, image_height],
        "blueBase": [round(base[0], 6), round(base[1], 6)],
        "points": detected,
        "warnings": [
            "Resource categories currently use the values in the clean reference map.",
            "Talon native OCR does not provide per-word confidence scores.",
            "Review the detected points before enabling voice-command targeting.",
        ],
    }
