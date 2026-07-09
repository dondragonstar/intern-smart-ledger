"""Integer-cent helpers. All money arithmetic goes through these so a
$10.00 three-way split never loses a cent to floating point."""


def to_cents(amount: float) -> int:
    return int(round(amount * 100))


def to_dollars(cents: int) -> float:
    return cents / 100.0


def split_equal_cents(total_cents: int, member_ids: list[int], payer_id: int) -> dict[int, int]:
    """Even split; any leftover cents go to the payer so shares sum exactly."""
    n = len(member_ids)
    base = total_cents // n
    shares = {mid: base for mid in member_ids}
    remainder = total_cents - base * n
    target = payer_id if payer_id in shares else member_ids[0]
    shares[target] += remainder
    return shares
