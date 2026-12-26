"""Platform-independent helpers for the Windows system tray navigator."""


def number_tray_items(items):
    """Return stable, one-based numbered copies of items in discovery order."""
    return [
        dict(item, number=index + 1)
        for index, item in enumerate(items)
    ]


def find_numbered_item(items, number):
    """Find a numbered item, returning None for invalid or stale selections."""
    if isinstance(number, bool):
        return None
    try:
        requested = int(number)
    except (TypeError, ValueError):
        return None
    if requested < 1:
        return None
    for item in items:
        if item.get("number") == requested:
            return item
    return None


def label_position(rect, label_width=34, label_height=30, gap=3):
    """Place a label just above the icon, keeping its left edge aligned."""
    left, top, right, bottom = rect
    return (left, top - label_height - gap, label_width, label_height)
