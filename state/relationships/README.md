# Public relationship store

[Registry](registry.json) routes sparse baseline records, social profiles, the append-only event ledger and group records. [Schemas](schema) define version 1. [Migration inventory](migration/inventory.json) catalogs reviewed entity sources and unassessed coverage. The [data dictionary](/docs/relationship-data-dictionary.md) explains corrections and ownership.

Run `python scripts/migrate_relationships.py` to reproduce the initial migration. The explicit `--write-initial` flag creates missing initial files and reports modifications. Runtime calculations and context generation are read-only. The store has no private backend.
