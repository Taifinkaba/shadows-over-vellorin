"""Measure read-only Living World projections and a synthetic weather interval."""
import argparse
import json
from pathlib import Path
from statistics import median
from time import perf_counter

if __package__:
    from .campaign_calendar import CampaignMoment
    from .campaign_library import Library
    from .living_world_context import domain_context, essential_context
    from .session_bridge import startup
    from .weather import WeatherModel
else:
    from campaign_calendar import CampaignMoment
    from campaign_library import Library
    from living_world_context import domain_context, essential_context
    from session_bridge import startup
    from weather import WeatherModel


def measure(fn, repetitions):
    timings = []
    for _ in range(repetitions):
        stamp = perf_counter()
        result = fn()
        timings.append((perf_counter() - stamp) * 1000)
    return {"median_ms": round(median(timings), 2),
            "json_bytes": len(json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--repetitions", type=int, default=9)
    args = parser.parse_args()
    if args.repetitions < 1:
        parser.error("provide at least one repetition")
    root, n = args.root, args.repetitions
    library = Library(root, gm=True)
    weather = WeatherModel.load(root)
    start = CampaignMoment(8, 120, 16, 30)
    state = weather.initialize(weather.empty(), start, regions=("elyndor",),
                               seed="performance-fixture", authorization_ref="synthetic-only")
    results = {
        "essential": measure(lambda: essential_context(root, scope="gm"), n),
        "environment_panel": measure(lambda: domain_context(root, "environment", scope="gm"), n),
        "scene_startup": measure(lambda: startup(root, scene=True, participants=("elira-dawnpetal",)), n),
        "registry_exact_warm": measure(lambda: library.search("characters", "Elira", limit=18), n),
        "weather_24h": measure(lambda: weather.advance(state, start, start.add(hours=24),
                                                       authorization_ref="synthetic-only"), n),
        "indexed_records": len(library.rows),
    }
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
