"""Reproduce candidate comparisons without creating campaign effects."""
import json
from pathlib import Path
from random import Random
import re

if __package__:
    from .combat_resolution import _damage, DamageStep, Pool, attack_roll, d20
else:
    from combat_resolution import _damage, DamageStep, Pool, attack_roll, d20


def report(root):
    root = Path(root)
    chronicle = "changes/chronicles/year862-days062-117-mind-behind-the-mask.md"
    theron = int(re.search(r"(?m)^- HP: [0-9]+/([0-9]+)$", (root / chronicle).read_text())[1])
    examples = [
        ("civilian", None, None), ("low-rank adventurer", None, None),
        ("Crossroads captain", 54, "entities/characters/garrun-flintbeard.md"),
        ("common wildlife", None, None), ("working ox", 48, "entities/creatures/bruno-thornroot.md"),
        ("low-rank monster", None, "entities/creatures/thornback-boar.md"),
        ("high-rank construct", 4800, "entities/creatures/guardian-construct.md"),
        ("True Dragon", None, "entities/mechanics/ancient-dragon-encounter-sheets-proposal.md"),
        ("Theron", theron, chronicle),
    ]
    seed = 862117
    rng = Random(seed)
    rolls = [d20(rng) for _ in range(2000)]
    cases = []
    for label, modifier, defense, raw, resist, capacity, starting_hp in [
        ("civilian", 0, 12, 6, 0, 0, 8), ("F/E", 2, 12, 8, 0, 0, 12),
        ("D/C", 4, 15, 14, 0, 0, 32), ("veteran", 6, 17, 20, 20, 0, 45),
        ("barrier or healer", 2, 13, 15, 0, 7, 18), ("mount", 1, 12, 12, 0, 0, 40),
        ("high-rank creature", 8, 19, 75, 0, 0, 60),
        ("extreme strike", 10, 19, 125, 0, 0, 60),
        ("Theron tested physical profile", 4, 16, 100, 16, 0, theron),
        ("Theron tested direct magic profile", 4, 16, 100, 6, 0, theron),
    ]:
        steps = []
        if resist:
            steps.append(DamageStep("resistance", "resistance", resist, "synthetic", "down"))
        if capacity:
            steps.append(DamageStep("barrier", "barrier", capacity, "synthetic", pool_id="ward"))
        final, _, _ = _damage(raw, (Pool("target", "ward", capacity),), "target", steps)
        hits = sum(attack_roll(roll, {"skill": modifier}, defense, tie_hits=True)[1] == "hit" for roll in rolls)
        excess = max(0, final - starting_hp)
        cases.append({"scenario": label, "modifier": modifier, "test_threshold": defense, "hits": hits,
                      "raw_on_hit": raw, "final_on_hit": final, "average_damage": round(final * hits / len(rolls), 3),
                      "zero_hp_results": hits if final >= starting_hp else 0,
                      "synthetic_half_max_candidate_results": hits if excess * 2 >= starting_hp else 0})
    return {"schema_version": 1, "active_campaign_rules": False, "seed": seed, "roll_count": len(rolls),
            "candidate_profiles": [{"band": label, "reported_hp": hp, "source_ref": source,
                "half_hp_candidate_overflow": None if hp is None else (hp + 1) // 2,
                "full_hp_candidate_overflow": hp} for label, hp, source in examples],
            "synthetic_cases": cases,
            "deterioration": {"three_beats_minutes": None, "reason": "No universal beat duration is approved.",
                "comparison": "Use confirmed elapsed minutes and injury-specific conditions when available."}}


if __name__ == "__main__":
    print(json.dumps(report(Path(__file__).resolve().parents[1]), indent=2))
