"""
toolbox/maths/combinatorics.py

Counting: permutations and combinations (high school). Later phases add
partitions, Stirling and Catalan numbers.

    permutations, combinations, circular_permutations, word_arrangements,
    derangements, distribute_objects (stars and bars), list_permutations,
    list_combinations, pascal_triangle, pigeonhole

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import itertools
import math
from collections import Counter

from ..errors import ToolboxError
from ._core import integer, operation, text


MAX_N = 10_000      # largest n for counting formulas
MAX_LISTED = 5_000  # most arrangements listed one by one


@operation("high", "Permutations and combinations", "permutations(5, 3)")
def permutations(n, r=None, repetition=False):
    """
    Number of ordered arrangements of r items chosen from n.

    Without repetition: nPr = n! / (n − r)!. With repetition: nʳ.

    Inputs:
        n (int):           Number of items to choose from (0 to 10000).
        r (int | None):    How many to arrange. Default: all n.
        repetition (bool): True if items may be reused. Default False.

    Returns:
        dict: {"count": 60, "formula": "5P3 = 5!/(5-3)!"}
    """
    integer(n, "n", 0, MAX_N)
    r = n if r is None else integer(r, "r", 0, MAX_N)
    if repetition:
        return {"count": n ** r, "formula": f"{n}^{r}"}
    if r > n:
        raise ToolboxError("r cannot be larger than n without repetition.")
    return {"count": math.perm(n, r), "formula": f"{n}P{r} = {n}!/({n}-{r})!"}


@operation("high", "Permutations and combinations", "combinations(10, 3)")
def combinations(n, r, repetition=False):
    """
    Number of ways to choose r items from n when order does not matter.

    Without repetition: nCr = n! / (r!(n − r)!). With repetition: C(n + r − 1, r).

    Inputs:
        n (int):           Number of items to choose from (0 to 10000).
        r (int):           How many to choose.
        repetition (bool): True if items may be chosen more than once. Default False.

    Returns:
        dict: {"count": 120, "formula": "10C3 = 10!/(3!·7!)"}
    """
    integer(n, "n", 0, MAX_N)
    integer(r, "r", 0, MAX_N)
    if repetition:
        if n == 0 and r > 0:
            return {"count": 0, "formula": "no items to choose from"}
        return {"count": math.comb(n + r - 1, r), "formula": f"C({n}+{r}-1, {r})"}
    if r > n:
        raise ToolboxError("r cannot be larger than n without repetition.")
    return {"count": math.comb(n, r), "formula": f"{n}C{r} = {n}!/({r}!·{n - r}!)"}


@operation("high", "Permutations and combinations", "circular_permutations(6)")
def circular_permutations(n, reflections_same=False):
    """
    Ways to arrange n different items in a circle: (n − 1)!. If clockwise
    and anticlockwise count as the same (e.g. beads on a necklace): (n − 1)!/2.

    Inputs:
        n (int):                 Number of items (1 to 10000).
        reflections_same (bool): True for necklaces/garlands. Default False.

    Returns:
        dict: {"count": 120, "formula": "(6 - 1)!"}
    """
    integer(n, "n", 1, MAX_N)
    count = math.factorial(n - 1)
    if reflections_same and n > 2:
        return {"count": count // 2, "formula": f"({n} - 1)!/2"}
    return {"count": count, "formula": f"({n} - 1)!"}


@operation("high", "Permutations and combinations", "word_arrangements('BANANA')")
def word_arrangements(word):
    """
    Number of different arrangements of the letters of a word (repeated
    letters are identical): n! / (a!·b!·...).

    Inputs:
        word (str): e.g. "BANANA" (letters only, up to 1000; case is ignored).

    Returns:
        dict: {"count": 60, "letters": 6, "repeats": {"A": 3, "N": 2},
               "formula": "6!/(3!·2!)"}
    """
    letters = text(word, "word").upper().replace(" ", "")
    if len(letters) > 1000:
        raise ToolboxError("The word can have at most 1000 letters.")
    counts = Counter(letters)
    count = math.factorial(len(letters))
    for k in counts.values():
        count //= math.factorial(k)
    repeats = {ch: k for ch, k in sorted(counts.items()) if k > 1}
    bottom = "·".join(f"{k}!" for k in repeats.values()) or "1"
    return {"count": count, "letters": len(letters), "repeats": repeats,
            "formula": f"{len(letters)}!/({bottom})"}


@operation("high", "Permutations and combinations", "derangements(4)")
def derangements(n):
    """
    Derangements: arrangements where NO item stays in its original place
    (e.g. letters all put in the wrong envelopes). !n ≈ n!/e.

    Inputs:
        n (int): Number of items (0 to 10000).

    Returns:
        dict: {"count": 9, "probability_none_in_place": 0.375}
    """
    integer(n, "n", 0, MAX_N)
    a, b = 1, 0  # !0, !1
    if n == 0:
        count = 1
    else:
        for k in range(2, n + 1):
            a, b = b, (k - 1) * (a + b)
        count = b if n >= 1 else a
    return {"count": count, "probability_none_in_place": round(count / math.factorial(n), 10) if n <= 170 else
            round(1 / math.e, 10)}


@operation("high", "Permutations and combinations", "distribute_objects(10, 3, at_least_one=True)")
def distribute_objects(objects, boxes, at_least_one=False):
    """
    Ways to put identical objects into different boxes ("stars and bars").

    Any number per box: C(n + k − 1, k − 1). At least one per box: C(n − 1, k − 1).

    Inputs:
        objects (int):       n identical objects (0 to 10000).
        boxes (int):         k different boxes (1 to 10000).
        at_least_one (bool): True if every box must get at least one. Default False.

    Returns:
        dict: {"count": 36, "formula": "C(10-1, 3-1)"}
    """
    n, k = integer(objects, "objects", 0, MAX_N), integer(boxes, "boxes", 1, MAX_N)
    if at_least_one:
        return {"count": math.comb(n - 1, k - 1) if n >= k else 0, "formula": f"C({n}-1, {k}-1)"}
    return {"count": math.comb(n + k - 1, k - 1), "formula": f"C({n}+{k}-1, {k}-1)"}


def _items(items):
    """
    Check a list of items to arrange.

    Inputs:
        items (list): Numbers or text.

    Returns:
        list: The items.
    """
    if not isinstance(items, (list, tuple)) or not items:
        raise ToolboxError("'items' must be a non-empty list.")
    if len(items) > 20:
        raise ToolboxError("At most 20 items can be listed.")
    return list(items)


@operation("high", "Permutations and combinations", "list_permutations(['A', 'B', 'C'], 2)")
def list_permutations(items, r=None):
    """
    List every ordered arrangement of r items (up to 5000 arrangements).

    Inputs:
        items (list):   The items, e.g. ["A", "B", "C"].
        r (int | None): How many in each arrangement. Default: all.

    Returns:
        dict: {"arrangements": [["A", "B"], ["A", "C"], ...], "count": 6}
    """
    values = _items(items)
    r = len(values) if r is None else integer(r, "r", 0, len(values))
    if math.perm(len(values), r) > MAX_LISTED:
        raise ToolboxError(f"That would list more than {MAX_LISTED} arrangements; use permutations() to count them.")
    result = [list(p) for p in itertools.permutations(values, r)]
    return {"arrangements": result, "count": len(result)}


@operation("high", "Permutations and combinations", "list_combinations(['A', 'B', 'C', 'D'], 2)")
def list_combinations(items, r):
    """
    List every selection of r items where order does not matter (up to 5000).

    Inputs:
        items (list): The items.
        r (int):      How many in each selection.

    Returns:
        dict: {"selections": [["A", "B"], ["A", "C"], ...], "count": 6}
    """
    values = _items(items)
    integer(r, "r", 0, len(values))
    if math.comb(len(values), r) > MAX_LISTED:
        raise ToolboxError(f"That would list more than {MAX_LISTED} selections; use combinations() to count them.")
    result = [list(c) for c in itertools.combinations(values, r)]
    return {"selections": result, "count": len(result)}


@operation("high", "Permutations and combinations", "pascal_triangle(6)")
def pascal_triangle(rows):
    """
    Pascal's triangle: row n holds the binomial coefficients C(n, 0) .. C(n, n).

    Inputs:
        rows (int): Number of rows (1 to 50).

    Returns:
        dict: {"rows": [[1], [1, 1], [1, 2, 1], ...], "text": centred drawing}
    """
    integer(rows, "rows", 1, 50)
    triangle = [[math.comb(n, k) for k in range(n + 1)] for n in range(rows)]
    lines = [" ".join(str(v) for v in row) for row in triangle]
    width = len(lines[-1])
    return {"rows": triangle, "text": "\n".join(line.center(width) for line in lines)}


@operation("high", "Permutations and combinations", "pigeonhole(13, 12)")
def pigeonhole(items, boxes):
    """
    Pigeonhole principle: if n items go into k boxes, some box holds at
    least ⌈n/k⌉ items.

    Inputs:
        items (int): Number of items (0 or more).
        boxes (int): Number of boxes (at least 1).

    Returns:
        dict: {"minimum_in_fullest_box": 2, "statement": "..."}
    """
    n, k = integer(items, "items", 0), integer(boxes, "boxes", 1)
    least = -(-n // k)
    return {"minimum_in_fullest_box": least,
            "statement": f"With {n} items in {k} boxes, at least one box has {least} or more items."}


# ===========================================================================
# UNIVERSITY: partitions, Stirling, Catalan and Bell numbers
# ===========================================================================

@operation("university", "Combinatorics", "integer_partitions(5)")
def integer_partitions(n, list_them=True):
    """
    Partitions of n: ways to write n as a sum of positive integers, ignoring order
    (5 = 4+1 = 3+2 = 3+1+1 = ...).

    Inputs:
        n (int):          0 to 1000 for the count; listing only up to n = 30.
        list_them (bool): True to also list the partitions (n ≤ 30). Default True.

    Returns:
        dict: {"count": 7, "partitions": [[5], [4, 1], [3, 2], ...]}
    """
    integer(n, "n", 0, 1000)
    counts = [1] + [0] * n
    for part in range(1, n + 1):
        for total in range(part, n + 1):
            counts[total] += counts[total - part]
    result = {"count": counts[n]}
    if list_them and n <= 30:
        found = []

        def build(remaining, largest, current):
            """
            Recursively list the partitions of a number into non-increasing parts.

            Inputs:
                remaining (int): What is left to split.
                largest (int):   Largest part allowed next.
                current (list):  Parts chosen so far.

            Returns:
                None (completed partitions are appended to 'found').
            """
            if remaining == 0:
                found.append(current)
                return
            for k in range(min(remaining, largest), 0, -1):
                build(remaining - k, k, current + [k])

        build(n, n, [])
        result["partitions"] = found
    return result


@operation("university", "Combinatorics", "stirling_number(5, 2, kind=2)")
def stirling_number(n, k, kind=2):
    """
    Stirling numbers. Second kind S(n, k): ways to split n items into k
    non-empty groups. First kind c(n, k): permutations of n items with k cycles.

    Inputs:
        n (int):    0 to 500.
        k (int):    0 to n.
        kind (int): 1 or 2. Default 2.

    Returns:
        dict: {"value": 15, "meaning": str}
    """
    integer(n, "n", 0, 500)
    integer(k, "k", 0, 500)
    from sympy.functions.combinatorial.numbers import stirling
    if kind not in (1, 2):
        raise ToolboxError("'kind' must be 1 or 2.")
    value = int(stirling(n, k, kind=kind, signed=False))
    meaning = (f"ways to split {n} items into {k} non-empty groups" if kind == 2
               else f"permutations of {n} items with exactly {k} cycles")
    return {"value": value, "meaning": meaning}


@operation("university", "Combinatorics", "catalan_number(5)")
def catalan_number(n):
    """
    Catalan number Cₙ = C(2n, n)/(n + 1): counts balanced bracket strings,
    binary trees, triangulations of a polygon, and many other structures.

    Inputs:
        n (int): 0 to 5000.

    Returns:
        dict: {"value": 42, "first_terms": [1, 1, 2, 5, 14, 42, ...]}
    """
    import math
    integer(n, "n", 0, 5000)
    return {"value": math.comb(2 * n, n) // (n + 1),
            "first_terms": [math.comb(2 * i, i) // (i + 1) for i in range(min(n + 1, 15))]}


@operation("university", "Combinatorics", "bell_number(5)")
def bell_number(n):
    """
    Bell number Bₙ: the number of ways to split a set of n items into
    non-empty groups (any number of groups).

    Inputs:
        n (int): 0 to 500.

    Returns:
        dict: {"value": 52}
    """
    integer(n, "n", 0, 500)
    row = [1]
    for _ in range(n):
        new = [row[-1]]
        for value in row:
            new.append(new[-1] + value)
        row = new
    return {"value": row[0]}
