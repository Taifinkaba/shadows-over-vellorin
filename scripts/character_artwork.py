"""Decode and verify the production artwork inventory."""
from hashlib import sha256

from PIL import Image

CANDIDATE = "quality-reviewed-candidate"
ART_MIMES = {".png": "image/png", ".webp": "image/webp"}
FORMATS = {".png": "PNG", ".webp": "WEBP"}


def validate_image(path, row, seen, require):
    suffix = path.suffix
    require(suffix in FORMATS, f"{row['id']}: unsupported image type")
    raw = path.read_bytes()
    digest = sha256(raw).hexdigest()
    require(digest not in seen, f"{row['id']}: duplicate production image")
    seen.add(digest)
    try:
        with Image.open(path) as image:
            size, kind = image.size, image.format
            image.load()
    except (OSError, ValueError) as exc:
        raise ValueError(f"{row['id']}: image failed to decode") from exc
    require(kind == FORMATS[suffix] and min(size) > 0, f"{row['id']}: invalid image dimensions or format")
    if row["approval"] == CANDIDATE or row.get("approval_source"):
        require(suffix == ".webp" and 384 <= min(size) <= max(size) <= 2048
                and row["width"] == size[0] and row["height"] == size[1]
                and row["format"] == kind and row["bytes"] == len(raw) and row["sha256"] == digest,
                f"{row['id']}: candidate image metadata mismatch")


ADOPTED = {"approved", "approved-with-interpretation"}
PENDING = {"requires-correction", "requires-regeneration", "pending-player-design"}
REMOVED = {"duplicate", "restricted", "rejected"}


def validate_artwork_adoption(root, manifest, production, ledger, repository_file, require):
    """Enforce inspection provenance independently of the asset's visual content."""
    require(ledger["schema_version"] == 1, "invalid artwork review ledger version")
    source = ledger["source_ref"]
    repository_file(root, source, "artwork adoption authority")
    production_candidates = {row["candidate_artwork"]: row for row in production["owners"].values()
                           if row.get("candidate_artwork")}
    reviews = ledger["reviews"]
    require(production_candidates.keys() <= reviews.keys(), "each original candidate requires a review")
    records = {row["id"]: row for row in manifest}
    for ident, review in reviews.items():
        row = records.get(ident)
        production_entry = production_candidates.get(ident)
        owner_record = production_entry or row or {}
        owner = owner_record.get("entity_id")
        path = owner_record.get("file")
        from_phase_vi = ident.startswith("phase-vi-")
        require(owner is not None and review["artwork_id"] == ident and review["owner"] == owner
                and review["path"] == path and review["reviewed_revision"]
                and review["observation"] and review["source_refs"], f"{ident}: incomplete visual review provenance")
        if from_phase_vi:
            require(review["reviewed_revision"] == ledger["reviewed_revision"], f"{ident}: wrong review baseline")
        for ref in review["source_refs"]:
            repository_file(root, ref, "visual review evidence")
        disposition = review["disposition"]
        if disposition in REMOVED:
            require(row is None, f"{ident}: closed illustration must be out of the artwork registry")
            continue
        require(disposition in ADOPTED | PENDING and row is not None, f"{ident}: invalid artwork disposition")
        require(row["sha256"] == review["reviewed_sha256"] and row["form"] == review["form"]
                and row["era"] == review["era"], f"{ident}: artwork differs from the inspected reference")
        if disposition in ADOPTED:
            correction = review.get("correction", {})
            prior = correction.get("prior_sha256")
            require(prior is None or prior != row["sha256"], f"{ident}: recorded correction needs a replacement image")
            adoption_source = source if from_phase_vi else review.get("approval_source")
            require(adoption_source and row["approval"] == "approved-reference"
                    and row.get("approval_source") == adoption_source and adoption_source in row["source_refs"],
                    f"{ident}: missing artwork adoption approval")
        else:
            require(row["approval"] == CANDIDATE and not row.get("approval_source"),
                    f"{ident}: unresolved illustration cannot be approved")
    preserved = set(ledger["preserved_approved_artwork"])
    require(all(ident in records and records[ident]["approval"] == "approved-reference" for ident in preserved),
            "earlier approved artwork reference has been lost")
    for row in manifest:
        if row.get("approval_source") or (row["approval"] == "approved-reference" and row["id"] not in preserved):
            require(row["id"] in reviews and reviews[row["id"]]["disposition"] in ADOPTED,
                    f"{row['id']}: approval requires a successful review")
