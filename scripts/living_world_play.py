"""Authorized interval candidates and session review through the existing domain owners."""
from dataclasses import dataclass
from random import SystemRandom

if __package__:
    from .campaign_calendar import CampaignMoment, checkpoint_view
    from .combat_resolution import authorize, d20, sourced_check
    from .everyday_life import close_activity_review, plan_downtime
    from .living_travel import clothing_inputs, weather_inputs
    from .session_bridge import close_review, reviewed_batch
else:
    from campaign_calendar import CampaignMoment, checkpoint_view
    from combat_resolution import authorize, d20, sourced_check
    from everyday_life import close_activity_review, plan_downtime
    from living_travel import clothing_inputs, weather_inputs
    from session_bridge import close_review, reviewed_batch


@dataclass(frozen=True)
class WornExposure:
    """Existing wearer, inventory and evidence for one authorized interval."""
    actor: str
    inventory: object
    body: dict
    context: dict
    evidence: tuple
    assessment: dict


def resolve_interval(start, end, *, now, slots, authorized_play, authority_ref,
                     weather_model=None, weather_state=None, region=None,
                     exposure_model=None, exposure_state=None, wearers=(), **schedule_authorities):
    """Return candidates and one elapsed duration. The checkpoint owner applies actual play."""
    schedule = plan_downtime(start, end, slots, now=now, authorized_play=authorized_play,
                             authority_ref=authority_ref, **schedule_authorities)
    wearers = tuple(wearers)
    permitted = set(schedule_authorities.get("actor_permissions", ()))
    if len({row.actor for row in wearers}) != len(wearers) or any(row.actor not in permitted for row in wearers):
        raise ValueError("each wearer must be authorized and appear once")
    if wearers and (exposure_model is None or exposure_state is None):
        raise ValueError("authorized wearer review needs its existing exposure owner")
    if (weather_state is None) != (weather_model is None):
        raise ValueError("weather requires its existing model and saved state together")
    if weather_state is not None:
        weather_model.validate_state(weather_state)
        if weather_state["through"] is not None and weather_state["through"] != start.absolute_minute:
            raise ValueError("weather and campaign clocks must agree before play")
    current, travel, wear = start, [], {}
    while current < end and ((weather_state is not None and weather_state["through"] is not None) or wearers):
        boundary = CampaignMoment.from_minutes((current.absolute_minute // 60 + 1) * 60)
        step_end = min(end, boundary)
        active_weather = weather_state is not None and weather_state["through"] is not None
        if active_weather and region is not None:
            snapshot = weather_model.snapshot(weather_state, region, current)
            transition = snapshot.get("expected_end")
            if transition is not None:
                step_end = min(step_end, CampaignMoment.from_minutes(transition))
        else:
            snapshot = None
        for row in wearers:
            options = dict(row.assessment)
            options.pop("immersion", None)
            input_review = clothing_inputs(exposure_model.assess(
                exposure_state, row.inventory, row.actor, row.body, projection=snapshot, at=current,
                verified_evidence=row.context["verified_evidence"], **options,
            ))
            exposure_state = exposure_model.advance(
                exposure_state, row.inventory, row.actor, row.body, current, step_end,
                event_id=f"{authority_ref}:{row.actor}:{current.absolute_minute}",
                evidence=row.evidence, context=row.context, projection=snapshot, **row.assessment,
            )
            wear[row.actor] = {"assessed_at": current.stamp(), "input": input_review,
                               "review_at": step_end.stamp(), "result": exposure_state["records"][-1]}
        if snapshot is not None:
            conditions = weather_inputs(snapshot)
            # Changes describe physical route conditions. Wearer risks stay separate.
            if not travel or travel[-1]["conditions"] != conditions:
                travel.append({"as_of": current.stamp(), "conditions": conditions})
        if active_weather:
            weather_state = weather_model.advance(weather_state, current, step_end,
                                                  authorization_ref=authority_ref)
        current = step_end
    return {"elapsed_minutes": schedule.elapsed_minutes, "as_of": end.stamp(), "schedule": schedule,
            "weather": weather_state, "exposure": exposure_state, "route_conditions": tuple(travel),
            "wearer_review": wear}


def resolve_check(*, check_id, previous_ids=(), modifiers, context, actor, target, rule_ref,
                  tie_succeeds, threshold=None, opposing_roll=None, opposing_modifiers=None, rng=None):
    """Resolve one sourced D&D check. A test roller is explicitly labeled."""
    if not check_id or check_id in previous_ids:
        raise ValueError("check already resolved or missing its stable ID")
    authorize(context, actor, target, (rule_ref,))
    if (threshold is None) == (opposing_roll is None):
        raise ValueError("verify exactly one DC or opposing result before rolling")
    if not all(type(value) is int for value in modifiers.values()):
        raise ValueError("invalid check modifier")
    if (threshold is not None and type(threshold) is not int) or type(tie_succeeds) is not bool:
        raise ValueError("invalid check DC or rules")
    if opposing_roll is not None and (type(opposing_roll) is not int or not 1 <= opposing_roll <= 20
            or opposing_modifiers is None or not all(type(value) is int for value in opposing_modifiers.values())):
        raise ValueError("invalid opposing check")
    result = sourced_check(d20(SystemRandom() if rng is None else rng), modifiers, tie_succeeds=tie_succeeds,
                           context=context, actor=actor, target=target, rule_ref=rule_ref, threshold=threshold,
                           opposing_roll=opposing_roll, opposing_modifiers=opposing_modifiers)
    return {"id": check_id, "die": "d20", "source": "system-random" if rng is None else "supplied-roller",
            **result}


def review_close(root, report, last_played, *, stopped=False, weather_model=None, weather_state=None,
                 exposure_model=None, exposure_state=None, activities=(), authorized_play=False,
                 resolved_activity_refs=(), previously_used=(), candidate_review=None, culinary_claims=(), culinary_events=()):
    """Prepare a private close packet and optional isolated owner review. Never apply it."""
    if stopped is not True or last_played.get("status") != "ENDED":
        raise ValueError("close requires the exact ended checkpoint")
    calendar = checkpoint_view(last_played)
    if calendar is None:
        raise ValueError("close requires a normalized final campaign instant")
    at = CampaignMoment.from_stamp({"year": calendar["year"], "day": calendar["annual_day"],
                                    "time": last_played["time"]})
    review = dict(report)
    review.setdefault("implementation_handoff", "Reviewed reconciliation packet.")
    review.setdefault("next_session_handoff", "Resume from the final reconciled checkpoint.")
    implementation, continuation = close_review(review, last_played, stopped=stopped)
    if (weather_model is None) != (weather_state is None) or (exposure_model is None) != (exposure_state is None):
        raise ValueError("a private save requires its original authority")
    weather_save = weather_model.close(weather_state, at) if weather_model is not None else None
    clothing_save = exposure_model.review_close(exposure_state, at) if exposure_model is not None else None
    activity_review = close_activity_review(activities, at, authorized_play=authorized_play,
                                            resolved_refs=resolved_activity_refs, previously_used=previously_used)
    if __package__:
        from .culinary_context import closure_review
    else:
        from culinary_context import closure_review
    culinary = closure_review(culinary_claims, at=at, verified_events=culinary_events)
    if culinary and candidate_review is not None:
        if not set(culinary) <= set(candidate_review["expected"]):
            raise ValueError("missing verified culinary effects in owner candidate")
    reviewed = reviewed_batch(root, **candidate_review) if candidate_review is not None else None
    endpoint = f'{calendar["date_label"]} · {calendar["time_label"]} · {last_played["location"]}'
    code_sections = ("chronology", "events", "new_entities", "resources", "finances", "inventory",
                     "progression", "relationships", "creatures", "operations", "travel",
                     "research", "quests", "uncertainties")
    changes = tuple(f'{key.replace("_", " ").title()} · {review[key]}' for key in code_sections)
    implementation = "\n".join(("Codex reconciliation packet", endpoint, *changes,
        f"Private saves · weather {weather_save is not None} · clothing {clothing_save is not None}",
        f"Resolved activities · {len(activity_review)}",
        *((f"Culinary owner claims · {len(culinary)}",) if culinary else ()),
        "Run owner validators and shared-event reconciliation on the isolated candidate.", implementation))
    continuation = "\n".join(("GPT continuation · private scene context", endpoint,
        str(review["uncertainties"]), continuation,
        "Review the accepted checkpoint and the next-chat handoff. Resolve actions only on player instruction."))
    return {
        "checkpoint": dict(last_played),
        "codex_handoff": implementation,
        "gpt_handoff": continuation,
        "private_candidates": {"weather": weather_save, "clothing": clothing_save, "activities": activity_review,
                               **({"culinary": culinary} if culinary else {})},
        "reviewed_owners": reviewed,
    }


def market_context(root, persona, local, sector, *, market_id=None, price_ids=(),
                   influences=(), holidays=(), reference=None, availability=None,
                   merchant_decision=None, merchant=None, agency_inputs=None, quoted_amount=None):
    """Keep catalog prices and forecasts separate from a resolved merchant decision."""
    if __package__:
        from .economy_reconciliation import negotiation_quote
        from .seasonal_commerce import market_outlook, market_references
    else:
        from economy_reconciliation import negotiation_quote
        from seasonal_commerce import market_outlook, market_references
    catalog = market_references(root, persona, market_id=market_id, price_ids=price_ids)
    outlook = market_outlook(local, sector, influences=influences, holidays=holidays,
                             reference=reference, availability=availability)
    quote = None
    if merchant_decision is not None:
        if not merchant or agency_inputs is None:
            raise ValueError("a quotation needs an authorized merchant decision")
        quote = negotiation_quote(merchant_decision, actor=merchant, agency_inputs=agency_inputs,
                                  quoted_amount=quoted_amount)
    elif quoted_amount is not None:
        raise ValueError("a quotation cannot be inferred from a market estimate")
    return {"catalog": catalog, "estimated_outlook": outlook, "merchant_quote": quote,
            "agreed_price": None, "transaction": None}
