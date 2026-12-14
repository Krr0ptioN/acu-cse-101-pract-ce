"""Week 13 Graded Challenges: Inheritance and Card Deck Polymorphism.

Complete the classes and methods below. Keep names and parameters unchanged so
the automated tests can call them. Return results; do not use input().
"""
import random


class Card:
    def __init__(self, suit, rank):
        self.suit = suit
        self.rank = rank

    def value(self):
        return self.rank


class FaceCard(Card):
    def value(self):
        return 10


class AceCard(Card):
    def value(self):
        return 11


class Hand:
    def __init__(self, cards=None):
        self.cards = list(cards) if cards else []

    def add_card(self, card):
        self.cards.append(card)

    def total_value(self):
        return sum(card.value() for card in self.cards)


class Deck:
    def __init__(self):
        self.cards = []
        for suit in ("Hearts", "Diamonds", "Clubs", "Spades"):
            for rank in range(2, 11):
                self.cards.append(Card(suit, rank))
            for rank in ("Jack", "Queen", "King"):
                self.cards.append(FaceCard(suit, rank))
            self.cards.append(AceCard(suit, "Ace"))
        random.shuffle(self.cards)

    def deal(self):
        if not self.cards:
            return None
        return self.cards.pop()
