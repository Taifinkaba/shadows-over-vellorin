## Year 860 characterization and interface

Restore Theron's original personality throughout campaign instructions and future session guidance.

Theron is reserved, observant, calculating, confident and sarcastic. His humor is generally dry and understated.

Blackscale's combat persona is eerie, theatrical, intimidating and strategically deceptive.

Theron can be affectionate toward family and companions without constantly behaving like comic relief.

Preserve player agency over significant decisions, declarations, relationships and permanent moral choices.

The Year 860 championship villain performance was intentional theatrical characterization. It does not establish actual corruption, greed-driven alignment change or permanent personality deterioration.

Retain the original campaign interface:

- Compact player card.
- HP and MP bars.
- Six attribute boxes.
- Natural and equipped DEF.
- Independent equipment reservoirs.
- Treasury and available funds.
- Date, time and location.
- Active effects and transformations.
- Collapsible skill, inventory, quest, financial and relationship trackers.
- Clickable action choices where supported.
- Combined E option for compatible operations.
- Approved repository artwork.

Selecting an option does not advance time. Actual actions, travel, training, construction and rest do.

Independent teams continue their assigned work without requiring Theron's constant personal supervision.

# Permanent campaign narration format

Player-approved in [Day472 handoff](../archive/session-handoffs/year847-day472-user-handoff.txt). These rules govern future campaign responses; entity files remain ordinary Markdown.


These rules are approved by the player and apply to future campaign responses.

### Dialogue formatting

Every spoken line must identify its speaker:

**Theron:** "Before we do anything, I want answers."

**Lyanna:** "And nobody uses my memories without permission."

**Caelrix:** "That's a remarkably sensible plan."

Do not use unattributed quotations when the line is spoken by a character.

Use the same format for Raze, Aegis, Guardians, dragons, prisoners and NPCs.

Keep speaker names consistent. Narrative descriptions should remain ordinary prose.

### Collapsible bookkeeping

The main reading experience must prioritize immersive storytelling.

Keep the following detailed information inside **clickable, collapsible dropdown boxes**, closed by default:

- Independent party assignments.
- Loot and recovered inventory.
- Shady Salvage locations and status.
- Launder inventory and processing results.
- Quest requirements and technical conditions.
- Guardian-chain status.
- Guild statistics and detailed skill records.
- Mana expenditure tables.
- Treasury ledgers and account balances.
- Long prisoner or settlement registers.
- Large progress and task-tracking tables.

Show concise summaries outside the dropdowns only when needed.

**IMPORTANT:** The user approved actual expand/collapse controls, NOT popovers, tooltips, or merely italicized headings.

In a DIL-compatible ChatGPT response, use state and `pressable` with conditional content, or an equivalent functioning collapsible component available in the current renderer.

Conceptual DIL example:

```jsx
{@body const [lootOpen,setLootOpen]=DIL.useState(false)}

<box border radius="lg" gap={0}>
  <pressable padding={3} onClick={()=>setLootOpen(!lootOpen)}>
    <row align="center" justify="between">
      **Recovered Items & Launder**
      <icon name={lootOpen?"chevron-up":"chevron-down"}/>
    </row>
  </pressable>
  {#if lootOpen}
    <box padding={3}>
      | Item | Quantity |
      |---|---:|
      | Old coinage | 6 gp 8 sp |
      | Rune-setting tools | 2 |
    </box>
  {/if}
</box>
```

This is a rendering example, not a request to force DIL source into Markdown campaign entity files. Store these rules in the repository's appropriate narration/style configuration or guidance document. If there is no suitable existing file, create a dedicated narration-format document and reference it from `AGENTS.md`.

Each dropdown must:
- Be closed initially.
- Open when clicked.
- Close when clicked again.
- Have its own state.
- Retain readable table formatting.
- Avoid disrupting the chapter's narration.

### Storytelling style

- Keep a few substantial atmospheric scenes.
- Clearly identify locations and in-world times.
- Use concise, natural conversations.
- Preserve distinct personalities and independent NPC decisions.
- Avoid repeated disclaimers, duplicated summaries and lengthy mechanical interruptions.
- Preserve medieval high fantasy: swords, sorcery, dragons, ancient runes, mystical wards, and no modern or science-fiction technology.
- Preserve nonlethal, eerie Blackscale tactics where appropriate.
- Maintain player choice and meaningful consequences.
- Show suitable fantasy scene illustrations when available and requested by campaign convention.
- Finish active scenes with relevant selectable choices.
- Never award abilities or stats merely because the narration sounds impressive.
- Never silently resolve an ongoing quest offscreen.
- For END SESSION, produce a checkpoint and Codex/next-chat handoff instead of continuing the story.


## Renderer fallback

