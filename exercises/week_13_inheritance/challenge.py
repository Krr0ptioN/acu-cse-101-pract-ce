"""Week 13 Graded Challenges: Inheritance and Card Deck Polymorphism.

Complete the classes and methods below. Keep names and parameters unchanged so
the automated tests can call them. Return results; do not use input().
"""


class Card:
    """A numbered playing card."""

    def __init__(self, suit, rank):
        self.suit = suit
        self.rank = rank

    def value(self):
        # TODO: Return the numeric rank of this card.
        pass

class Card:
    """A numbered playing card."""

    def __init__(self, suit, rank):
        self.suit = suit
        self.rank = rank

    def value(self):
        return self.rank

class FaceCard(Card):
    """A jack, queen, or king, worth ten points."""

    def value(self):
        # TODO: Override Card.value; face cards are worth 10.
        pass

class FaceCard(Card):
    """A jack, queen, or king, worth ten points."""

    def value(self):
        return 10
    
class AceCard(Card):
    """An ace, worth eleven points in this exercise."""

    def value(self):
        # TODO: Override Card.value; an ace is worth 11.
        pass

class AceCard(Card):
    """An ace, worth eleven points in this exercise."""

    def value(self):
        return 11
    
class Hand:
    """A collection of cards whose values are evaluated polymorphically."""

    def __init__(self, cards=None):
        self.cards = list(cards) if cards is not None else []

    def add_card(self, card):
        # TODO: Add card to this hand. Return None.
        pass

    def total_value(self):
        # TODO: Sum each card's value using its value method.
        pass

class Hand:
    """A collection of cards whose values are evaluated polymorphically."""

    def __init__(self, cards=None):
        self.cards = list(cards) if cards is not None else []

    def add_card(self, card):
        self.cards.append(card)

    def total_value(self):
        return sum(card.value() for card in self.cards)

class Deck:
    """A standard 52-card deck containing appropriate Card subclasses."""

    SUITS = ("Clubs", "Diamonds", "Hearts", "Spades")
    NUMBER_RANKS = tuple(range(2, 11))
    FACE_RANKS = ("Jack", "Queen", "King")

    def __init__(self):
        self.cards = []
        # TODO: Build all 52 cards. Use FaceCard for face ranks and AceCard
        # for rank "Ace"; use Card for ranks 2 through 10.

    def __init__(self):
        self.cards = []
        for suit in self.SUITS:
            for rank in self.NUMBER_RANKS:
                self.cards.append(Card(suit, rank))
            for rank in self.FACE_RANKS:
                self.cards.append(FaceCard(suit, rank))
            self.cards.append(AceCard(suit, "Ace"))
    def deal(self):
        # TODO: Remove and return one card from the deck, or return None if empty.
        pass

    def deal(self):
        if not self.cards:
            return None
        return self.cards.pop()