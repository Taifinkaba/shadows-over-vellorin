"""Garment definitions, fit, layering, and outfit references to existing inventory."""
from copy import deepcopy
from dataclasses import replace
from math import isfinite
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

if __package__:
    from .inventory import Change, item_index, stage
    from .validate import read_json, repository_file
else:
    from inventory import Change, item_index, stage
    from validate import read_json, repository_file

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = Path("state/clothing")
LAYERS = ("base", "everyday", "insulating", "outer", "specialized")
CATEGORIES = (
    "shirt", "tunic", "trousers", "skirt", "dress", "robe", "vest", "jacket", "coat", "cloak",
    "undergarments", "socks", "stockings", "footwear", "summer-lightweight", "breathable",
    "spring-rainwear", "autumn-layers", "winter-coat", "insulated", "waterproof-outerwear",
    "wind-resistant", "fur-lined", "travel", "riding", "workwear", "blacksmith", "agricultural",
    "merchant", "medical", "cooking", "hunting", "formal", "ceremonial", "religious", "festival",
    "nightwear", "protective", "magical",
)
OCCASIONS = ("everyday", "travel", "summer", "winter", "rain", "combat", "work", "formal",
             "festival", "religious", "sleep", "private", "custom")
MEASUREMENTS = ("height", "chest", "bust", "underbust", "waist", "hips", "shoulder_width",
                "arm_length", "leg_length", "foot_length", "foot_width", "neck")
PROPERTIES = ("insulation_clo", "breathability", "water_resistance", "wind_resistance",
              "moisture_absorption", "drying_rate", "mobility")
ALLOWED_FIT = {"custom-fitted", "comfortable", "loose", "tight"}
MAINTENANCE = ("wash", "dry", "clean", "repair", "tailor", "replace-material", "seasonal-storage", "inspect")