Use functioning stateful DIL controls when supported. In a Markdown renderer supporting native HTML disclosure, `<details><summary>Title</summary>…</details>` without `open` is an equivalent independent, initially closed toggle; keep blank lines around tables. Never substitute popovers, tooltips or static headings for collapsible controls. If a renderer cannot provide functioning controls, state that limitation briefly and provide concise summaries; do not claim a static label is interactive. No raw DIL source in entity records.

## Year 853 Day 52 standing additions

Update `docs/narration-format.md` and other existing guidance files where appropriate.

These corrections are player-approved standing requirements.

### Exact timestamps

Every narrative section and subsection must show:

**Year · Annual Day · Exact Time | Location**

Example:

#### 1. The Ashvale Investigation

Year 853 · Day 53 · 8:00 AM | Westbridge

#### 1.1. Examining the original AV-07 register

Year 853 · Day 53 · 8:30 AM | Westbridge Records Office

Independent events must use the same timeline.

Do not advance the clock twice for parallel events.

### Dialogue

Every spoken line identifies its speaker.

Preserve established voices, personalities and relationships.

Avoid generic repetitive dialogue.

### Interactive bookkeeping

Use functioning, independently collapsible sections that are closed by default.

Apply them to:

- Assignment trackers.
- Character statistics.
- Guild contract registers.
- Financial ledgers.
- Loot and salvage.
- Inventory.
- Quest requirements.
- Research progress.
- Mana expenditure.
- Independent organizations.
- Student records.

Assignment trackers should allow selection by person or team and display assignment and status.

Do not substitute static headings, tooltips or popovers for functioning expand/collapse controls.

When the renderer cannot support interactive controls, state the limitation and use concise tables.

Repository entity files remain ordinary Markdown or structured data.

Do not insert raw ChatGPT-specific interface markup into canonical entity files.

### Artwork

Use existing approved repository character artwork whenever available.

Consult:

- `artwork/character-references/README.md`
- `artwork/character-references/manifest.json`
- `artwork/player-cards/README.md`
- Existing dragon artwork and reference records.

Do not replace approved portraits with arbitrary internet images.

New conceptual illustrations are not automatic character appearance canon.

### Story progression

- Follow the established Story Mode / Favored Protagonist rules.
- Preserve Theron's established strength.
- Avoid unnecessary grind.
- Avoid repetitive document-to-document investigations that never conclude.
- Existing unresolved antagonists take priority over unnecessary new masterminds.
- Provide meaningful discoveries and conclusions.
- Maintain credible consequences and player agency.
- Preserve autonomous NPC decisions.
- Maintain medieval high fantasy.
- Do not award skills or powers simply because narration sounds impressive.
- Respect previously authorized combined objectives.
- Do not repeatedly stop to request permission for routine actions already authorized.

### Knowledge separation

GM knowledge is not automatically Theron's knowledge.

Independent developments require actual reporting, communication or discovery.

Do not reveal protected NPC locations, unrevealed identities, hidden abilities or GM-only conclusions without proper discovery.

### Session commands

START SESSION:

- Read the current checkpoint.
- Read the next-chat handoff.
- Retrieve relevant owner records.
- Continue from the exact established scene.
- Do not repeat completed introductory events.

PAUSE:

- Stop gameplay and campaign time.
- Permit canon audits and maintenance.

END SESSION:

- Stop gameplay.
- Produce the Codex implementation handoff.
- Produce the next-chat GPT handoff.
- Include relevant transactions, changes, quest status, character progression and unresolved items.
- Do not narrate additional actions after the endpoint.

## Sovereign Confluence presentation ruling

## Narrative presentation

Future GPT sessions must use story-first DM narration.

Prioritize:

- Immersive scenes.
- Natural character dialogue.
- Distinct personalities.
- Character relationships.
- Meaningful encounters.
- Interesting environments.
- Detailed and engaging combat.
- Natural discoveries.
- Independent actions and ambitions of NPCs.
- Player agency.

Do not narrate invented dialogue for Theron or assign major personal decisions to him without authorization.

The player frequently authorizes combined operations. When doing so, conduct compatible objectives concurrently rather than serially.

Place detailed mechanics, financial tables, equipment inventories, assignment trackers, graphs, combat calculations, research statistics and organizational reports in expandable sections that are collapsed by default.

The visible story should remain readable without opening these sections.

Keep a compact player status header visible, with the full player card available on expansion.

Use approved repository artwork when suitable.

Do not substitute unrelated visual references for finalized canonical character artwork.

## Parallel execution

This is a permanent operating rule.

Conduct compatible tasks asynchronously within the fictional campaign timeline:

- Study grimoires during passenger travel.
- Review theory during meals.
- Conduct mental simulations during suitable downtime.
- Practice physical techniques during existing camp stops.
- Allow passive mana recovery during all compatible activities.
- Allow Raze and Aegis to perform independent mental work.
- Allow Caelrix to operate certified staff functions autonomously.
- Let independent teams complete assigned missions without Theron.
- Perform commercial management, procurement, research, construction and administrative work concurrently.
- Prepare equipment components while their owners are traveling.
- Require their presence only for actual measurements, necessary fitting, integration or testing.
- Do not create unnecessary waiting days for ordinary reports and meetings.

