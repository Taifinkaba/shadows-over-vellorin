# Character and artwork design review

The original implementation snapshot is preserved below. See [Phase II population enrichment](character-population-enrichment.md) for current coverage, recovery and design decisions.

The [proposal queue](/state/characters/design-queue.json) contains individualized drafts for recurring companions, the Thornroot household, underworld contacts, an artisan and two legacy figures. These are proposals for individual or batch approval. They establish neither historical scenes nor new stats, equipment, abilities, genealogy, identities or personal ties. The character audit lists other individuals requiring more evidence or future design choices.

The [artwork manifest](/state/characters/artwork.json) routes 42 repository images to verified owners. The existing 26 approved reference portraits retain their original source manifest. Other gallery images remain artistic interpretations, with the chained Vaeltharion portrait assigned to its historical true-dragon era. Existing original cards and artwork never supersede current prose or equipment.

The reported Veyla, Elira and Iselle portraits await actual file bytes and adoption review. The manifest reserves destinations and keeps blank current file fields. Once approved, verify the actual image and provenance before adding a public URL. Use `python scripts/character_context.py veyla-thornroot --mode artwork` for a prompt grounded in reviewed physical details. Use `--gm-local` for separate evidence status on supplied designs. Keep unknown clothing and exact anatomy open.
