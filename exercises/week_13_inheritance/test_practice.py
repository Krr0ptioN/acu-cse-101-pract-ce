"""Automated unit tests for Week 13 guided practice."""

from .practice import Card, FaceCard, Hand


def test_base_card_value_and_string():
    card = Card("Clubs", 7)

    assert card.value() == 7
    assert str(card) == "7 of Clubs"


def test_face_card_inherits_attributes_and_overrides_value():
    card = FaceCard("Hearts", "Queen")

    assert isinstance(card, Card)
    assert card.suit == "Hearts"
    assert card.rank == "Queen"
    assert card.value() == 10
    assert str(card) == "Queen of Hearts"


def test_hand_uses_polymorphic_values():
    hand = Hand([Card("Clubs", 7), FaceCard("Hearts", "Queen")])

    assert hand.total_value() == 17
    assert hand.add_card(Card("Spades", 3)) is None
    assert hand.total_value() == 20