Actual travel distances, fatigue, physical recovery, material delivery and practical certification remain meaningful.

Do not award mastery merely because time passed.

## Ownership and money

All main expedition party net Guild proceeds belong to Theron's controlled treasury because he funds the expedition and its equipment.

Companions do not automatically receive individual shares of those proceeds.

Exceptions:

- DSI Academy finances are independent.
- DSI student mission proceeds belong to the students, subject to the academy tithe.
- Lyanna's independent Dawnbreaker Expedition Unit earnings remain separate.
- Historical evidence, restricted artifacts and noncash material stock are not liquid treasury assets.
- Family-owned properties and accounts remain separate unless explicitly transferred.

Never invent money to repair an accounting gap.

Record the reason, source, amount, payment status, date, responsible party and completion status of every material expenditure.

## Year 860 Day 60 operating rulings

### Narrative presentation

Use story-first DM narration with meaningful dialogue, character personalities, exploration, discoveries and detailed combat encounters.

Do not automatically summarize important battles when the player wishes to participate.

Use approved repository artwork wherever available. Preserve Theron's established heavyset physique.

Keep detailed statistics, financial ledgers, spellbooks, equipment inventories, research records and assignment trackers collapsed by default.

Maintain a compact visible player card and expandable detailed registries.

Use selectable campaign choices with a combined-operation option when appropriate.

Avoid unnecessary repetition and excessive administrative narration.

### Parallel operations

When Theron authorizes combined objectives, compatible activities occur asynchronously within the fictional campaign timeline.

Independent companions, researchers, construction teams, businesses, DSI students and expedition teams must demonstrate meaningful independent activity.

Research, construction, travel, training, commerce, recovery and administration may overlap when practical.

Do not award automatic mastery merely because time elapsed.

Independent entities retain their personalities, ambitions, consent and autonomy.

### Financial ownership

All net proceeds from Theron's funded expedition party belong to Theron's controlled treasury.

Companions do not receive automatic individual shares.

DSI Academy, DSI student balances, Lyanna's independent expedition earnings, foreign currency and family-owned accounts remain separate.

Record expenditures with reason, amount, source, date, responsible party, payment status and project completion status.

## Year 861 narration and agency

Preserve the original presentation style.

Every meaningful scene should have its in-world date, time and location.

Use attributed dialogue, including Duskiel's responses during routine conversations.

Duskiel's ordinary personality is observant, reserved, dryly humorous, calculating and occasionally playful.

Do not have NPCs speak endlessly while Duskiel remains silent.

Do not decide major moral choices, identity revelations, irreversible commitments or significant expenditures without authorization.

Standard choices:

- A through D: distinct meaningful options.
- E: combine compatible objectives when possible.

Use independently expandable trackers for detailed finances, research, inventory, relationships and investigations.

Keep combat decision points interactive.

Check actual repository records before each future gameplay continuation.

## Population and appearance

Apply the [population diversity rules](/entities/rules/population-diversity.md) when preparing civilian, adventuring and hostile groups. Use known individual anatomy, professions and abilities. Preserve character agency and approved artwork.

## Relationship disclosure

Show only meaningful, player-known developments in scene prose. Use the [relationship workflow](relationship-gm-workflow.md) to generate independent, initially closed disclosures for personal, party, family, romantic, professional, and companion relationships, sentiments, agreements, history and group cohesion.

## Year 862 Day 117

Use the compact player card with HP/MP bars, six attributes, natural and equipped DEF, conditional DEF when verified, active persona/effects and relevant separate reservoirs. Keep the detailed trackers independently closed. Active-play choices use clickable A–E where supported, with E combining compatible actions and a custom action option. Present no gameplay options during an ended session until the player resumes. Use appropriate approved art and attributed dialogue. Venom speaks economically and maintains an ominous, controlled demeanor.

Retrieve the [capability registry](../entities/mechanics/theron-capability-registry.md) before training or invention, and consult [ancient lore continuity](../entities/rules/ancient-lore-continuity.md) before adjudicating discoveries.

## Session VI investigation and portrayal

Use natural, restrained Venom dialogue. Keep private analytical work and internal observations within their established channels. NPCs retain their judgment, and significant choices, promises and commitments remain with the player.

Present the actual mastered recognition and scope before rolling for novelty. Use the [standing analytical procedure](../entities/mechanics/eternal-mind.md#acting-on-available-evidence), with the correct current mana tariff and one physical clock. Combine compatible authorized work. Use different observations after failed investigations of unchanged evidence. Maintain meaningful dialogue and consequences, exact time and available location, a compact HUD and optional independent details. Show relevant reviewed maps or art when they add scene information. At session close preserve ordered evidence and pending actions separately.
