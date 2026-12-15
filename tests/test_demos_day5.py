"""The offline Day 5 demos: arithmetic and schedules match the deck."""
from demos.day5 import defence_clock, rubric, value_model


def test_value_model_matches_slide_7():
    assert value_model.monthly_value(4000, 6, 5) == 120000
    assert value_model.net_value(4000, 6, 5, 30000) == 90000
    assert value_model.indian_format(120000) == "1,20,000"


def test_break_even_is_one_and_a_half_minutes():
    assert value_model.break_even_minutes(4000, 5, 30000) == 1.5


def test_defence_is_12_minutes_and_six_slots_fit_before_5_35():
    assert defence_clock.SLOT_MINUTES == 12
    slots = defence_clock.room_schedule("16:15", 6)
    assert slots[0][0] == "4:15 PM" and slots[-1][1] == "5:32 PM"
    assert defence_clock.slots_that_fit() == 6


def test_rubric_totals_100_with_anchor_bands():
    assert rubric.total_points() == 100
    # the same anchors as the Kit 2 assessor pack
    assert rubric.anchor_ranges(15) == {"Strong": "12 to 15", "Adequate": "8 to 11", "Developing": "0 to 7"}
    assert rubric.anchor_ranges(10) == {"Strong": "8 to 10", "Adequate": "6 to 7", "Developing": "0 to 5"}
    assert rubric.anchor_ranges(5) == {"Strong": "4 to 5", "Adequate": "3", "Developing": "0 to 2"}
    assert rubric.band(12, 15) == "Strong" and rubric.band(8, 15) == "Adequate" and rubric.band(7, 15) == "Developing"


def test_threshold_scores_get_a_second_look():
    assert rubric.needs_second_look(72) and rubric.needs_second_look(83)
    assert not rubric.needs_second_look(78)
    assert rubric.needs_second_look(90, release_rule_met=False)
