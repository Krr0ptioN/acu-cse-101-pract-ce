# Week 12: Object-Oriented Methods and Operator Overloading

**Think Python:** Chapter 17.

## In class

[`practice.py`](practice.py) uses a `Point` class to practice instance methods,
modifying objects, readable string representations, and defining addition for
objects. Complete the prompts with your instructor or TA.

## Challenges

Complete the methods in [`challenge.py`](challenge.py):

1. **String methods (`__str__`)**: Display a point as `"(x, y)"`.
2. **Instance methods (`distance_to`)**: Return the Euclidean distance to another point.
3. **Addition (`__add__`)**: Add another `Point` or a two-item tuple and return a new `Point`.
4. **Multiplication (`__mul__`)**: Scale a point by a number or return the dot product of two points.

Reverse addition and multiplication are included so tuples and numbers can
appear on the left side of the operator. Do not modify the input points.

## Check and submit

Choose **Run Tests**, then `week_12_classes_methods`, to check the challenges.
Once they pass, choose **Submit** and the same module.
If the menu is missing, use **Command Palette → Tasks: Run Task**.

```bash
python3 -m pytest exercises/week_12_classes_methods/test_challenge.py
```

Check the guided practice separately:

```bash
python3 -m pytest exercises/week_12_classes_methods/test_practice.py
```

The tests will fail until the corresponding methods are completed.
