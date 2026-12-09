"""Compute synthetic economic cash scenarios without reaching any campaign owner."""
import json

if __package__:
    from .economy_reconciliation import quest_report
else:
    from economy_reconciliation import quest_report


def report():
    fixtures = [
        ("household", None, 0, 300, 400, 0),
        ("merchant", 1600, 0, 1000, 650, 10),
        ("workshop", 2200, 0, 1800, 1200, 0),
        ("F/E adventurer", 900, 200, 700, 400, 90),
        ("party", 1800, 0, 1800, 450, 0),
        ("business", 2100, 0, 1700, 1800, 0),
        ("estate", 9000, 0, 6000, 5500, 0),
        ("research", 10000, 1000, 3000, 4700, 0),
    ]
    cases = []
    for label, promise, advance, settled, spent, fee in fixtures:
        base = quest_report(promised=promise, advances=advance, settlements=settled, expenses=spent, commission=fee)
        stressed = quest_report(promised=promise, advances=advance, settlements=settled,
                                expenses=spent + spent // 10, commission=fee)
        cases.append({"profile": label, "promised_cp": promise, "advance_cp": advance, "settled_cp": settled,
                      "actual_expenses_cp": spent, "fees_cp": fee, "base": base, "higher_cost_case": stressed})
    return {"schema_version": 1, "active_campaign_rules": False, "currency": "cp",
            "assumption": "Synthetic inputs. Compare unchanged receipts against a 10% rise in modeled direct costs.",
            "scenarios": cases}


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
