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
        result = self.rank
        print(f"{self.rank} of {self.suit}: {result}")
        return result


class FaceCard(Card):
    """A jack, queen, or king, worth ten points."""

    def value(self):
        result = 10
        print(f"{self.rank} of {self.suit}: {result}")
        return result


class AceCard(Card):
    """An ace, worth eleven points in this exercise."""

    def value(self):
        result = 11
        print(f"{self.rank} of {self.suit}: {result}")
        return result


class Hand:
    """A collection of cards whose values are evaluated polymorphically."""

    def __init__(self, cards=None):
        self.cards = list(cards) if cards is not None else []

    def add_card(self, card):
        self.cards.append(card)
        print(f"Added: {card.rank} of {card.suit}")
        return None

    def total_value(self):
        result = sum(card.value() for card in self.cards)
        print(f"Total value: {result}")
        return result


class Deck:
    """A standard 52-card deck containing appropriate Card subclasses."""

    SUITS = ("Clubs", "Diamonds", "Hearts", "Spades")
    NUMBER_RANKS = tuple(range(2, 11))
    FACE_RANKS = ("Jack", "Queen", "King")

    def __init__(self):
        self.cards = []
        for suit in self.SUITS:
            for rank in self.NUMBER_RANKS:
                self.cards.append(Card(suit, rank))
            for rank in self.FACE_RANKS:
                self.cards.append(FaceCard(suit, rank))
            self.cards.append(AceCard(suit, "Ace"))
        print(f"Deck created with {len(self.cards)} cards")

    def deal(self):
        if not self.cards:
            print("Deck is empty: None")
            return None
        card = self.cards.pop()
        print(f"Dealt: {card.rank} of {card.suit}")
        return card


# Вызовы для проверки и отображения результата
deck = Deck()
hand = Hand()

hand.add_card(deck.deal())  # Ace of Spades (11)
hand.add_card(deck.deal())  # King of Spades (10)
hand.add_card(Card("Hearts", 7))  # 7 of Hearts (7)

_ = hand.total_value()