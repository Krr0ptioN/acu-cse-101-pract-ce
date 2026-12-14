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
       return self.rank

class FaceCard(Card):
    """A jack, queen, or king, worth ten points."""

    def value(self):
        return 10


class AceCard(Card):
    """An ace, worth eleven points in this exercise."""

    def value(self):
       return 11


class Hand:
    """A collection of cards whose values are evaluated polymorphically."""

    def __init__(self, cards=None):
        self.cards = list(cards) if cards is not None else []

    def add_card(self, card):
        self.cards.append(card)
        return None
    
    def total_value(self):
        return sum(card.value() for card in self.cards)

class Deck:
    """A standard 52-card deck containing appropriate Card subclasses."""

    SUITS = ("Clubs", "Diamonds", "Hearts", "Spades")
    NUMBER_RANKS = tuple(range(2, 11))
    FACE_RANKS = ("Jack", "Queen", "King")

    def __init__(self):
        self.cards = []
        for suit in self.SUITS:
            for rank in self.NUMBER_RANKS:
               self.cards.append(Card(suit,rank))
            for rank in self.FACE_RANKS:
               self.cards.append(FaceCard(suit, rank))
            self.cards.append(AceCard(suit, "Ace"))
            

    def deal(self):
       if not self.cards:
           return None
       return self.cards.pop()

if __name__=="__main__":
    c1 = Card("Hearts", 7)
    c2 = FaceCard("Spades", "Queen")
    c3 = AceCard("Diamonds", "Ace")

    print("7 of Hearts değeri:", c1.value())
    print("Queen of Spades değeri:", c2.value())
    print("Ace of Diamonds değeri:", c3.value())

    hand = Hand()
    hand.add_card(c1)
    hand.add_card(c2)
    hand.add_card(c3)
    print("Elindeki kart sayısı:", len(hand.cards))
    print("Elin toplam değeri:", hand.total_value())

    deck = Deck()
    print("Destede başlangıçtaki kart sayısı:", len(deck.cards))

    dealt_card = deck.deal()
    if dealt_card is not None:
        print("Dağıtılan kart:", dealt_card.rank, "of", dealt_card.suit, "| Değeri:", dealt_card.value())
    print("Dağıtım sonrası destede kalan kart sayısı:", len(deck.cards))
