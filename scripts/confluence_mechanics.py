"""Finite resource and transformed-health calculations for Sovereign Confluence."""
from fractions import Fraction
from math import ceil


def elapsed_mana(current, maximum, seconds, ambient_mp, rate=54):
    """Apply actual elapsed time to a single personal reservoir."""
    if not 0 <= current <= maximum or min(seconds, ambient_mp, rate) < 0:
        raise ValueError('Invalid reservoir, elapsed time, or ambient supply')
    return min(maximum - current, Fraction(str(seconds)) * rate, ambient_mp)


def transfer_mana(source, destination, destination_max, allowance, source_floor=0):
    """Return updated source and destination plus exact transferred mana."""
    if not 0 <= source_floor <= source or not 0 <= destination <= destination_max or allowance < 0:
        raise ValueError('Invalid reservoir, allowance, or retained mana floor')
    transferred = min(source - source_floor, destination_max - destination, allowance)
    return source - transferred, destination + transferred, transferred


def transformed_health(normal_max, persistent_damage, bonus_percent=0):
    """Project HP from persistent wounds, retaining damage across reversions.

    The persistent damage counter is never recomputed from clamped HP.
    Certification and incapacitation checks govern whether a form can start.
    """
    if normal_max <= 0 or persistent_damage < 0 or bonus_percent < 0:
        raise ValueError('Invalid base health, persistent damage, or form bonus')
    maximum = normal_max * (100 + bonus_percent) // 100
    return max(0, maximum - persistent_damage), maximum


def damage_after_barriers(raw_damage, available_absorption, effective_dr_percent):
    """Apply after DEF and after adjudicating the scale penetration result."""
    if raw_damage < 0 or not 0 <= effective_dr_percent <= 100:
        raise ValueError('Invalid damage or effective reduction')
    remaining = raw_damage
    used = []
    for absorption in available_absorption:
        if absorption < 0:
            raise ValueError('Invalid barrier absorption')
        amount = min(absorption, remaining)
        used.append(amount)
        remaining -= amount
    return ceil(Fraction(remaining * (100 - effective_dr_percent), 100)), used


def nutritional_depletion(seconds, ordinary_exertion_percent_per_second, multiplier):
    """Apply a separately calibrated individual baseline to observed exertion."""
    if min(seconds, ordinary_exertion_percent_per_second, multiplier) < 0:
        raise ValueError('Invalid duration, calibrated exertion or multiplier')
    return Fraction(str(seconds)) * Fraction(str(ordinary_exertion_percent_per_second)) * Fraction(str(multiplier))


def strike_elemental_bonus(active_channels):
    """Allow one approved elemental weapon channel on a single strike."""
    channels = tuple(active_channels)
    if len(channels) > 1:
        raise ValueError('Select a single elemental weapon channel for this strike')
    return channels[0] if channels else None
