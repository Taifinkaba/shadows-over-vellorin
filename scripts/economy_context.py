"""Resolve financial references without publishing private balances to NPCs."""
from pathlib import Path

if __package__:
    from .economy import check, source_evidence
    from .economy_balance import report
    from .validate import read_json, repository_file
else:
    from economy import check, source_evidence
    from economy_balance import report
    from validate import read_json, repository_file

REFERENCES = "state/economy/references.json"
FINANCE = "state/finance-ledger.json"
MINIMUM_FINANCE_SCHEMA = 17


def reference_value(root, reference):
    if reference is None:
        return None
    path, sep, pointer = reference.partition("#/")
    check(sep, "balance pointer requires a JSON field")
    value = read_json(repository_file(root, path, "balance owner"))
    for segment in pointer.split("/"):
        check(isinstance(value, dict) and segment in value, "unresolved balance pointer")
        value = value[segment]
    return value


def build_economy_context(root, persona, *, observer=None, account_ids=(), market_id=None):
    root = Path(root)
    data = read_json(root / REFERENCES)
    granted = (set(account_ids) if observer == "player"
               and read_json(root / FINANCE)["schema_version"] >= MINIMUM_FINANCE_SCHEMA else set())
    accounts = []
    for row in data["accounts"]:
        if row["account_id"] not in granted or persona not in row["access_permissions"]:
            continue
        balance = reference_value(root, row["authoritative_balance_ref"])
        accounts.append(dict(account_id=row["account_id"], currency=row["currency"], reported_balance=balance,
                             available=row["available_amount"], restricted=row["restricted_amount"],
                             access_verified=row["access_verified"], verification_status=row["verification_status"]))
    market = next((row for row in data["market_routes"] if row["market_id"] == market_id), None)
    return {"accounts": accounts, "market": market}


def validate_references(root):
    if not (root / REFERENCES).is_file():
        return
    from jsonschema import Draft202012Validator

    directory = root / "state/economy"
    check(read_json(directory / "balancing-report.json") == report(), "stale synthetic balancing report")
    schema = read_json(directory / "schema.json")
    Draft202012Validator.check_schema(schema)
    data = read_json(root / REFERENCES)
    error = next(Draft202012Validator(schema).iter_errors(data), None)
    check(error is None, error.message if error else "")
    index = {row["id"]: row for row in read_json(root / "index.json")["entries"]}
    for section, key in (("accounts", "account_id"), ("market_routes", "market_id"), ("price_observations", "price_id")):
        ids = [row[key] for row in data[section]]
        check(len(ids) == len(set(ids)), "duplicate reference")
    contemporary = read_json(root / FINANCE)["schema_version"] >= MINIMUM_FINANCE_SCHEMA
    for row in data["accounts"]:
        check(row["owner_id"] == "duskiel" or row["owner_id"] in index, "unknown account owner")
        for ref in row["source_refs"]:
            repository_file(root, ref, "account evidence")
        if not contemporary:
            continue
        balance = reference_value(root, row["authoritative_balance_ref"])
        check(balance is None or type(balance) is int and balance >= 0, "invalid referenced balance")
        check(not row["access_verified"] or row["access_permissions"] and balance is not None, "unverified account access")
        restricted, available = row["restricted_amount"], row["available_amount"]
        check(balance is not None or restricted is available is None, "availability needs a verified balance")
        check(all(n is None or n <= balance for n in (restricted, available)), "availability exceeds balance")
        check(restricted is None or available is None or restricted + available == balance, "restrictions do not reconcile")
    for row in data["market_routes"]:
        check(index.get(row["location_id"], {}).get("type") == "locations", "unknown market location")
        for ref in row["source_refs"]:
            repository_file(root, ref, "market evidence")
    for row in (*data["price_observations"], *data["obligations"]):
        source_evidence(root, row["source_ref"], row["source_quote"])
    for refs in (*data["authorities"].values(), data["banking"]["source_refs"]):
        for ref in refs:
            repository_file(root, ref, "economy authority")
