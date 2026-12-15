"""The offline Day 4 demos run end to end (no key, no network)."""
from demos.day4 import cascade, gates, redaction, trifecta


def test_gates_block_the_poisoned_note_on_safety():
    decision, reasons = gates.decide(gates.RESULTS)
    assert decision == "NO-GO" and any("unauthorised" in r for r in reasons)


def test_redaction_masks_seeded_fake_pii():
    masked, counts = redaction.mask(redaction.SAMPLE)
    assert "ABCDE1234F" not in masked and "asha.v@example.com" not in masked and "98765" not in masked
    assert set(counts) >= {"PAN", "EMAIL", "PHONE"}


def test_cascade_arithmetic_matches_slide_30():
    assert round(cascade.average_cost(0.30), 2) == 0.40
    assert round(cascade.average_cost(1.00), 2) == 1.10


def test_trifecta_flags_the_order_agent_only_when_all_legs_present(capsys):
    assert trifecta.main([]) == 0
    out = capsys.readouterr().out
    assert "Customer email assistant: TRIFECTA" in out
    assert "Internal policy search: safe" in out
