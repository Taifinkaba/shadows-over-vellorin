"""Load and validate the published holiday definitions."""
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError

if __package__:
    from .calendar_recurrence import DateRule
    from .campaign_calendar import CampaignMoment
    from .cultural_calendar import Adoption, Audience, Holiday, Schedule
    from .validate import ValidationError, read_json, repository_file, require
else:
    from calendar_recurrence import DateRule
    from campaign_calendar import CampaignMoment
    from cultural_calendar import Adoption, Audience, Holiday, Schedule
    from validate import ValidationError, read_json, repository_file, require


def _holiday_from_record(record):
    fields = record.copy()
    rule = fields.pop("date_rule").copy()
    kind = rule.pop("kind")
    month = rule.pop("month")
    anchor = CampaignMoment.from_month(rule.pop("first_year"), month, rule.pop("day", 1))
    if kind == "annual-nth-weekday":
        schedule = Schedule(DateRule("nth-weekday", anchor, **rule), annual_month=month)
    else:
        schedule = Schedule(DateRule(kind, anchor, **rule))
    adoption = tuple(
        Adoption({level: tuple(ids) for level, ids in entry["selectors"].items()},
                 tuple(entry["source_refs"]))
        for entry in fields.pop("adoption")
    )
    audience = Audience(fields.pop("visibility"))
    for key, value in fields.items():
        if isinstance(value, list):
            fields[key] = tuple(value)
    return Holiday(**fields, audience=audience, schedule=schedule, adoption=adoption)


def load_holidays(root=None):
    """Read a validated catalog. This API has no access to private calendar inputs."""
    root = Path(__file__).resolve().parents[1] if root is None else root
    directory = root / "state/holidays"
    schema = read_json(directory / "registry.schema.json")
    data = read_json(directory / "registry.json")
    try:
        Draft202012Validator.check_schema(schema)
    except SchemaError as exc:
        raise ValidationError(f"holiday registry schema: {exc.message}") from exc
    errors = Draft202012Validator(schema).iter_errors(data)
    error = next(errors, None)
    if error is not None:
        raise ValidationError(f"holiday registry {error.json_path}: {error.message}")
    holidays = []
    ids = set()
    names = set()
    for record in data["holidays"]:
        try:
            holiday = _holiday_from_record(record)
        except ValueError as exc:
            raise ValidationError(f"{record['id']}: {exc}") from exc
        name = " ".join(holiday.name.casefold().split())
        require(holiday.id not in ids and name not in names, f"duplicate holiday: {holiday.id}")
        ids.add(holiday.id)
        names.add(name)
        established = holiday.canon_status == "established"
        require(established == (holiday.verification_status == "documented-tradition"),
                f"{holiday.id}: incompatible canon and verification statuses")
        for source in holiday.source_refs:
            repository_file(root, source, holiday.id)
        for adoption in holiday.adoption:
            for source in adoption.source_refs:
                repository_file(root, source, f"{holiday.id} adoption")
        holidays.append(holiday)
    return tuple(holidays)
