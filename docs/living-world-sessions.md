# Living World session procedure

## START SESSION

1. Read [AGENTS](../AGENTS.md), [precedence](../governance/precedence.md) and
   the [narration rules](narration-format.md). Verify the repository and current
   main revision. Review branches and generated pages can lag main.
2. Read [checkpoint](../state/checkpoint.json) and [last handoff](../state/next-chat-handoff.md).
   Compare date, time, location, session status, persona, objectives and the last
   chronicle. Stop on a material conflict and identify which evidence is missing.
3. Generate the compact GM page locally with
   `python scripts/campaign_context.py --gm --handoff`. Keep it private.
   The startup reader expects an ended snapshot. An interrupted live session
   requires its actual private receipts and temporary state. Restore a saved private
   [weather ledger](persistent-weather.md) where established. Startup checks the
   saved timestamp against the checkpoint before using a scoped weather view.
   Restore [clothing and exposure](clothing-and-exposure.md) from the private
   session save where established. Retrieve [seasonal life](seasonal-life.md)
   for the established region, location and persona. These reads preserve the
   saved state and the campaign clock.
4. Use `--gm --level 2` with relevant `--participant ID` options to check HP,
   MP, defense, restrictions, conditions, active equipment, companions actually
   present, directed relationships, party decisions, operations and appointments.
   Check the named loadout and item owners before treating equipment as reachable.
   Missing information remains unknown. Retrieve applicable rules and the relevant
   [verification queue](../state/open-verifications.md).
5. Resume the exact last scene only on instruction. Do not replay a completed
   event, spend resources, reset progression or skip to the next appointment.

## During play

Ask what the player intends where needed. Load only current state and
relevant system and entity references. Separate GM truth, actor knowledge,
rumor and evidence. Check permission, skill, equipment, conditions, resource
limits, availability and consent. Preserve NPC independence and Garrun's
command. Determine applicable rolls before resolving actions. Record the first
actual result. Resolve effects before narrating, including fair injury and
mortality. Follow Story Mode with attributed dialogue and independent closed
details for bookkeeping.

Use the existing calendar and VLAS reservations. Count an overlapping physical
interval once. Log independently authorized work, actual consequences, consumed
lots, accounts, travel segments and objective receipts. Keep temporary state
and an ordered private event log. A turn needs no repository commit.

## END SESSION

Stop immediately. Use the exact final played scene, including unresolved
interruptions. Preserve accepted chronology, decisions, outcomes and sources.
Exclude rejected drafts, superseded narration and imagined intervening events.

| Review | Record |
|---|---|
| Checkpoint and chronology | Last date, time, place, persona, session status, party actually present, resource totals and ordered shared-event IDs |
| Weather | Active periods, ground state, observed or simulated transitions, and scoped forecasts at the final played instant |
| Clothing | Owned outfit references, equipped items, garment condition and wetness, authorized repairs, and exposure evidence |
| Seasonal life | Actual activity, commerce, ecology, and schedule outcomes supported by the final played interval |
| Actors | HP, MP by pool, injuries, creature outcomes, XP, level, attributes, mastery, actual certifications and pending choices |
| Goods and money | Equipment condition, access, storage, quantities, provenance, ownership, custody, ledgers, reimbursement and outstanding obligations |
| People and institutions | Directed changes, recognition, commitments, boundaries, company decisions, faction operations and independent assignments |
| Work | Quest terms, objectives, verification, payment, research, training, transport, actual arrivals, interruptions and appointments |
| Evidence | Register established entities, VNIR checks, index changes, character and artwork queue, open questions and private-only receipts |

Mark an unchanged category explicitly. Use `session_bridge.close_review` with
the reviewed final stamp and the fields in `END`. It checks completeness and
returns two separately prepared texts. It does not infer events. Produce the
[Codex implementation packet](end-session-codex-template.md) and the
[next GPT packet](next-session-chat-template.md). Never advance beyond the close.

## Codex reconciliation

1. Verify current main against the packet. Create a dedicated `session/*`
   branch and an isolated candidate checkout. Preserve the original owners
   and capture before-images. Compare the played chronology and unresolved
   evidence. Reconcile only supported changes.
2. Route each effect through its owner using the [authority map](living-world-release.md).
   Assign unique event, transaction and effect identities. Preserve actor,
   persona, evidence, sequence, time and before/after hashes. Related work may
   share an event. Never repost a reward or interval through a second system.
3. Stage every affected owner, updated checkpoint, chronology, handoff, indexes
   and changelog together. Keep private receipts outside the public tree.
   For private batch verification call `session_bridge.reviewed_batch` with the
   candidate root, previous and proposed ledgers, original owner bytes including
   checkpoint and independently reviewed tuples of event ID, domain, claim ID
   and owner path. Verify actual owner semantics with the domain tools. A
   rejected batch publishes nothing. Correct the isolated candidate and recheck
   the whole set. The helper performs no filesystem transaction.
4. Run the release validation commands. Review the complete diff for leaks,
   gaps and stale references. Commit together. On a clean one-parent commit
   run `python scripts/reconcile_events.py` with paired private before and after
   paths where applicable. Use `--allow-calendar` only for an authorized played
   time change backed by a reconciled calendar event. Correct a rejected commit
   before publishing.
5. Open a PR with evidence, tests, unresolved items and a preservation report.
   Do not merge without player approval. Independently verify merged main,
   rerun checks and regenerate the GM handoff before using the updated state.

## Culinary integration

Retrieve culinary context on demand. Before resolving food activity, verify
actual access, evidence, elapsed time, finite supplies and each participant's
consent. END SESSION can receive reviewed culinary claims tied to existing
events in the isolated owner candidate. Preserve pending plans and original
proofs. Closure does not schedule or execute any work.
[Culinary guide](culinary-system.md)

## Seasonal life

START SESSION can load the [seasonal life](seasonal-life.md) context for an established region, location and persona. Check known personal and business commitments, available local records and unresolved conditions before offering activities. At END SESSION, use the activity close review and send only actual evidenced outcomes to the existing owners and shared event workflow. Preserve the final played instant.

Use the [final Living World integration](living-world-integration.md) for the compact scene context, authorized intervals, and separate Codex and GPT close handoffs.

### Detailed Session VI close standard

Use the [evidence preservation requirements](end-session-codex-template.md#preserve-the-detailed-closing-evidence) during END SESSION. Retain all material receipts with their scopes, independently of the compact continuation sheet. During START SESSION recover the matching private evidence and consult the current persona's equipment, capabilities and participants before taking up a pending instruction.
