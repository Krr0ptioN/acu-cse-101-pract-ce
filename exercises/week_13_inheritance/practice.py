"""Week 13 Guided Workshop: Inheritance and Card Deck Polymorphism.

Think Python: Chapter 18. Complete the prompts with your instructor or TA.
"""


class Card:
    """A numbered card in a suit."""

    def __init__(self, suit, rank):
        self.suit = suit
        self.rank = rank

    def value(self):
        # 1. Base Classes: Return the rank of a numbered card.
        return self.rank

    def __str__(self):
        # 2. Inherited Methods: Return a readable card label.
        return f"{self.rank} of {self.suit}"


class FaceCard(Card):
    """A face card represented by the base Card attributes."""

    def value(self):
        # 3. Overriding Methods: Return 10 for a face card.
        return 10


class Hand:
    """A list of cards; subclasses can customize how cards are valued."""

    def __init__(self, cards=None):
        self.cards = list(cards) if cards is not None else []

    def add_card(self, card):
        # 4. Composition: Add a card to the hand.
        self.cards.append(card)

    def total_value(self):
        # 5. Polymorphism: Add up values without checking each card's class.
        return sum(card.value() for card in self.cards)


if __name__ == "__main__":
    hand = Hand([Card("Clubs", 7), FaceCard("Hearts", "Queen")])
    print("Hand value:", hand.total_value())
