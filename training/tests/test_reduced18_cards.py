import pytest
from openhand_rl.response_class import select_profile, classify
from openhand_rl.descent_screen import conditions


def test_crossed_ages():
    cases = list(conditions("crossProbe"))
    assert cases==list(conditions("crossPlay"))
    assert len(cases)==4
    for seed in (20315800,20315801):
        assert {c[2] for c in cases if c[0]==seed}=={"20","40"}


def test_abstain_and_no_hidden_parameters():
    card = classify(dict(rows=[],current=[],trip=7000))
    assert card==dict(response="abstain",confidence="none")
    for invalid in (card,dict(response="early",confidence="high",seed=1),
                    dict(response="delayed",confidence="high",downweight=50),
                    dict(response="unresolved",confidence="high")):
        with pytest.raises(ValueError):
            select_profile(invalid)


def test_card_branches():
    for response,confidence,expected in (
            ("early","high","gentle48"),("early","limited","gentle48"),
            ("delayed","high","sustain48"),("delayed","limited","soft48"),
            ("unresolved","low","soft48")):
        assert select_profile(dict(response=response,confidence=confidence))==expected
