"""Generate candidate comparisons from synthetic loads and limits."""
import json


def report():
    # Generic fixture capacity figures have no campaign effect.
    rows = [
        ("civilian", 12, 0.5, 15, 1), ("adventurer", 28, 1, 30, 1),
        ("pack animal", 45, 3, 75, 2), ("riding mount", 104, 2, 100, 4),
        ("working ox", 500, 8, 650, 10), ("ordinary cart", 350, 20, 450, 12),
        ("cargo wagon", 1200, 35, 1500, 40), ("magical wagon", None, 35, None, None),
        ("warehouse", 6000, 200, 10000, 190), ("magical storage", None, 40, None, None),
        ("commercial shipment", 18000, 75, 14000, 100),
    ]
    return {"schema_version": 1, "active_campaign_rules": False,
            "units": {"weight": "kg", "volume": "cubic metres"},
            "comparisons": [dict(profile=label, load_kg=w, load_volume=v, test_limit_kg=wl, test_limit_volume=vl,
                                 fits_weight=None if wl is None or w is None else w <= wl,
                                 fits_volume=None if vl is None or v is None else v <= vl)
                            for label, w, v, wl, vl in rows]}


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
