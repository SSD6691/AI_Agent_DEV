"""
toolbox/compsci/algorithms.py

Algorithms and data structures, traced step by step (the study roadmap's high-school and university stages).
Each group name below is a roadmap group of the calculator's stage:

High school
    Algorithms and data structures:  sorting_trace (bubble, selection, insertion, merge, quick, heap, counting),
                                     search_trace (linear and binary), stack_queue, balanced_brackets,
                                     linked_list, big_o_growth
University
    Math for CS:                     havel_hakimi (can a list of degrees be a simple graph?)
    Data structures:                 binary_search_tree, avl_tree (with its rotations), binary_heap, hash_table
                                     (linear and quadratic probing, double hashing, chaining), union_find, trie
    Algorithms:                      master_theorem, edit_distance (with the alignment), longest_common_subsequence,
                                     coin_change (and where greedy fails), string_search (KMP against naive),
                                     max_flow (Edmonds-Karp and the minimum cut), dynamic_array_amortised

The maths library already has graph_traversal, shortest_path, minimum_spanning_tree, topological_sort,
knapsack, graph_colouring and sat_solve; these calculators cover the rest of a first algorithms course.
"""

import heapq
import math
import re
from collections import deque

from ..errors import ToolboxError
from ._base import cs_operation, int_list, integer, limited_text, number, number_list, pick, positive, text, tidy

COMPLEXITY = {
    "bubble": ("O(n)", "O(n²)", "O(n²)", "O(1)", True),
    "selection": ("O(n²)", "O(n²)", "O(n²)", "O(1)", False),
    "insertion": ("O(n)", "O(n²)", "O(n²)", "O(1)", True),
    "merge": ("O(n log n)", "O(n log n)", "O(n log n)", "O(n)", True),
    "quick": ("O(n log n)", "O(n log n)", "O(n²)", "O(log n)", False),
    "heap": ("O(n log n)", "O(n log n)", "O(n log n)", "O(1)", False),
    "counting": ("O(n + k)", "O(n + k)", "O(n + k)", "O(n + k)", True),
}


# ---------------------------------------------------------------------------- high school: sorting and searching

