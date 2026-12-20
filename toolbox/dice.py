"""
toolbox/dice.py

Fair, unpredictable dice rolls for use by other scripts.

What this file provides:
    roll_two_dice()          - roll two six-sided dice (the standard roll).
    roll_dice(count, sides)  - roll any number of dice with any number of sides.
    dice_probability(total)  - the chance of rolling a given total with two dice.

Randomness:
    Rolls use Python's `secrets` module, which draws from the operating
    system's secure random source. Every face is equally likely and rolls
    cannot be predicted from earlier rolls.

All functions return JSON-friendly dicts and raise ToolboxError on invalid
input. Run `python -m toolbox.dice` from the project folder to see a demo.
"""

import secrets
from fractions import Fraction

from .errors import ToolboxError


MAX_DICE = 100      # most dice allowed in one roll
MAX_SIDES = 1000    # most sides allowed on one die


def _check_whole_number(value, name, minimum, maximum):
    """
    Check that a value is a whole number within a range.

    Inputs:
        value (int):   The value to check.
        name (str):    Name of the value, used in the error message.
        minimum (int): Smallest allowed value.
        maximum (int): Largest allowed value.

    Returns:
        int: The value, unchanged, if it is valid.

    Raises:
        ToolboxError: If the value is not a whole number or is out of range.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        raise ToolboxError(f"'{name}' must be a whole number, got {value!r}.")
    if not minimum <= value <= maximum:
        raise ToolboxError(f"'{name}' must be between {minimum} and {maximum}, got {value}.")
    return value


def roll_dice(count=2, sides=6):
    """
    Roll one or more dice and return each result and the total.

    Inputs:
        count (int): How many dice to roll (1 to 100). Default 2.
        sides (int): How many sides each die has (2 to 1000). Default 6.

    Returns:
        dict: {
            "rolls": list[int]  - the result of each die, in order,
            "total": int        - the sum of all rolls,
            "count": int        - number of dice rolled,
            "sides": int        - sides per die
        }

    Raises:
        ToolboxError: If count or sides is not a whole number or is out of range.
    """
    _check_whole_number(count, "count", 1, MAX_DICE)
    _check_whole_number(sides, "sides", 2, MAX_SIDES)

    # secrets.randbelow(n) returns 0..n-1, so add 1 to get 1..sides
    rolls = [secrets.randbelow(sides) + 1 for _ in range(count)]
    return {"rolls": rolls, "total": sum(rolls), "count": count, "sides": sides}


def roll_two_dice():
    """
    Roll two standard six-sided dice.

    Inputs:
        None.

    Returns:
        dict: {
            "die_1": int      - result of the first die (1-6),
            "die_2": int      - result of the second die (1-6),
            "total": int      - sum of both dice (2-12),
            "is_double": bool - True if both dice show the same number
        }
    """
    result = roll_dice(count=2, sides=6)
    die_1, die_2 = result["rolls"]
    return {
        "die_1": die_1,
        "die_2": die_2,
        "total": result["total"],
        "is_double": die_1 == die_2,
    }


def dice_probability(total):
    """
    Calculate the chance of rolling a given total with two six-sided dice.

    Inputs:
        total (int): The total to check (2 to 12).

    Returns:
        dict: {
            "total": int            - the total asked about,
            "ways": int             - how many of the 36 combinations give it,
            "fraction": str         - the probability as a simplified fraction, e.g. "1/6",
            "probability": float    - the probability as a decimal, e.g. 0.1667,
            "percentage": str       - the probability as a percentage, e.g. "16.67%"
        }

    Raises:
        ToolboxError: If total is not a whole number from 2 to 12.
    """
    _check_whole_number(total, "total", 2, 12)

    ways = sum(1 for a in range(1, 7) for b in range(1, 7) if a + b == total)
    chance = Fraction(ways, 36)
    return {
        "total": total,
        "ways": ways,
        "fraction": f"{chance.numerator}/{chance.denominator}",
        "probability": round(float(chance), 4),
        "percentage": f"{float(chance) * 100:.2f}%",
    }


if __name__ == "__main__":
    # Demo: runs only when this file is executed directly
    print("Two dice     :", roll_two_dice())
    print("3 x d20      :", roll_dice(count=3, sides=20))
    print("Chance of 7  :", dice_probability(7))
    try:
        roll_dice(count=0)
    except ToolboxError as error:
        print("Error example:", error)
