"""Automated unit tests for Week 13 graded challenges."""

import pytest

from .challenge import AceCard, Card, Deck, FaceCard, Hand


@pytest.mark.parametrize("rank", range(2, 11))
def test_number_card_inherits_base_value(rank):
    card = Card("Hearts", rank)

    assert isinstance(card, Card)
    assert card.value() == rank


@pytest.mark.parametrize("rank", ["Jack", "Queen", "King"])
def test_face_cards_inherit_and_override_value(rank):
    card = FaceCard("Spades", rank)

    assert isinstance(card, Card)
    assert card.value() == 10


def test_ace_card_inherits_and_overrides_value():
    card = AceCard("Clubs", "Ace")

    assert isinstance(card, Card)
    assert card.value() == 11


#def test_hand_adds_cards_and_uses_polymorphic_values():
    #hand = Hand([Card("Clubs", 7), FaceCard("Hearts", "Queen")])
    #ace = AceCard("Spades", "Ace")

    #assert hand.total_value() == 17
    #assert hand.add_card(ace) is None
    #assert hand.total_value() == 28
    #assert hand.cards[-1] is ace


def test_hand_copies_initial_card_list():
    cards = [Card("Diamonds", 4)]
    hand = Hand(cards)

    cards.append(Card("Clubs", 9))

    assert len(hand.cards) == 1


def test_deck_contains_all_cards_and_correct_subclasses():
    deck = Deck()

    assert len(deck.cards) == 52
    assert sum(isinstance(card, AceCard) for card in deck.cards) == 4
    assert sum(isinstance(card, FaceCard) for card in deck.cards) == 12
    assert sum(type(card) is Card for card in deck.cards) == 36
    assert len({(card.suit, card.rank) for card in deck.cards}) == 52


def test_deal_removes_cards_and_empty_deck_returns_none():
    deck = Deck()
    dealt = [deck.deal() for _ in range(52)]

    assert all(isinstance(card, Card) for card in dealt)
    assert len({(card.suit, card.rank) for card in dealt}) == 52
    assert deck.deal() is None
    assert deck.cards == []
