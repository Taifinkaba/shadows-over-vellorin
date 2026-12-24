"""Scoped cultural cuisine, seasonal context, and evidenced recipe acquisition."""
if __package__:
    from .culinary_commerce import _evidence
    from .culinary_system import RecipeDiscovery
    from .validate import require
else:
    from culinary_commerce import _evidence
    from culinary_system import RecipeDiscovery
    from validate import require

ACQUISITION = {"purchase", "instruction", "apprenticeship", "family-knowledge", "trade", "merchant-visit",
               "regional-study", "borrowing", "manuscript", "experiment", "original-development", "reverse-engineering"}


def local_cuisine(records, *, location=None, culture=None, season=None):
    """An association routes context and seasonal candidates, never an individual's taste or stock."""
    if location is None and culture is None:
        return ()
    rows = []
    for tradition in records.values():
        if location in tradition["locations"] or culture in tradition["cultures"]:
            seasonal = tradition["season_refs"]
            state = "unresolved" if season is None or not seasonal else "listed-window" if season in seasonal else "outside-window"
            rows.append({"id": tradition["id"], "status": tradition["status"], "season": state,
                         "recipes": tradition["recipes"], "available_stock": None})
    return tuple(rows)


def recipe_acquisition(catalog, *, actor, persona, recipe_id, method, event_id, access, proof,
                       verified=(), previous_ids=(), study=None, trial=None, owner_receipt=None):
    recipe = catalog.recipes.get(recipe_id)
    require(actor and persona and event_id and event_id not in previous_ids and method in ACQUISITION
            and recipe and recipe["status"] == "established", "recipe acquisition needs a distinct established reference")
    ready = _evidence(access, verified) and _evidence(proof, verified)
    if method in {"experiment", "original-development", "reverse-engineering"}:
        ready = ready and study is not None and trial is not None and _evidence(study, verified) and _evidence(trial, verified)
    if method in {"purchase", "trade", "borrowing", "manuscript"}:
        ready = ready and owner_receipt in verified
    return {"status": "reviewable" if ready else "unresolved", "event_id": event_id, "actor": actor,
            "discovery": RecipeDiscovery(persona, recipe_id, recipe["discovery_ref"],
                                         "accessible-recipe-instructions", proof.refs[0]) if ready else None,
            "practical_mastery": None}