def _finite(value):
    if isinstance(value, float) and not isfinite(value):
        raise ValueError("nonfinite clothing value")
    if isinstance(value, dict):
        for item in value.values():
            _finite(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _finite(item)


def nonblank(value, message):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(message)
    return value


def _owned(item, actor):
    return (item is not None and item.owner == actor and item.quantity_precision == "exact"
            and item.quantity == 1)


class ClothingCatalog:
    """Public definitions and references. Individual measurements stay with trusted callers."""

    def __init__(self, registry, schema):
        Draft202012Validator.check_schema(schema)
        self._defs = schema["$defs"]
        self.validate("registry", registry)
        self._registry = deepcopy(registry)
        self._definitions = {row["definition_id"]: row for row in self._registry["garments"]}
        if len(self._definitions) != len(registry["garments"]):
            raise ValueError("duplicate garment definition")
        for row in self._definitions.values():
            if any(low > high for low, high in row["measurements_cm"].values()):
                raise ValueError("reversed garment fit range")

    @classmethod
    def load(cls, root=ROOT):
        catalog = cls(read_json(root / DIRECTORY / "registry.json"), read_json(root / DIRECTORY / "schema.json"))
        for row in catalog._registry["garments"] + catalog._registry["tailoring"]:
            repository_file(root, row["source_ref"], "clothing source")
        return catalog

    def validate(self, name, value):
        _finite(value)
        try:
            Draft202012Validator({"$defs": self._defs, "$ref": f"#/$defs/{name}"}).validate(value)
        except ValidationError as error:
            path = ".".join(map(str, error.absolute_path))
            raise ValueError(f"clothing {name} {path}: {error.message}") from error

    def garment(self, item):
        return deepcopy(self._definitions.get(item.definition_id))

    def tailoring(self, region=None):
        """Route to existing specialists, with no asserted stock, availability, or price."""
        return tuple(dict(row, stock=None, prices=None, availability=None, delivery=None)
                     for row in self._registry["tailoring"] if region in (None, row["region_id"]))

    def fit(self, garment, body, *, review=None):
        """Use sourced anatomy and dimensional ranges, with optional individual fit evidence."""
        self.validate("body", body)
        features = body["features"]
        compatible = garment["species"]
        if compatible and body["species"] is not None and body["species"] not in compatible:
            return "incompatible"
        if features is not None:
            if set(features) & set(garment["blocked_features"]):
                return "incompatible"
            if set(garment["required_features"]) - set(features):
                return "incompatible"
        region_weights = body["regions"]
        if region_weights is not None and not garment["coverage"].keys() <= region_weights.keys():
            return "incompatible"
        bounds = garment["measurements_cm"]
        measured = body["measurements_cm"]
        if any(dimension in measured and measured[dimension] is not None
               and not low <= measured[dimension] <= high
               for dimension, (low, high) in bounds.items()):
            return "incompatible"
        if review is not None:
            self.validate("fitReview", review)
            return review["fit"]
        if ((compatible and body["species"] is None)
                or (features is None and (garment["required_features"] or garment["blocked_features"]))
                or region_weights is None or not bounds
                or any(measured.get(dimension) is None for dimension in bounds)):
            return "unknown"
        ratios = [(measured[dimension] - low) / (high - low) for dimension, (low, high) in bounds.items()
                  if high > low]
        if any(ratio >= 0.85 for ratio in ratios):
            return "tight"
        if ratios and all(ratio <= 0.15 for ratio in ratios):
            return "loose"
        return "comfortable"

    def inspect(self, inventory, actor, item_ids, body, *, wetness=None, fit_reviews=None, occupied=()):
        """Report current fit and effective protection for an explicit set of owned instances."""
        entries = item_index(inventory.items)
        ids = tuple(item_ids)
        if len(set(ids)) != len(ids):
            raise ValueError("garment repeated in outfit")
        reviews = fit_reviews or {}
        wetness = wetness or {}
        rows, gear, issues, layers, slots = [], [], [], {}, set()
        for external in occupied:
            self.validate("occupied", external)
            if external["slot"] in slots:
                raise ValueError("duplicate externally occupied slot")
            slots.add(external["slot"])
            for region, fraction in external["coverage"].items():
                tag = external["layer"], region
                layers[tag] = layers.get(tag, 0) + fraction
            if thermal := external.get("thermal"):
                gear.append(dict(item_id=f"external-{external['slot']}", garment=external | {
                    "properties": thermal["properties"]}, fit="comfortable", wetness=thermal["wetness"],
                    integrity=None, maximum_integrity=None, condition=thermal["condition"]))
        for ident in ids:
            item = entries.get(ident)
            if not _owned(item, actor):
                issues.append((ident, "missing-or-unowned"))
                continue
            garment = self.garment(item)
            if garment is None:
                issues.append((ident, "unverified-definition"))
                continue
            fit = self.fit(garment, body, review=reviews.get(ident))
            if garment["slot"] in slots:
                issues.append((ident, "slot-conflict"))
            slots.add(garment["slot"])
            for region, fraction in garment["coverage"].items():
                tag = garment["layer"], region
                layers[tag] = layers.get(tag, 0) + fraction
                if layers[tag] > 1 + 1e-9:
                    issues.append((ident, f"layer-conflict:{region}"))
            if fit not in ALLOWED_FIT:
                issues.append((ident, fit))
            water = wetness.get(ident)
            self.validate("wetness", water)
            usable = item.condition not in {"ruined", "destroyed", "broken"} and item.integrity != 0
            if not usable:
                issues.append((ident, "unusable"))
            label = wetness_label(water)
            rows.append(dict(item_id=ident, garment=garment, fit=fit, wetness=water, wetness_label=label,
                             equipped=item.equipped, condition=item.condition, integrity=item.integrity,
                             maximum_integrity=item.maximum_integrity,
                             maintenance=maintenance_needs(item, garment, label)))
        return dict(items=tuple(rows), gear=tuple(gear), issues=tuple(issues), compatible=not issues,
                    protection=protection([*rows, *gear], body["regions"]) if not issues else None)

    def stage_outfit(self, inventory, outfit, body, *, fit_reviews=None, occupied=(),
                     inventory_id, event_id, sequence, at, evidence, context):
        """Return a normal inventory equipment receipt for resolved, authorized play."""
        self.validate("outfit", outfit)
        actor = outfit["owner_id"]
        if context.get("actor") != actor:
            raise ValueError("outfit owner must authorize equipment changes")
        desired = set(outfit["item_ids"])
        if not desired <= set(context.get("permitted_equipment", ())):
            raise ValueError("outfit contains equipment unavailable to the acting persona")
        if any(review["source_ref"] not in context.get("verified_evidence", ())
               for review in (fit_reviews or {}).values()):
            raise ValueError("individual fit review is unverified")
        current = set()
        external_equipment = False
        for item in inventory.items:
            if not (item.equipped and item.owner == actor):
                continue
            if item.definition_id in self._definitions:
                current.add(item.item_id)
            else:
                external_equipment = True
        if external_equipment and not context.get("verified_equipment_layout"):
            raise ValueError("established equipment layers require scene review")
        report = self.inspect(inventory, actor, outfit["item_ids"], body, fit_reviews=fit_reviews, occupied=occupied)
        if not report["compatible"]:
            raise ValueError(f"outfit cannot be equipped: {report['issues']}")
        changes = []
        for item in inventory.items:
            if item.item_id not in current.symmetric_difference(desired):
                continue
            if item.item_id in desired:
                if item.custodian not in (None, actor) and item.item_id not in context.get("verified_custody", ()):
                    raise ValueError("equipping a held garment requires verified custody")
                changes.append(Change("equip", item.item_id, replace(
                    item, equipped=True, carrier=actor, container=None, custodian=actor,
                    location=context.get("equipment_location", item.location))))
            else:
                changes.append(Change("unequip", item.item_id, replace(item, equipped=False)))
        if not changes:
            return None
        return stage(inventory, inventory_id=inventory_id, event_id=event_id, sequence=sequence,
                     at=at, changes=changes, evidence=evidence, context=context)

    def save_outfit(self, state, inventory, outfit, *, actor, authorization_ref):
        self.validate("state", state)
        self.validate("outfit", outfit)
        nonblank(authorization_ref, "outfit save requires owner authorization")
        if outfit["owner_id"] != actor or outfit["authorization_ref"] != authorization_ref:
            raise ValueError("outfit owner and approval must match")
        index = item_index(inventory.items)
        if any(not _owned(index.get(key), actor) or self.garment(index[key]) is None
               for key in outfit["item_ids"]):
            raise ValueError("saved outfit must reference owned garment instances")
        result = deepcopy(state)
        previous = result["outfits"].get(outfit["id"])
        if previous and previous["owner_id"] != actor:
            raise ValueError("outfit belongs to someone else")
        result["outfits"][outfit["id"]] = deepcopy(outfit)
        return result

    def wardrobe(self, state, inventory, actor, body, *, wetness=None, fit_reviews=None,
                 season=None, occasion=None, observer=None, occupied=()):
        """Owner-scoped wardrobe recommendations and current equipment without mutation."""
        if observer != actor:
            return dict(status="restricted", equipped=None, outfits=())
        ids = [item.item_id for item in inventory.items
               if item.owner == actor and item.equipped and item.definition_id in self._definitions]
        current = self.inspect(inventory, actor, ids, body, wetness=wetness, fit_reviews=fit_reviews, occupied=occupied)
        options = []
        for row in state["outfits"].values():
            if row["owner_id"] != actor:
                continue
            view = self.inspect(inventory, actor, row["item_ids"], body, wetness=wetness,
                                fit_reviews=fit_reviews, occupied=occupied)
            season_match = None if season is None or not row["seasons"] else season in row["seasons"]
            occasion_match = None if occasion is None or not row["occasions"] else occasion in row["occasions"]
            options.append(dict(id=row["id"], name=row["name"], category=row["category"],
                                seasonal_match=season_match, social_match=occasion_match,
                                preferred=row["preferred"], **_wearable_view(view)))
        options.sort(key=lambda row: (not row["compatible"], row["seasonal_match"] is False,
                                      row["social_match"] is False, row["preferred"] is not True, row["name"]))
        return dict(status="available", equipped=_wearable_view(current), outfits=tuple(options))


def _wearable_view(report):
    # Raw fit measurements, anatomy, and sources never enter persona-facing outfit views.
    keys = ("item_id", "fit", "wetness_label", "equipped", "condition", "maintenance")
    items = tuple({key: row[key] for key in keys} | {"name": row["garment"]["name"]} for row in report["items"])
    return {key: value for key, value in report.items() if key not in {"gear", "items"}} | {"items": items}


def wetness_label(value):
    if value is None:
        return None
    return ("dry" if value < 0.08 else "slightly-damp" if value < 0.25 else
            "damp" if value < 0.5 else "wet" if value < 0.8 else "saturated")


def maintenance_needs(item, garment, label):
    needs = []
    if label not in (None, "dry"):
        needs.append("dry")
    if item.condition in {"dirty", "soiled"}:
        needs.append("clean")
    if (item.condition in {"torn", "damaged", "broken"}
            or (item.integrity is not None and item.maximum_integrity
                and item.integrity / item.maximum_integrity < 0.7)):
        needs.append("repair")
    if item.condition is None or label is None:
        needs.append("inspect")
    if "repair" in needs and garment["repair_requirements"]:
        needs.extend(garment["repair_requirements"])
    return tuple(needs)


def maintenance_request(catalog, inventory, actor, ident, kind, *, service_ref=None):
    """Plan verified work through inventory, time, service and financial owners."""
    item = item_index(inventory.items).get(ident)
    if kind not in MAINTENANCE or not _owned(item, actor) or catalog.garment(item) is None:
        raise ValueError("maintenance requires an owned garment and a supported operation")
    return dict(item_id=ident, actor=actor, operation=kind, service_ref=service_ref,
                price=None, elapsed_minutes=None, materials=None, availability=None)


def _property(row, key):
    base = row["garment"]["properties"][key]
    if base is None:
        return None
    if key in {"insulation_clo", "wind_resistance", "water_resistance"}:
        if row["integrity"] is not None and row["maximum_integrity"]:
            base *= min(1, row["integrity"] / row["maximum_integrity"])
        if row["condition"] in {"torn", "damaged"}:
            base *= 0.7
    if key == "insulation_clo":
        if row["wetness"] is None and base:
            return None
        base *= (1 - 0.65 * (row["wetness"] or 0)) * (
            0.78 if row["fit"] == "tight" else 0.9 if row["fit"] == "loose" else 1)
    return base


def protection(rows, regions):
    if regions is None:
        return None
    weights = sum(regions.values())
    summary = {}
    for region in regions:
        present = sorted(((row, row["garment"]["coverage"][region]) for row in rows
                          if region in row["garment"]["coverage"]),
                         key=lambda entry: (LAYERS.index(entry[0]["garment"]["layer"]), entry[0]["item_id"]))
        values = dict(coverage=0., insulation_clo=0., wind_resistance=0., water_resistance=0.,
                      breathability=1., mobility=1.)
        for index, (row, fraction) in enumerate(present):
            values["coverage"] += (1 - values["coverage"]) * fraction
            for key in ("insulation_clo", "wind_resistance", "water_resistance", "breathability", "mobility"):
                value = _property(row, key)
                if values[key] is None or value is None:
                    values[key] = None
                elif key == "insulation_clo":
                    values[key] += fraction * value * (0.72 ** index)
                elif key in {"wind_resistance", "water_resistance"}:
                    values[key] += (1 - values[key]) * fraction * value
                else:
                    values[key] *= 1 - fraction * (1 - value)
        summary[region] = values
    result = {}
    for key in ("coverage", "insulation_clo", "wind_resistance", "water_resistance", "breathability", "mobility"):
        values = [(summary[region][key], weight) for region, weight in regions.items()]
        result[key] = (round(sum(value * weight for value, weight in values) / weights, 6)
                       if all(value is not None for value, _ in values) else None)
    return dict(result, regional=summary)


def wardrobe_context(root, persona, *, catalog=None, state=None, inventory=None, body=None,
                     season=None, occasion=None, fit_reviews=None, occupied=()):
    """A trusted join to existing inventory, or the published evidence-scoped references."""
    reference_path = root / "state/cultures/wardrobe.json"
    entries = read_json(reference_path)["outfits"] if reference_path.is_file() else ()
    reference = tuple({key: row[key] for key in ("outfit_id", "outfit_name", "outfit_category", "source_refs")}
                      for row in entries if row["owner_id"] == persona and row["visibility"] == "reviewed-reference")
    if inventory is None or state is None or body is None:
        return dict(status="unestablished", equipped=None, outfits=(), exposure=None, references=reference)
    owner = catalog if catalog is not None else ClothingCatalog.load(root)
    owner.validate("state", state)
    moisture = {ident: row["wetness"] for ident, row in state["garments"].items()}
    view = owner.wardrobe(state, inventory, persona, body, wetness=moisture, observer=persona,
                           season=season, occasion=occasion, fit_reviews=fit_reviews, occupied=occupied)
    return dict(view, exposure=deepcopy(state["actors"].get(persona)), references=reference)
