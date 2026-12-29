# Week 11: Classes and Functions

**Think Python:** Chapter 16.

## In class

[`practice.py`](practice.py) uses a `Time` class to explore converting between
time objects and elapsed seconds. The guided functions cover creating values,
pure functions that return new objects, and modifiers that update an existing
object in place.

Complete the prompts together with your instructor or TA. Try the examples in
the Python Run button as you work.

## Challenges

Complete the four functions in [`challenge.py`](challenge.py):

1. **Conversions (`time_to_seconds`, `seconds_to_time`)**: Convert between a
   `Time` object and seconds since midnight. Converted times wrap at midnight.
2. **Pure Functions (`add_times`)**: Add two times and return a new `Time`
   object without changing either input.
3. **Modifiers (`increment_time`)**: Add seconds to an existing `Time` object
   in place, wrapping at midnight.

Keep the class, function names, and parameters unchanged. Do not use `input()`.

## Check and submit

Choose **Run Tests**, then `week_11_classes_functions`, to check the challenges.
Once they pass, choose **Submit** and the same module.
If the menu is missing, use **Command Palette → Tasks: Run Task**.

```bash
python3 -m pytest exercises/week_11_classes_functions/test_challenge.py
```

Check the guided practice separately:

```bash
python3 -m pytest exercises/week_11_classes_functions/test_practice.py
```

Both sets of tests will fail until the corresponding functions are completed.
