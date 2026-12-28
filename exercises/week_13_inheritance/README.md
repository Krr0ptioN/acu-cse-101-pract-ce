# Week 13: Inheritance and Card Deck Polymorphism

**Think Python:** Chapter 18.

## In class

[`practice.py`](practice.py) introduces a base `Card` class, a `FaceCard`
subclass, and a `Hand` that uses polymorphism to calculate a total. Complete the
prompts with your instructor or TA.

## Challenges

Complete the classes and methods in [`challenge.py`](challenge.py):

1. **Inheritance (`Card`, `FaceCard`, `AceCard`)**: Give numbered cards their rank value, face cards a value of 10, and aces a value of 11.
2. **Composition (`Hand`)**: Add cards and total their values by calling each card's method, without checking its class.
3. **Decks (`Deck`)**: Build a standard 52-card deck, choosing the appropriate class for each rank.
4. **Dealing (`deal`)**: Remove and return a card, or return `None` when the deck is empty.

## Check and submit

Choose **Run Tests**, then `week_13_inheritance`, to check the challenges.
Once they pass, choose **Submit** and the same module.
If the menu is missing, use **Command Palette → Tasks: Run Task**.

```bash
python3 -m pytest exercises/week_13_inheritance/test_challenge.py
```

Check the guided practice separately:

```bash
python3 -m pytest exercises/week_13_inheritance/test_practice.py
```

The tests will fail until the corresponding methods are completed.