@cs_operation("high", "Algorithms and data structures", 'sorting_trace([5, 1, 4, 2, 8], "bubble")')
def sorting_trace(values, algorithm="bubble"):
    """
    Sort a list with a classic algorithm and show how it works: the list after each pass, the comparisons and
    swaps (or writes) it needed, whether it is stable and in place, and its best, average and worst time.

    Inputs:
        values (list[float]): The numbers to sort (up to 2000; counting sort needs whole numbers).
        algorithm (str):      bubble, selection, insertion, merge, quick (Lomuto partition, last item as pivot),
                              heap or counting.

    Returns:
        dict: {"sorted", "comparisons", "swaps" or "writes", "passes" (first 50 states), "stable", "in place",
        "best", "average", "worst", "extra space"}.
    """
    items = list(number_list(values, "values", 1, 2000))
    kind = pick(list(COMPLEXITY), algorithm, "algorithm")
    stats = {"comparisons": 0, "swaps": 0, "writes": 0}
    passes = []

    def snapshot(label=None):
        """
        Record the list's state after a pass.

        Inputs:
            label (str | None): What the pass did.

        Returns:
            None.
        """
        if len(passes) < 50:
            passes.append({"after": label, "list": list(a)} if label else list(a))

    def less(x, y):
        """
        Compare two items, counting the comparison.

        Inputs:
            x, y (float): The items.

        Returns:
            bool: x < y.
        """
        stats["comparisons"] += 1
        return x < y

    a = items
    n = len(a)
    if kind == "bubble":
        end = n - 1
        while end > 0:
            swapped = False
            for i in range(end):
                if less(a[i + 1], a[i]):
                    a[i], a[i + 1] = a[i + 1], a[i]
                    stats["swaps"] += 1
                    swapped = True
            snapshot()
            if not swapped:
                break
            end -= 1
    elif kind == "selection":
        for i in range(n - 1):
            smallest = i
            for j in range(i + 1, n):
                if less(a[j], a[smallest]):
                    smallest = j
            if smallest != i:
                a[i], a[smallest] = a[smallest], a[i]
                stats["swaps"] += 1
            snapshot()
    elif kind == "insertion":
        for i in range(1, n):
            key, j = a[i], i - 1
            while j >= 0 and less(key, a[j]):
                a[j + 1] = a[j]
                stats["writes"] += 1
                j -= 1
            a[j + 1] = key
            stats["writes"] += 1
            snapshot()
    elif kind == "merge":
        def merge_sort(part):
            """
            Merge sort a list (recursively), recording each merge.

            Inputs:
                part (list): The items.

            Returns:
                list: The sorted items.
            """
            if len(part) <= 1:
                return part
            mid = len(part) // 2
            left, right = merge_sort(part[:mid]), merge_sort(part[mid:])
            out, i, j = [], 0, 0
            while i < len(left) and j < len(right):
                if less(right[j], left[i]):
                    out.append(right[j])
                    j += 1
                else:
                    out.append(left[i])
                    i += 1
            out += left[i:] + right[j:]
            stats["writes"] += len(out)
            if len(passes) < 50:
                passes.append({"merged": [left, right], "into": out})
            return out
        a = merge_sort(a)
    elif kind == "quick":
        def partition(low, high):
            """
            Lomuto partition around the last item.

            Inputs:
                low, high (int): The range.

            Returns:
                int: The pivot's final position.
            """
            pivot, i = a[high], low
            for j in range(low, high):
                if less(a[j], pivot):
                    a[i], a[j] = a[j], a[i]
                    stats["swaps"] += 1
                    i += 1
            a[i], a[high] = a[high], a[i]
            stats["swaps"] += 1
            snapshot(f"pivot {pivot}")
            return i

        todo = [(0, n - 1)]                          # an explicit stack: no recursion limit on sorted input
        while todo:
            low, high = todo.pop()
            if low < high:
                p = partition(low, high)
                todo += [(p + 1, high), (low, p - 1)]
    elif kind == "heap":
        def sift(start, end):
            """
            Sift an item down a max-heap.

            Inputs:
                start (int): The item's position.
                end (int):   One past the heap's last position.

            Returns:
                None.
            """
            root = start
            while 2 * root + 1 < end:
                child = 2 * root + 1
                if child + 1 < end and less(a[child], a[child + 1]):
                    child += 1
                if less(a[root], a[child]):
                    a[root], a[child] = a[child], a[root]
                    stats["swaps"] += 1
                    root = child
                else:
                    return

        for start in range(n // 2 - 1, -1, -1):
            sift(start, n)
        snapshot("built the max-heap")
        for end in range(n - 1, 0, -1):
            a[0], a[end] = a[end], a[0]
            stats["swaps"] += 1
            sift(0, end)
            snapshot()
    else:
        if any(not float(v).is_integer() for v in a):
            raise ToolboxError("Counting sort needs whole numbers.")
        low, high = int(min(a)), int(max(a))
        if high - low > 1_000_000:
            raise ToolboxError("The range of values is too wide for counting sort (more than 1,000,000).")
        counts = [0] * (high - low + 1)
        for v in a:
            counts[int(v) - low] += 1
        passes.append({"counts": {low + i: c for i, c in enumerate(counts) if c}})
        a = [low + i for i, c in enumerate(counts) for _ in range(c)]
        stats["writes"] = len(a)
    best, average, worst, space, stable = COMPLEXITY[kind]
    result = {"algorithm": kind, "sorted": tidy(a), "comparisons": stats["comparisons"]}
    result["swaps" if kind in ("bubble", "selection", "quick", "heap") else "writes"] = \
        stats["swaps"] if kind in ("bubble", "selection", "quick", "heap") else stats["writes"]
    result.update({"passes": tidy(passes), "stable": stable, "in place": space in ("O(1)", "O(log n)"),
                   "best": best, "average": average, "worst": worst, "extra space": space})
    return result


@cs_operation("high", "Algorithms and data structures", 'search_trace([2, 5, 8, 12, 16, 23, 38, 56, 72, 91], 23)')
def search_trace(values, target, algorithm="binary"):
    """
    Search a list step by step: linear search checks every item in turn; binary search (sorted lists only) halves
    the part still to search each time, so a million items need at most 20 looks. Shows each step.

    Inputs:
        values (list[float]): The list (sorted, for binary search).
        target (float):       The value to find.
        algorithm (str):      binary or linear.

    Returns:
        dict: {"found", "index", "comparisons", "steps", "most comparisons possible"}.
    """
    items = number_list(values, "values", 1, 1_000_000)
    goal = number(target, "target")
    kind = pick(["binary", "linear"], algorithm, "algorithm")
    steps = []
    if kind == "linear":
        index = next((i for i, v in enumerate(items) if v == goal), None)
        looked = (index + 1) if index is not None else len(items)
        steps = [{"index": i, "value": items[i], "match": items[i] == goal} for i in range(min(looked, 50))]
        return tidy({"found": index is not None, "index": index, "comparisons": looked, "steps": steps,
                     "most comparisons possible": len(items)})
    if any(b < a for a, b in zip(items, items[1:])):
        raise ToolboxError("Binary search needs a sorted list (smallest first). Sort it, or use algorithm='linear'.")
    low, high, index, count = 0, len(items) - 1, None, 0
    while low <= high:
        mid = (low + high) // 2
        count += 1
        value = items[mid]
        decision = "found" if value == goal else ("go right (target is larger)" if value < goal else
                                                  "go left (target is smaller)")
        steps.append({"low": low, "high": high, "mid": mid, "value": value, "decision": decision})
        if value == goal:
            index = mid
            break
        if value < goal:
            low = mid + 1
        else:
            high = mid - 1
    return tidy({"found": index is not None, "index": index, "comparisons": count, "steps": steps,
                 "most comparisons possible": math.floor(math.log2(len(items))) + 1})


@cs_operation("high", "Algorithms and data structures", 'stack_queue(["push 3", "push 7", "pop", "push 1", "peek"], "stack")')
def stack_queue(operations, kind="stack", capacity=None):
    """
    Run operations on a stack (last in, first out), a queue (first in, first out), a double-ended queue or a
    priority queue (smallest first), showing the contents after each one - and underflow or overflow when they
    happen, as an exam question would.

    Inputs:
        operations (list[str]): For example ["push 3", "pop", "peek", "enqueue 5", "dequeue", "push_front 2",
                                "pop_back", "size", "is_empty"].
        kind (str):             stack, queue, deque or priority_queue.
        capacity (int | None):  A fixed size, to show overflow.

    Returns:
        dict: {"steps": [{"operation", "result", "contents"}], "final", "outputs"}.
    """
    shape = pick(["stack", "queue", "deque", "priority_queue"], kind, "kind")
    if not isinstance(operations, (list, tuple)) or not operations or len(operations) > 1000:
        raise ToolboxError("'operations' must be a list of 1 to 1000 operations such as \"push 3\".")
    limit = integer(capacity, "capacity", 1, 100_000) if capacity is not None else None
    data, steps, outputs = deque(), [], []
    aliases = {"push": "add", "enqueue": "add", "insert": "add", "append": "add", "push_back": "add",
               "pop": "remove", "dequeue": "remove", "extract": "remove", "pop_front": "remove_front",
               "push_front": "add_front", "pop_back": "remove_back", "peek": "peek", "front": "peek", "top": "peek",
               "size": "size", "is_empty": "is_empty", "isempty": "is_empty", "empty": "is_empty"}
    for raw in operations:
        parts = text(raw, "operation").split(maxsplit=1)
        word = aliases.get(parts[0].lower())
        if word is None:
            raise ToolboxError(f"Unknown operation '{parts[0]}'. Use push/enqueue, pop/dequeue, peek, size, is_empty "
                               "(and push_front, pop_back for a deque).")
        if word in ("add_front", "remove_back", "remove_front") and shape != "deque":
            raise ToolboxError(f"'{parts[0]}' is only for a deque.")
        argument = parts[1].strip() if len(parts) > 1 else None
        if argument is not None:
            try:
                argument = int(argument) if re.fullmatch(r"-?\d+", argument) else float(argument)
            except ValueError:
                pass
        result = None
        if word in ("add", "add_front"):
            if argument is None:
                raise ToolboxError(f"'{raw}' needs a value.")
            if limit is not None and len(data) >= limit:
                result = "overflow - it is full"
            elif shape == "priority_queue":
                items = list(data)
                heapq.heappush(items, argument)
                data = deque(sorted(items))
            elif word == "add_front":
                data.appendleft(argument)
            else:
                data.append(argument)
        elif word in ("remove", "remove_front", "remove_back"):
            if not data:
                result = "underflow - it is empty"
            elif shape == "stack" or word == "remove_back":
                result = data.pop()
            else:
                result = data.popleft()
            if not isinstance(result, str) or not result.endswith("empty"):
                outputs.append(result)
        elif word == "peek":
            result = ("empty" if not data else data[-1] if shape == "stack" else data[0])
        elif word == "size":
            result = len(data)
        else:
            result = not data
        steps.append({"operation": raw, "result": result, "contents": list(data)})
    view = {"stack": "bottom → top", "queue": "front → back", "deque": "front → back",
            "priority_queue": "smallest first"}[shape]
    return {"kind": shape, "steps": steps, "final": list(data), "order shown": view, "outputs": outputs}


BRACKETS = {")": "(", "]": "[", "}": "{", ">": "<"}


@cs_operation("high", "Algorithms and data structures", 'balanced_brackets("{[()()]}")')
def balanced_brackets(expression, angle=False):
    """
    Check that brackets match - ( ), [ ], { } and optionally < > - with a stack, the classic use of one: each
    opening bracket is pushed and each closing bracket must match the top. Reports the first problem's position.

    Inputs:
        expression (str): The text, e.g. code or a formula (characters other than brackets are ignored).
        angle (bool):     Also check < > pairs.

    Returns:
        dict: {"balanced", "problem", "position", "max depth"}.
    """
    source = limited_text(expression, "expression", 100_000, strip=False)
    closers = dict(BRACKETS) if angle else {k: v for k, v in BRACKETS.items() if k != ">"}
    openers = set(closers.values())
    stack, depth = [], 0
    for i, ch in enumerate(source):
        if ch in openers:
            stack.append((ch, i))
            depth = max(depth, len(stack))
        elif ch in closers:
            if not stack:
                return {"balanced": False, "problem": f"'{ch}' has no opening bracket", "position": i, "max depth": depth}
            top, at = stack.pop()
            if top != closers[ch]:
                return {"balanced": False, "problem": f"'{ch}' closes '{top}' opened at position {at}",
                        "position": i, "max depth": depth}
    if stack:
        top, at = stack[-1]
        return {"balanced": False, "problem": f"'{top}' is never closed", "position": at, "max depth": depth}
    return {"balanced": True, "problem": None, "position": None, "max depth": depth}


@cs_operation("high", "Algorithms and data structures", 'linked_list(["append 3", "append 5", "prepend 1", "insert 2 4", "delete 3", "reverse"])')
def linked_list(operations):
    """
    Run operations on a singly linked list built from real nodes (each holding a value and a pointer to the next):
    append, prepend, insert at a position, delete a value or position, find, reverse - with the list drawn after
    each step and how many nodes each operation had to walk through.

    Inputs:
        operations (list[str]): For example ["append 3", "prepend 1", "insert 1 9", "delete 3", "delete_at 0",
                                "find 9", "reverse"].

    Returns:
        dict: {"steps": [{"operation", "list", "nodes visited", "result"}], "final", "length"}.
    """
    if not isinstance(operations, (list, tuple)) or not operations or len(operations) > 500:
        raise ToolboxError("'operations' must be a list of 1 to 500 operations such as \"append 3\".")
    head, steps = None, []

    def walk():
        """
        The list's values from head to tail.

        Inputs:
            None.

        Returns:
            list: The values.
        """
        out, node = [], head
        while node is not None:
            out.append(node["value"])
            node = node["next"]
        return out

    def value_of(word):
        """
        Read a value (a number when it looks like one).

        Inputs:
            word (str): The value text.

        Returns:
            int | float | str: The value.
        """
        if re.fullmatch(r"-?\d+", word):
            return int(word)
        try:
            return float(word)
        except ValueError:
            return word

    for raw in operations:
        parts = text(raw, "operation").split()
        op, visited, result = parts[0].lower(), 0, None
        args = parts[1:]
        if op in ("append", "prepend", "delete", "find") and len(args) != 1:
            raise ToolboxError(f"'{raw}': {op} needs one value.")
        if op == "append":
            new = {"value": value_of(args[0]), "next": None}
            if head is None:
                head = new
            else:
                node = head
                visited = 1
                while node["next"] is not None:
                    node = node["next"]
                    visited += 1
                node["next"] = new
        elif op == "prepend":
            head = {"value": value_of(args[0]), "next": head}
        elif op == "insert":
            if len(args) != 2:
                raise ToolboxError(f"'{raw}': write insert <position> <value>.")
            position, value = integer(int(args[0]), "position", 0), value_of(args[1])
            if position == 0:
                head = {"value": value, "next": head}
            else:
                node, index = head, 0
                while node is not None and index < position - 1:
                    node, index, visited = node["next"], index + 1, visited + 1
                if node is None:
                    result = f"position {position} is past the end"
                else:
                    visited += 1
                    node["next"] = {"value": value, "next": node["next"]}
        elif op in ("delete", "delete_at"):
            if op == "delete_at":
                position = integer(int(args[0]), "position", 0) if args else 0
            previous, node, index = None, head, 0
            while node is not None:
                visited += 1
                if (op == "delete" and node["value"] == value_of(args[0])) or (op == "delete_at" and index == position):
                    break
                previous, node, index = node, node["next"], index + 1
            if node is None:
                result = "not found"
            else:
                result = f"removed {node['value']}"
                if previous is None:
                    head = node["next"]
                else:
                    previous["next"] = node["next"]
        elif op == "find":
            node, index = head, 0
            while node is not None and node["value"] != value_of(args[0]):
                node, index, visited = node["next"], index + 1, visited + 1
            visited += node is not None
            result = f"at position {index}" if node is not None else "not found"
        elif op == "reverse":
            previous, node = None, head
            while node is not None:
                node["next"], previous, node = previous, node, node["next"]
                visited += 1
            head = previous
        else:
            raise ToolboxError(f"Unknown operation '{op}'. Use append, prepend, insert, delete, delete_at, find or "
                               "reverse.")
        values = walk()
        steps.append({"operation": raw, "list": " → ".join(map(str, values)) + (" → None" if values else "None"),
                      "nodes visited": visited, "result": result})
    final = walk()
    return {"steps": steps, "final": final, "length": len(final), "head": final[0] if final else None}


GROWTH = [("O(1)", lambda n: 0.0), ("O(log n)", lambda n: math.log10(max(math.log2(n), 1e-300))),
          ("O(n)", lambda n: math.log10(n)), ("O(n log n)", lambda n: math.log10(n * max(math.log2(n), 1e-300))),
          ("O(n²)", lambda n: 2 * math.log10(n)), ("O(n³)", lambda n: 3 * math.log10(n)),
          ("O(2ⁿ)", lambda n: n * math.log10(2)), ("O(n!)", lambda n: math.lgamma(n + 1) / math.log(10))]


def _human_time(seconds_log10):
    """
    A duration given as log10(seconds), in readable units.

    Inputs:
        seconds_log10 (float): log10 of the number of seconds.

    Returns:
        str: For example "3.2 ms" or "about 10^42 years".
    """
    if seconds_log10 > 15:
        years = seconds_log10 - math.log10(3.156e7)
        return f"about 10^{years:.0f} years (the universe is about 1.4 × 10^10 years old)"
    s = 10 ** seconds_log10
    for unit, size in (("years", 3.156e7), ("days", 86400), ("hours", 3600), ("minutes", 60), ("s", 1),
                       ("ms", 1e-3), ("µs", 1e-6), ("ns", 1e-9)):
        if s >= size:
            return f"{s / size:.3g} {unit}"
    return f"{s / 1e-9:.3g} ns"


@cs_operation("high", "Algorithms and data structures", 'big_o_growth(1000)')
def big_o_growth(n, steps_per_second=1e9):
    """
    How the work grows with the input size n for each common complexity class - O(1), O(log n), O(n),
    O(n log n), O(n²), O(n³), O(2ⁿ), O(n!) - in steps and in time at a given speed, showing why exponential
    algorithms are hopeless beyond small n.

    Inputs:
        n (int):                  The input size (1 to 10^12).
        steps_per_second (float): The computer's speed (default 10^9, about one simple step per nanosecond).

    Returns:
        dict: {"n", "classes": [{"class", "steps", "time"}]}.
    """
    size = integer(n, "n", 1, 10 ** 12)
    speed = positive(steps_per_second, "steps_per_second")
    rows = []
    for name, log_steps in GROWTH:
        exponent = log_steps(size)                    # log10 of the step count (huge counts stay in log form)
        if exponent < -100:                           # log n = 0 when n = 1: no steps at all
            rows.append({"class": name, "steps": 0, "time": "0 ns"})
            continue
        if exponent < 15:
            steps = 10 ** exponent
            steps = round(steps) if steps >= 10 or abs(steps - round(steps)) < 1e-9 else round(steps, 3)
        else:
            steps = f"about 10^{exponent:.0f}"
        rows.append({"class": name, "steps": steps, "time": _human_time(exponent - math.log10(speed))})
    return {"n": size, "steps per second": speed, "classes": rows}


# ---------------------------------------------------------------------------- university: math for CS

@cs_operation("university", "Math for CS", 'havel_hakimi([3, 3, 2, 2, 2])')
def havel_hakimi(degrees):
    """
    Decide whether a list of vertex degrees can belong to a simple graph (no loops, no repeated edges) by the
    Havel-Hakimi algorithm, with its steps - and check the handshake lemma (the degrees must add up to an even
    number, twice the number of edges).

    Inputs:
        degrees (list[int]): The degrees, e.g. [3, 3, 2, 2, 2].

    Returns:
        dict: {"graphical", "edges", "steps", "reason"}.
    """
    sequence = sorted(int_list(degrees, "degrees", 1, 10_000, 0), reverse=True)
    total = sum(sequence)
    if total % 2:
        return {"graphical": False, "edges": None, "steps": [],
                "reason": f"the degrees add up to {total}, an odd number (the handshake lemma needs an even sum)"}
    if sequence[0] >= len(sequence):
        return {"graphical": False, "edges": None, "steps": [],
                "reason": f"a vertex of degree {sequence[0]} needs {sequence[0]} neighbours, but there are only "
                          f"{len(sequence) - 1} other vertices"}
    steps, current = [list(sequence)], list(sequence)
    while current and current[0] > 0:
        d = current.pop(0)
        if d > len(current):
            return {"graphical": False, "edges": None, "steps": steps[:50],
                    "reason": f"a degree of {d} remains with only {len(current)} vertices left"}
        for i in range(d):
            current[i] -= 1
        if any(v < 0 for v in current):
            return {"graphical": False, "edges": None, "steps": steps[:50], "reason": "a degree went negative"}
        current.sort(reverse=True)
        steps.append(list(current))
    return {"graphical": True, "edges": total // 2, "steps": steps[:50],
            "reason": "the sequence reduces to all zeros, so a simple graph with these degrees exists"}


# ---------------------------------------------------------------------------- university: trees and heaps

def _bst_insert(node, key):
    """
    Insert a key into a binary search tree (duplicates are ignored).

    Inputs:
        node (dict | None): The subtree's root.
        key (float):        The key.

    Returns:
        dict: The subtree's root.
    """
    if node is None:
        return {"key": key, "left": None, "right": None}
    current = node
    while True:
        side = "left" if key < current["key"] else "right" if key > current["key"] else None
        if side is None:
            return node
        if current[side] is None:
            current[side] = {"key": key, "left": None, "right": None}
            return node
        current = current[side]


def _orders(root):
    """
    In-order, pre-order, post-order and level-order traversals of a binary tree, without recursion (a plain BST
    built from sorted keys is as deep as it is long).

    Inputs:
        root (dict | None): The root.

    Returns:
        dict: The four traversals.
    """
    inorder, preorder, postorder, level = [], [], [], []
    stack, node = [], root
    while stack or node is not None:                    # in-order: go left, visit, go right
        while node is not None:
            stack.append(node)
            node = node["left"]
        node = stack.pop()
        inorder.append(node["key"])
        node = node["right"]
    stack = [root] if root else []
    while stack:                                        # pre-order: visit, then right below left on the stack
        node = stack.pop()
        preorder.append(node["key"])
        stack.extend(child for child in (node["right"], node["left"]) if child)
    stack, out = ([root] if root else []), []
    while stack:                                        # post-order: reverse of (node, right, left)
        node = stack.pop()
        out.append(node["key"])
        stack.extend(child for child in (node["left"], node["right"]) if child)
    postorder = out[::-1]
    queue = deque([root] if root else [])
    while queue:
        node = queue.popleft()
        level.append(node["key"])
        queue.extend(child for child in (node["left"], node["right"]) if child)
    return {"in-order": inorder, "pre-order": preorder, "post-order": postorder, "level-order": level}


def _nodes(root):
    """
    Every node of a binary tree (any order), without recursion.

    Inputs:
        root (dict | None): The root.

    Returns:
        list[dict]: The nodes.
    """
    out, stack = [], [root] if root else []
    while stack:
        node = stack.pop()
        out.append(node)
        stack.extend(child for child in (node["left"], node["right"]) if child)
    return out


def _heights(root):
    """
    The height of every node (in edges: a leaf is 0), worked out bottom-up without recursion.

    Inputs:
        root (dict | None): The root.

    Returns:
        dict: id(node) -> height (an empty tree gives {}).
    """
    heights, order, stack = {}, [], [root] if root else []
    while stack:
        node = stack.pop()
        order.append(node)
        stack.extend(child for child in (node["left"], node["right"]) if child)
    for node in reversed(order):                        # children always come after their parent in order
        heights[id(node)] = 1 + max(heights.get(id(node["left"]), -1) if node["left"] else -1,
                                    heights.get(id(node["right"]), -1) if node["right"] else -1)
    return heights


def _height(node):
    """
    The height of a binary tree in edges (an empty tree is -1, a single node 0).

    Inputs:
        node (dict | None): The root.

    Returns:
        int: The height.
    """
    return _heights(node).get(id(node), -1) if node else -1


def _drawing(node, prefix="", is_left=None, lines=None, depth=0):
    """
    Draw a binary tree sideways as text lines (right subtree above, left below); at most 200 lines and 40
    levels are drawn, so a very deep tree is cut off rather than overflowing the stack.

    Inputs:
        node (dict | None):    The subtree.
        prefix (str):          Indentation so far.
        is_left (bool | None): Which side this node hangs on (None for the root).
        lines (list | None):   Collects the lines.
        depth (int):           The node's depth.

    Returns:
        list[str]: The drawing.
    """
    lines = [] if lines is None else lines
    if node is None or len(lines) > 200:
        return lines
    if depth > 40:
        lines.append(prefix + "…")
        return lines
    _drawing(node["right"], prefix + ("│   " if is_left else "    "), False, lines, depth + 1)
    connector = "" if is_left is None else ("└── " if is_left else "┌── ")
    lines.append(prefix + connector + str(node["key"]))
    _drawing(node["left"], prefix + ("    " if is_left or is_left is None else "│   "), True, lines, depth + 1)
    return lines


@cs_operation("university", "Data structures", 'binary_search_tree([50, 30, 70, 20, 40, 60, 80], delete=30)')
def binary_search_tree(values, search=None, delete=None):
    """
    Build a binary search tree by inserting values in order, then show its four traversals (in-order gives the
    sorted order), its height, whether it is balanced, the path a search follows, and the tree after deleting a
    key (a node with two children is replaced by its in-order successor).

    Inputs:
        values (list[float]): Keys in insertion order (duplicates ignored; up to 5000).
        search (float | None): A key to search for.
        delete (float | None): A key to delete.

    Returns:
        dict: {"traversals", "height", "balanced", "min", "max", "drawing", "search path", "after delete"}.
    """
    keys = number_list(values, "values", 1, 5000)
    root = None
    for key in keys:
        root = _bst_insert(root, key)

    heights = _heights(root)
    height = heights.get(id(root), -1)
    ok = all(abs((heights[id(n["left"])] if n["left"] else -1) - (heights[id(n["right"])] if n["right"] else -1)) <= 1
             for n in _nodes(root))                    # balanced: subtree heights differ by at most 1 everywhere
    orders = _orders(root)
    result = {"traversals": orders, "height": height, "balanced": ok, "nodes": len(orders["in-order"]),
              "min": orders["in-order"][0], "max": orders["in-order"][-1],
              "best possible height": math.ceil(math.log2(len(orders["in-order"]) + 1)) - 1,
              "drawing": _drawing(root)}
    if search is not None:
        goal, node, path = number(search, "search"), root, []
        while node is not None:
            path.append(node["key"])
            if goal == node["key"]:
                break
            node = node["left"] if goal < node["key"] else node["right"]
        result["search path"] = path
        result["found"] = node is not None
    if delete is not None:
        goal = number(delete, "delete")

        parent, node = None, root                      # find the node (iteratively: the tree may be deep)
        while node is not None and node["key"] != goal:
            parent, node = node, (node["left"] if goal < node["key"] else node["right"])
        if node is None:
            raise ToolboxError(f"{goal} is not in the tree.")
        if node["left"] is not None and node["right"] is not None:
            successor_parent, successor = node, node["right"]   # two children: copy in the in-order successor
            while successor["left"] is not None:
                successor_parent, successor = successor, successor["left"]
            node["key"] = successor["key"]
            parent, node = successor_parent, successor
        child = node["left"] if node["left"] is not None else node["right"]
        if parent is None:
            root = child
        elif parent["left"] is node:
            parent["left"] = child
        else:
            parent["right"] = child
        result["after delete"] = {"traversals": _orders(root), "drawing": _drawing(root)}
    return tidy(result)


@cs_operation("university", "Data structures", 'avl_tree([10, 20, 30, 40, 50, 25])')
def avl_tree(values):
    """
    Insert keys into an AVL tree - a binary search tree that rebalances itself - and record every rotation (LL,
    RR, LR or RL at which node), so its height stays below about 1.44 log₂ n whatever the insertion order.

    Inputs:
        values (list[float]): Keys in insertion order (duplicates ignored; up to 5000).

    Returns:
        dict: {"rotations", "traversals", "height", "drawing", "plain BST height" (same keys, no rebalancing)}.
    """
    keys = number_list(values, "values", 1, 5000)
    rotations = []

    def h(node):
        """
        A node's stored height (-1 for empty).

        Inputs:
            node (dict | None): The node.

        Returns:
            int: The height.
        """
        return node["h"] if node else -1

    def fix(node):
        """
        Recompute a node's height from its children.

        Inputs:
            node (dict): The node.

        Returns:
            dict: The node.
        """
        node["h"] = 1 + max(h(node["left"]), h(node["right"]))
        return node

    def rotate_right(y):
        """
        Rotate a subtree right.

        Inputs:
            y (dict): The subtree root.

        Returns:
            dict: The new root.
        """
        x = y["left"]
        y["left"], x["right"] = x["right"], y
        fix(y)
        return fix(x)

    def rotate_left(x):
        """
        Rotate a subtree left.

        Inputs:
            x (dict): The subtree root.

        Returns:
            dict: The new root.
        """
        y = x["right"]
        x["right"], y["left"] = y["left"], x
        fix(x)
        return fix(y)

    def insert(node, key):
        """
        AVL insertion with rebalancing on the way back up.

        Inputs:
            node (dict | None): The subtree.
            key (float):        The key.

        Returns:
            dict: The new subtree root.
        """
        if node is None:
            return {"key": key, "left": None, "right": None, "h": 0}
        if key < node["key"]:
            node["left"] = insert(node["left"], key)
        elif key > node["key"]:
            node["right"] = insert(node["right"], key)
        else:
            return node
        fix(node)
        balance = h(node["left"]) - h(node["right"])
        if balance > 1:
            if key < node["left"]["key"]:
                rotations.append({"after inserting": key, "case": "LL", "at": node["key"]})
                return rotate_right(node)
            rotations.append({"after inserting": key, "case": "LR", "at": node["key"]})
            node["left"] = rotate_left(node["left"])
            return rotate_right(node)
        if balance < -1:
            if key > node["right"]["key"]:
                rotations.append({"after inserting": key, "case": "RR", "at": node["key"]})
                return rotate_left(node)
            rotations.append({"after inserting": key, "case": "RL", "at": node["key"]})
            node["right"] = rotate_right(node["right"])
            return rotate_left(node)
        return node

    root = None
    for key in keys:
        root = insert(root, key)
    plain = None
    for key in keys:
        plain = _bst_insert(plain, key)
    return tidy({"rotations": rotations, "traversals": _orders(root), "height": h(root), "drawing": _drawing(root),
                 "plain BST height": _height(plain)})


@cs_operation("university", "Data structures", 'binary_heap([9, 4, 7, 1, 8, 2], "min", operations=["extract", "insert 0"])')
def binary_heap(values, kind="min", operations=None):
    """
    A binary heap stored in an array (children of position i at 2i+1 and 2i+2): built by inserting one by one
    (sift-up) and by Floyd's bottom-up heapify (O(n)), then insert and extract operations, with the array after
    each - the structure behind priority queues and heapsort.

    Inputs:
        values (list[float]): The starting values.
        kind (str):           min or max.
        operations (list[str] | None): For example ["insert 5", "extract", "peek"].

    Returns:
        dict: {"by insertion", "by heapify", "swaps" (each method), "steps", "array", "valid heap", "height"}.
    """
    items = number_list(values, "values", 1, 100_000)
    order = pick(["min", "max"], kind, "kind")
    better = (lambda a, b: a < b) if order == "min" else (lambda a, b: a > b)
    counts = {"insertion": 0, "heapify": 0}

    def sift_up(heap, i, counter):
        """
        Move an item up until its parent is not worse.

        Inputs:
            heap (list):   The array.
            i (int):       The item's position.
            counter (str): Which swap count to add to (or None).

        Returns:
            None.
        """
        while i > 0 and better(heap[i], heap[(i - 1) // 2]):
            parent = (i - 1) // 2
            heap[i], heap[parent] = heap[parent], heap[i]
            if counter:
                counts[counter] += 1
            i = parent

    def sift_down(heap, i, counter):
        """
        Move an item down until neither child is better.

        Inputs:
            heap (list):   The array.
            i (int):       The item's position.
            counter (str): Which swap count to add to (or None).

        Returns:
            None.
        """
        n = len(heap)
        while True:
            best = i
            for child in (2 * i + 1, 2 * i + 2):
                if child < n and better(heap[child], heap[best]):
                    best = child
            if best == i:
                return
            heap[i], heap[best] = heap[best], heap[i]
            if counter:
                counts[counter] += 1
            i = best

    by_insertion = []
    for v in items:
        by_insertion.append(v)
        sift_up(by_insertion, len(by_insertion) - 1, "insertion")
    heap = list(items)
    for i in range(len(heap) // 2 - 1, -1, -1):
        sift_down(heap, i, "heapify")
    built = list(heap)
    steps = []
    for raw in operations or []:
        parts = text(raw, "operation").split()
        op = parts[0].lower()
        if op in ("insert", "push"):
            if len(parts) != 2:
                raise ToolboxError(f"'{raw}': write insert <value>.")
            heap.append(float(parts[1]) if "." in parts[1] else int(parts[1]))
            sift_up(heap, len(heap) - 1, None)
            result = None
        elif op in ("extract", "pop", f"extract_{order}"):
            if not heap:
                result = "empty"
            else:
                result = heap[0]
                last = heap.pop()
                if heap:
                    heap[0] = last
                    sift_down(heap, 0, None)
        elif op in ("peek", "top"):
            result = heap[0] if heap else "empty"
        else:
            raise ToolboxError(f"Unknown heap operation '{op}'. Use insert <value>, extract or peek.")
        steps.append({"operation": raw, "result": result, "array": list(heap)})
    valid = all(not better(heap[i], heap[(i - 1) // 2]) for i in range(1, len(heap)))
    return tidy({"kind": f"{order}-heap", "by insertion": by_insertion, "by heapify": built,
                 "swaps": counts, "steps": steps, "array": heap, "valid heap": valid,
                 "height": max(0, math.floor(math.log2(len(heap)))) if heap else None})


# ---------------------------------------------------------------------------- university: hashing, sets, tries

def _string_hash(key, size):
    """
    A polynomial rolling hash of text: (sum of character code × 31^position) mod size.

    Inputs:
        key (str):  The key.
        size (int): The table size.

    Returns:
        int: The slot.
    """
    value = 0
    for ch in key:
        value = (value * 31 + ord(ch)) % size
    return value


@cs_operation("university", "Data structures", 'hash_table([22, 1, 13, 11, 24, 33, 18, 42, 31], size=10, method="linear")')
def hash_table(keys, size=11, method="linear", second_prime=None):
    """
    Insert keys into a hash table and show where each lands: h(k) = k mod size (text keys use a polynomial hash),
    with collisions resolved by linear probing, quadratic probing, double hashing or separate chaining - the
    probes each key needed, the load factor and the average search cost.

    Inputs:
        keys (list[int | str]): The keys, in insertion order.
        size (int):             The number of slots (a prime spreads keys best).
        method (str):           linear, quadratic, double or chaining.
        second_prime (int | None): For double hashing, h2(k) = R - (k mod R) with this prime R < size.

    Returns:
        dict: {"slots", "probes", "collisions", "load factor", "average probes", "hash function"}.
    """
    if not isinstance(keys, (list, tuple)) or not keys or len(keys) > 10_000:
        raise ToolboxError("'keys' must be a list of 1 to 10,000 whole numbers or texts.")
    m = integer(size, "size", 1, 100_000)
    way = pick(["linear", "quadratic", "double", "chaining"], method, "method")
    if way != "chaining" and len(keys) > m:
        raise ToolboxError(f"{len(keys)} keys cannot fit in {m} slots with open addressing; use more slots or "
                           "chaining.")
    r = None
    if way == "double":
        r = integer(second_prime, "second_prime", 2, m - 1) if second_prime is not None else \
            next(p for p in range(m - 1, 1, -1) if all(p % d for d in range(2, int(p ** 0.5) + 1)))

    def home(key):
        """
        The first slot for a key.

        Inputs:
            key (int | str): The key.

        Returns:
            int: The slot.
        """
        if isinstance(key, bool):
            raise ToolboxError("Keys must be whole numbers or text.")
        if isinstance(key, int):
            return key % m
        if isinstance(key, str):
            return _string_hash(key, m)
        raise ToolboxError(f"Key {key!r} must be a whole number or text.")

    slots = [[] for _ in range(m)] if way == "chaining" else [None] * m
    probes, collisions = {}, 0
    for key in keys:
        start = home(key)
        if way == "chaining":
            if slots[start]:
                collisions += 1
            if key not in slots[start]:
                slots[start].append(key)
            probes[str(key)] = len(slots[start])
            continue
        step = (r - (key % r if isinstance(key, int) else _string_hash(key, r))) if way == "double" else None
        for attempt in range(m):
            if way == "linear":
                slot = (start + attempt) % m
            elif way == "quadratic":
                slot = (start + attempt * attempt) % m
            else:
                slot = (start + attempt * step) % m
            if slots[slot] is None or slots[slot] == key:
                slots[slot] = key
                probes[str(key)] = attempt + 1
                collisions += attempt > 0
                break
        else:
            raise ToolboxError(f"Key {key!r} found no free slot ({way} probing can miss free slots; quadratic "
                               "probing is only guaranteed while the table is under half full with a prime size).")
    stored = sum(len(s) for s in slots) if way == "chaining" else sum(s is not None for s in slots)
    hash_text = "k mod {m}".format(m=m) + (f"; h2(k) = {r} - (k mod {r})" if way == "double" else "")
    return tidy({"method": way, "hash function": hash_text, "slots": slots, "probes": probes,
                 "collisions": collisions, "load factor": stored / m,
                 "average probes": sum(probes.values()) / len(probes)})


@cs_operation("university", "Data structures", 'union_find(6, ["union 0 1", "union 2 3", "union 1 3", "connected 0 2", "find 3"])')
def union_find(n, operations):
    """
    A disjoint-set (union-find) structure with union by rank and path compression - nearly constant time per
    operation - used by Kruskal's algorithm and for connected components. Shows the parent array and the sets
    after the operations.

    Inputs:
        n (int):                 Elements numbered 0 to n-1 (up to 100,000).
        operations (list[str]):  For example ["union 0 1", "find 1", "connected 0 1"].

    Returns:
        dict: {"steps", "sets", "parent", "number of sets"}.
    """
    size = integer(n, "n", 1, 100_000)
    if not isinstance(operations, (list, tuple)) or len(operations) > 100_000:
        raise ToolboxError("'operations' must be a list of operations such as \"union 0 1\".")
    parent, rank = list(range(size)), [0] * size

    def find(x):
        """
        The representative of x's set, compressing the path on the way.

        Inputs:
            x (int): The element.

        Returns:
            int: The representative.
        """
        root = x
        while parent[root] != root:
            root = parent[root]
        while parent[x] != root:
            parent[x], x = root, parent[x]
        return root

    steps = []
    for raw in operations:
        parts = text(raw, "operation").split()
        op, args = parts[0].lower(), parts[1:]
        try:
            numbers = [integer(int(a), "element", 0, size - 1) for a in args]
        except ValueError:
            raise ToolboxError(f"'{raw}': elements must be numbers from 0 to {size - 1}.")
        if op == "union" and len(numbers) == 2:
            a, b = find(numbers[0]), find(numbers[1])
            if a == b:
                result = "already in the same set"
            else:
                if rank[a] < rank[b]:
                    a, b = b, a
                parent[b] = a
                rank[a] += rank[a] == rank[b]
                result = f"joined (root {a})"
        elif op == "find" and len(numbers) == 1:
            result = find(numbers[0])
        elif op == "connected" and len(numbers) == 2:
            result = find(numbers[0]) == find(numbers[1])
        else:
            raise ToolboxError(f"'{raw}': use union a b, find a or connected a b.")
        if len(steps) < 500:
            steps.append({"operation": raw, "result": result})
    groups = {}
    for x in range(size):
        groups.setdefault(find(x), []).append(x)
    return {"steps": steps, "sets": sorted(groups.values()), "number of sets": len(groups), "parent": parent[:1000]}


@cs_operation("university", "Data structures", 'trie(["car", "card", "care", "cat", "dog"], prefix="car")')
def trie(words, prefix=None):
    """
    Build a trie (prefix tree) from words: one node per shared prefix, so looking up a word or every word with
    a prefix takes time proportional to the word, not to how many words are stored - the structure behind
    autocomplete. Gives the node count, the words with a prefix and the longest common prefix.

    Inputs:
        words (list[str]):  The words (up to 10,000).
        prefix (str | None): A prefix to complete.

    Returns:
        dict: {"words", "nodes", "characters stored", "longest common prefix", "completions", "drawing"}.
    """
    from ._base import text_list
    items = sorted(set(w.lower() for w in text_list(words, "words", 1, 10_000)))
    root, nodes = {}, 1
    for word in items:
        node = root
        for ch in word:
            if ch not in node:
                node[ch] = {}
                nodes += 1
            node = node[ch]
        node["$"] = True
    common = ""
    node = root
    while len(node) == 1 and "$" not in node:
        ch = next(iter(node))
        common += ch
        node = node[ch]
    lines = []

    def draw(node, depth):
        """
        Draw the trie as indented lines (a * marks the end of a word).

        Inputs:
            node (dict): The subtree.
            depth (int): Indentation.

        Returns:
            None.
        """
        for ch in sorted(k for k in node if k != "$"):
            if len(lines) < 200:
                lines.append("  " * depth + ch + (" *" if "$" in node[ch] else ""))
                draw(node[ch], depth + 1)

    draw(root, 0)
    result = {"words": len(items), "nodes": nodes, "characters stored": sum(len(w) for w in items),
              "longest common prefix": common, "drawing": lines}
    if prefix is not None:
        start = text(prefix, "prefix").lower()
        node = root
        for ch in start:
            node = node.get(ch)
            if node is None:
                break
        result["completions"] = [w for w in items if w.startswith(start)] if node is not None else []
        result["prefix found"] = node is not None
    return result


# ---------------------------------------------------------------------------- university: algorithm design

@cs_operation("university", "Algorithms", 'master_theorem(2, 2, 1)')
def master_theorem(a, b, k, p=0):
    """
    Solve a divide-and-conquer recurrence T(n) = a T(n/b) + Θ(n^k log^p n) with the master theorem: compare k with
    the critical exponent log_b a to find which case applies and the running time - merge sort, binary search,
    Karatsuba and Strassen are classic examples.

    Inputs:
        a (float): Number of subproblems (at least 1).
        b (float): Factor the size shrinks by (more than 1).
        k (float): Exponent of the work done outside the recursive calls (n^k).
        p (float): Power of log n in that work (default 0).

    Returns:
        dict: {"recurrence", "critical exponent", "case", "solution", "reason"}.
    """
    subproblems = number(a, "a")
    shrink = number(b, "b")
    if subproblems < 1 or shrink <= 1:
        raise ToolboxError("The master theorem needs a ≥ 1 and b > 1.")
    k, p = number(k, "k"), number(p, "p")
    c = math.log(subproblems) / math.log(shrink)

    def power(e):
        """
        Write n^e nicely.

        Inputs:
            e (float): The exponent.

        Returns:
            str: For example "n", "n²" or "n^1.585".
        """
        e = round(e, 3)
        if e == 0:
            return "1"
        if e == 1:
            return "n"
        if e == int(e):
            return "n" + "⁰¹²³⁴⁵⁶⁷⁸⁹"[int(e)] if 0 <= e <= 9 else f"n^{int(e)}"
        return f"n^{e:g}"

    def logs(q):
        """
        Write log^q n.

        Inputs:
            q (float): The power.

        Returns:
            str: For example "", " log n" or " log² n".
        """
        if q == 0:
            return ""
        return " log n" if q == 1 else f" log^{q:g} n"

    recurrence = f"T(n) = {subproblems:g} T(n/{shrink:g}) + Θ({power(k) if k else '1'}{logs(p)})"
    if abs(k - c) < 1e-9:
        if p > -1:
            case, solution = "2", f"Θ({power(c) if c else ''}{logs(p + 1)})".replace("Θ( ", "Θ(")
        elif p == -1:
            case, solution = "2 (p = -1)", f"Θ({power(c)} log log n)"
        else:
            case, solution = "2 (p < -1)", f"Θ({power(c)})"
        reason = f"k = log_{shrink:g}({subproblems:g}) = {c:.4g}: every level of the recursion does the same work"
    elif k < c:
        case, solution = "1", f"Θ({power(c)})"
        reason = f"k = {k:g} < log_b a = {c:.4g}: the leaves (the many small subproblems) dominate"
    else:
        case, solution = "3", f"Θ({power(k)}{logs(p)})"
        reason = (f"k = {k:g} > log_b a = {c:.4g}: the top-level work dominates (the regularity condition "
                  f"a f(n/b) ≤ c f(n) holds for polynomial f)")
    solution = solution.replace("Θ()", "Θ(1)").replace("Θ( log", "Θ(log")
    return {"recurrence": recurrence, "critical exponent": tidy(c, 6), "case": case, "solution": solution,
            "reason": reason}


@cs_operation("university", "Algorithms", 'edit_distance("kitten", "sitting")')
def edit_distance(source, target, transpositions=False):
    """
    The edit (Levenshtein) distance between two strings - the fewest insertions, deletions and substitutions
    that turn one into the other - by dynamic programming, with one optimal list of edits and the alignment.
    Optionally also counts swapping two neighbouring letters as one edit (Damerau, optimal string alignment).

    Inputs:
        source (str):         The first string.
        target (str):         The second string.
        transpositions (bool): Count adjacent swaps as one edit.

    Returns:
        dict: {"distance", "edits", "alignment", "similarity (%)"}.
    """
    a = source if isinstance(source, str) else text(source, "source")
    b = target if isinstance(target, str) else text(target, "target")
    if len(a) * len(b) > 4_000_000:
        raise ToolboxError("The strings are too long (their lengths multiplied must be at most 4,000,000).")
    n, m = len(a), len(b)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
            if transpositions and i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    edits, top, bottom, marks = [], [], [], []
    i, j = n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and a[i - 1] == b[j - 1] and d[i][j] == d[i - 1][j - 1]:
            top.append(a[i - 1]), bottom.append(b[j - 1]), marks.append("|")
            i, j = i - 1, j - 1
        elif transpositions and i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1] \
                and d[i][j] == d[i - 2][j - 2] + 1:
            edits.append(f"swap '{a[i - 2]}{a[i - 1]}' → '{b[j - 2]}{b[j - 1]}' at {i - 2}")
            top += [a[i - 1], a[i - 2]]
            bottom += [b[j - 1], b[j - 2]]
            marks += ["x", "x"]
            i, j = i - 2, j - 2
        elif i > 0 and j > 0 and d[i][j] == d[i - 1][j - 1] + 1:
            edits.append(f"substitute '{a[i - 1]}' → '{b[j - 1]}' at {i - 1}")
            top.append(a[i - 1]), bottom.append(b[j - 1]), marks.append("*")
            i, j = i - 1, j - 1
        elif i > 0 and d[i][j] == d[i - 1][j] + 1:
            edits.append(f"delete '{a[i - 1]}' at {i - 1}")
            top.append(a[i - 1]), bottom.append("-"), marks.append(" ")
            i -= 1
        else:
            edits.append(f"insert '{b[j - 1]}' at {i}")
            top.append("-"), bottom.append(b[j - 1]), marks.append(" ")
            j -= 1
    longest = max(n, m) or 1
    return tidy({"distance": d[n][m], "edits": list(reversed(edits)),
                 "alignment": ["".join(reversed(top)), "".join(reversed(marks)), "".join(reversed(bottom))],
                 "similarity (%)": 100 * (1 - d[n][m] / longest)}, 4)


@cs_operation("university", "Algorithms", 'longest_common_subsequence("ABCBDAB", "BDCABA")')
def longest_common_subsequence(first, second):
    """
    The longest common subsequence of two strings (letters in the same order, not necessarily next to each
    other) by dynamic programming - the idea behind diff tools and DNA comparison - with its length and one
    such subsequence, plus the longest common substring (letters that must be together).

    Inputs:
        first (str):  The first string.
        second (str): The second string.

    Returns:
        dict: {"length", "subsequence", "longest common substring"}.
    """
    a, b = text(first, "first"), text(second, "second")
    if len(a) * len(b) > 4_000_000:
        raise ToolboxError("The strings are too long (their lengths multiplied must be at most 4,000,000).")
    n, m = len(a), len(b)
    table = [[0] * (m + 1) for _ in range(n + 1)]
    best, best_end, run = 0, 0, [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if a[i - 1] == b[j - 1]:
                table[i][j] = table[i - 1][j - 1] + 1
                run[i][j] = run[i - 1][j - 1] + 1
                if run[i][j] > best:
                    best, best_end = run[i][j], i
            else:
                table[i][j] = max(table[i - 1][j], table[i][j - 1])
    out, i, j = [], n, m
    while i and j:
        if a[i - 1] == b[j - 1]:
            out.append(a[i - 1])
            i, j = i - 1, j - 1
        elif table[i - 1][j] >= table[i][j - 1]:
            i -= 1
        else:
            j -= 1
    return {"length": table[n][m], "subsequence": "".join(reversed(out)),
            "longest common substring": a[best_end - best:best_end]}


@cs_operation("university", "Algorithms", 'coin_change(6, [1, 3, 4])')
def coin_change(amount, coins):
    """
    Make an amount from coins using as few coins as possible (dynamic programming), count the different ways to
    make it, and compare with the greedy method (always take the biggest coin that fits) - which is optimal for
    ordinary currencies but not for every coin system.

    Inputs:
        amount (int):      The amount (0 to 1,000,000).
        coins (list[int]): The coin values (each at least 1).

    Returns:
        dict: {"fewest coins", "coins used", "ways", "greedy", "greedy optimal"}.
    """
    total = integer(amount, "amount", 0, 1_000_000)
    values = sorted(set(int_list(coins, "coins", 1, 100, 1)))
    if total * len(values) > 20_000_000:
        raise ToolboxError("That amount is too large for this many coin values.")
    infinity = float("inf")
    best, last = [0] + [infinity] * total, [None] * (total + 1)
    ways = [1] + [0] * total
    for coin in values:
        for x in range(coin, total + 1):
            ways[x] += ways[x - coin]
    for x in range(1, total + 1):
        for coin in values:
            if coin <= x and best[x - coin] + 1 < best[x]:
                best[x], last[x] = best[x - coin] + 1, coin
    used = []
    x = total
    while x > 0 and last[x] is not None:
        used.append(last[x])
        x -= last[x]
    greedy, remaining = [], total
    for coin in reversed(values):
        while coin <= remaining:
            greedy.append(coin)
            remaining -= coin
    possible = best[total] != infinity
    return {"amount": total, "fewest coins": best[total] if possible else None,
            "coins used": sorted(used, reverse=True) if possible else None, "ways": ways[total],
            "greedy": greedy if remaining == 0 else f"greedy gets stuck with {remaining} left",
            "greedy optimal": possible and remaining == 0 and len(greedy) == best[total]}


@cs_operation("university", "Algorithms", 'string_search("ABABDABACDABABCABAB", "ABABCABAB")')
def string_search(haystack, pattern):
    """
    Find every place a pattern occurs in a text with the Knuth-Morris-Pratt algorithm, which never moves backwards
    in the text thanks to its failure (prefix) table - and compare its character comparisons with the naive
    method that tries every position.

    Inputs:
        haystack (str): The text to search (up to 1,000,000 characters).
        pattern (str):  The pattern.

    Returns:
        dict: {"matches", "failure table", "KMP comparisons", "naive comparisons"}.
    """
    if not isinstance(haystack, str) or not isinstance(pattern, str) or not pattern:
        raise ToolboxError("'haystack' and 'pattern' must be text, and the pattern not empty.")
    if len(haystack) > 1_000_000 or len(pattern) > 10_000:
        raise ToolboxError("The text can be at most 1,000,000 characters and the pattern 10,000.")
    failure, k = [0] * len(pattern), 0
    for i in range(1, len(pattern)):
        while k and pattern[i] != pattern[k]:
            k = failure[k - 1]
        if pattern[i] == pattern[k]:
            k += 1
        failure[i] = k
    matches, comparisons, k = [], 0, 0
    for i, ch in enumerate(haystack):
        while True:
            comparisons += 1
            if ch == pattern[k]:
                k += 1
                break
            if k == 0:
                break
            k = failure[k - 1]
        if k == len(pattern):
            matches.append(i - len(pattern) + 1)
            k = failure[k - 1]
    naive = 0
    for start in range(len(haystack) - len(pattern) + 1):
        for offset, ch in enumerate(pattern):
            naive += 1
            if haystack[start + offset] != ch:
                break
        if naive > 50_000_000:
            naive = "more than 50,000,000"
            break
    return {"matches": matches[:1000], "count": len(matches), "failure table": failure[:200],
            "KMP comparisons": comparisons, "naive comparisons": naive}


@cs_operation("university", "Algorithms",
              'max_flow([["s", "a", 10], ["s", "b", 5], ["a", "b", 15], ["a", "t", 5], ["b", "t", 10]], "s", "t")')
def max_flow(edges, source, sink):
    """
    The maximum flow from a source to a sink in a network of pipes with capacities, by the Edmonds-Karp
    algorithm (shortest augmenting paths first), with each augmenting path, the flow on every edge and a minimum
    cut - whose capacity equals the maximum flow (the max-flow min-cut theorem).

    Inputs:
        edges (list): [from, to, capacity] triples, e.g. [["s", "a", 16], ...].
        source (str): The source node.
        sink (str):   The sink node.

    Returns:
        dict: {"max flow", "augmenting paths", "flows", "min cut", "cut capacity"}.
    """
    if not isinstance(edges, (list, tuple)) or not edges or len(edges) > 5000:
        raise ToolboxError("'edges' must be a list of 1 to 5000 [from, to, capacity] triples.")
    capacity, neighbours = {}, {}
    for item in edges:
        if not isinstance(item, (list, tuple)) or len(item) != 3:
            raise ToolboxError("Each edge must be [from, to, capacity].")
        u, v, c = str(item[0]), str(item[1]), positive(item[2], "capacity", allow_zero=True)
        if u == v:
            raise ToolboxError(f"An edge from {u} to itself does nothing.")
        capacity[(u, v)] = capacity.get((u, v), 0) + c
        capacity.setdefault((v, u), 0)
        neighbours.setdefault(u, set()).add(v)
        neighbours.setdefault(v, set()).add(u)
    s, t = str(source), str(sink)
    for node in (s, t):
        if node not in neighbours:
            raise ToolboxError(f"Node {node!r} is not in the network.")
    if s == t:
        raise ToolboxError("The source and sink must be different.")
    flow = {key: 0 for key in capacity}
    paths, total = [], 0
    while True:
        previous = {s: None}
        queue = deque([s])
        while queue and t not in previous:
            u = queue.popleft()
            for v in sorted(neighbours[u]):
                if v not in previous and capacity[(u, v)] - flow[(u, v)] > 1e-12:
                    previous[v] = u
                    queue.append(v)
        if t not in previous:
            break
        path, v = [t], t
        while previous[v] is not None:
            v = previous[v]
            path.append(v)
        path.reverse()
        bottleneck = min(capacity[(u, v)] - flow[(u, v)] for u, v in zip(path, path[1:]))
        for u, v in zip(path, path[1:]):
            flow[(u, v)] += bottleneck
            flow[(v, u)] -= bottleneck
        total += bottleneck
        if len(paths) < 100:
            paths.append({"path": " → ".join(path), "adds": bottleneck})
        if len(paths) > 10_000:
            raise ToolboxError("Too many augmenting paths.")
    reachable, queue = {s}, deque([s])
    while queue:
        u = queue.popleft()
        for v in neighbours[u]:
            if v not in reachable and capacity[(u, v)] - flow[(u, v)] > 1e-12:
                reachable.add(v)
                queue.append(v)
    original = {(str(e[0]), str(e[1])) for e in edges}
    cut = sorted([f"{u} → {v}" for (u, v) in original if u in reachable and v not in reachable])
    cut_capacity = sum(capacity[(u, v)] for (u, v) in original if u in reachable and v not in reachable)
    return tidy({"max flow": total, "augmenting paths": paths,
                 "flows": {f"{u} → {v}": max(0, flow[(u, v)]) for (u, v) in sorted(original)},
                 "min cut": cut, "cut capacity": cut_capacity, "source side": sorted(reachable)})


@cs_operation("university", "Algorithms", 'dynamic_array_amortised(1000, growth=2)')
def dynamic_array_amortised(appends, growth=2.0, increment=None, initial=1):
    """
    Amortised analysis of a growable array (Python's list, Java's ArrayList): when it is full it allocates a
    bigger block and copies everything across. Growing by a factor keeps the average cost per append constant
    (O(1) amortised); growing by a fixed amount makes it O(n). Simulates the appends and counts the copies.

    Inputs:
        appends (int):          How many items to append (1 to 10,000,000).
        growth (float):         Multiply the capacity by this when full (more than 1; ignored with increment).
        increment (int | None): Instead, add this many slots each time.
        initial (int):          The starting capacity.

    Returns:
        dict: {"resizes", "copies", "final capacity", "amortised cost per append", "unused slots"}.
    """
    n = integer(appends, "appends", 1, 10_000_000)
    capacity = integer(initial, "initial", 1, 10_000_000)
    add = integer(increment, "increment", 1, 10_000_000) if increment is not None else None
    factor = number(growth, "growth")
    if add is None and factor <= 1:
        raise ToolboxError("'growth' must be more than 1.")
    size, copies, resizes = 0, 0, 0
    while size < n:
        if size == capacity:
            copies += size
            resizes += 1
            capacity = capacity + add if add else max(capacity + 1, math.ceil(capacity * factor))
            if resizes > 10_000_000:
                raise ToolboxError("Too many resizes.")
        jump = min(n, capacity) - size                 # appends until the next resize cost one write each
        size += jump
    return tidy({"appends": n, "strategy": f"add {add} slots" if add else f"grow × {factor:g}",
                 "resizes": resizes, "copies": copies, "final capacity": capacity,
                 "amortised cost per append": (n + copies) / n, "unused slots": capacity - n,
                 "verdict": "O(1) amortised" if not add else "O(n) amortised - the copies grow quadratically"}, 6)
