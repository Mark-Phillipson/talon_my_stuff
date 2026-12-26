from system_tray_logic import find_numbered_item, label_position, number_tray_items


def test_number_tray_items_uses_one_based_discovery_order():
    items = number_tray_items([{"name": "A"}, {"name": "B"}])
    assert items == [
        {"name": "A", "number": 1},
        {"name": "B", "number": 2},
    ]


def test_find_numbered_item_returns_matching_item():
    items = number_tray_items([{"name": "A"}, {"name": "B"}])
    assert find_numbered_item(items, 2) == {"name": "B", "number": 2}


def test_find_numbered_item_rejects_invalid_and_out_of_range_values():
    items = number_tray_items([{"name": "A"}])
    assert find_numbered_item(items, 0) is None
    assert find_numbered_item(items, -1) is None
    assert find_numbered_item(items, "not a number") is None
    assert find_numbered_item(items, 2) is None
    assert find_numbered_item(items, True) is None


def test_label_is_aligned_above_icon():
    assert label_position((100, 200, 124, 224)) == (100, 167, 34, 30)
